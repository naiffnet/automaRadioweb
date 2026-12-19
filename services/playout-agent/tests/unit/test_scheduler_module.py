"""
Testes Unitários — SchedulerModule e seus serviços

Cobre:
    - EventStore: CRUD, geração de fila diária, persistência
    - EventDispatcher: roteamento de ações, fallback legado
    - SchedulerMonitor: detecção de horário, callbacks, midnight roll
    - SchedulerModule: ciclo de vida, serviços expostos, compatibilidade
"""

import json
import os
import time
from datetime import datetime
from unittest.mock import MagicMock, patch, call
import pytest


# ══════════════════════════════════════════════════════════════════════════════
# EventStore
# ══════════════════════════════════════════════════════════════════════════════

class TestEventStore:
    """Testa o serviço de persistência de eventos."""

    def _make_store(self, tmp_path, events=None):
        """Helper: cria EventStore com arquivo temporário."""
        from src.modules.scheduler.services.event_store import EventStore
        events_file = tmp_path / "events.json"
        if events is not None:
            events_file.write_text(
                json.dumps({"events": events}),
                encoding="utf-8"
            )
        return EventStore(data_path=str(events_file))

    def test_load_empty_file(self, tmp_path):
        """Carregando arquivo vazio deve resultar em lista vazia."""
        store = self._make_store(tmp_path, events=[])
        assert store.events == []

    def test_load_events_from_file(self, tmp_path):
        """Eventos no JSON devem ser carregados corretamente."""
        eventos = [
            {"name": "Notícias", "times": ["08:00:00"], "enabled": True},
            {"name": "Comercial", "times": ["12:00:00"], "enabled": True},
        ]
        store = self._make_store(tmp_path, events=eventos)
        assert len(store.events) == 2
        assert store.events[0]["name"] == "Notícias"

    def test_add_event(self, tmp_path):
        """add() deve inserir evento e salvar no disco."""
        store = self._make_store(tmp_path, events=[])
        store.add({"name": "Novo", "times": ["10:00:00"], "enabled": True})
        assert len(store.events) == 1
        assert store.events[0]["name"] == "Novo"

    def test_add_event_sets_enabled_default(self, tmp_path):
        """add() sem 'enabled' deve definir True como padrão."""
        store = self._make_store(tmp_path, events=[])
        store.add({"name": "Evento", "times": ["10:00:00"]})
        assert store.events[0]["enabled"] is True

    def test_remove_by_index(self, tmp_path):
        """remove() por índice deve eliminar o evento correto."""
        eventos = [
            {"name": "A", "times": ["08:00:00"], "enabled": True},
            {"name": "B", "times": ["09:00:00"], "enabled": True},
        ]
        store = self._make_store(tmp_path, events=eventos)
        result = store.remove(0)
        assert result is True
        assert len(store.events) == 1
        assert store.events[0]["name"] == "B"

    def test_remove_invalid_index_returns_false(self, tmp_path):
        """remove() com índice inválido deve retornar False sem erros."""
        store = self._make_store(tmp_path, events=[])
        assert store.remove(99) is False

    def test_remove_by_id(self, tmp_path):
        """remove_by_id() deve encontrar e remover por campo 'id'."""
        eventos = [{"id": "abc-123", "name": "Evento", "times": ["10:00:00"], "enabled": True}]
        store = self._make_store(tmp_path, events=eventos)
        result = store.remove_by_id("abc-123")
        assert result is True
        assert len(store.events) == 0

    def test_remove_by_id_missing_returns_false(self, tmp_path):
        """remove_by_id() com ID inexistente deve retornar False."""
        store = self._make_store(tmp_path, events=[])
        assert store.remove_by_id("inexistente") is False

    def test_update_event(self, tmp_path):
        """update() deve mesclar os dados no evento existente."""
        eventos = [{"name": "Antigo", "times": ["08:00:00"], "enabled": True}]
        store = self._make_store(tmp_path, events=eventos)
        store.update(0, {"name": "Novo Nome"})
        assert store.events[0]["name"] == "Novo Nome"
        assert store.events[0]["times"] == ["08:00:00"]  # não perdeu campos

    def test_toggle_disables_event(self, tmp_path):
        """toggle() deve desativar um evento ativo."""
        eventos = [{"name": "A", "times": ["08:00:00"], "enabled": True}]
        store = self._make_store(tmp_path, events=eventos)
        store.toggle(0)
        assert store.events[0]["enabled"] is False

    def test_toggle_enables_event(self, tmp_path):
        """toggle() deve ativar um evento inativo."""
        eventos = [{"name": "A", "times": ["08:00:00"], "enabled": False}]
        store = self._make_store(tmp_path, events=eventos)
        store.toggle(0)
        assert store.events[0]["enabled"] is True

    def test_get_all_returns_copy(self, tmp_path):
        """get_all() deve retornar uma cópia superficial da lista."""
        eventos = [{"name": "A", "times": ["08:00:00"], "enabled": True}]
        store = self._make_store(tmp_path, events=eventos)
        result = store.get_all()
        result.append({"name": "Extra"})
        assert len(store.events) == 1  # original não modificado

    def test_events_sorted_by_first_time(self, tmp_path):
        """Eventos devem ser ordenados pelo primeiro horário."""
        eventos = [
            {"name": "C", "times": ["18:00:00"], "enabled": True},
            {"name": "A", "times": ["08:00:00"], "enabled": True},
            {"name": "B", "times": ["12:00:00"], "enabled": True},
        ]
        store = self._make_store(tmp_path, events=eventos)
        nomes = [e["name"] for e in store.events]
        assert nomes == ["A", "B", "C"]

    def test_save_persists_to_disk(self, tmp_path):
        """Após add(), o arquivo JSON deve ser atualizado."""
        store = self._make_store(tmp_path, events=[])
        store.add({"name": "Persistido", "times": ["10:00:00"]})
        # Carrega um novo store do mesmo arquivo
        from src.modules.scheduler.services.event_store import EventStore
        store2 = EventStore(data_path=store.data_path)
        assert len(store2.events) == 1
        assert store2.events[0]["name"] == "Persistido"

    def test_daily_queue_excludes_past_events(self, tmp_path):
        """daily_queue deve excluir eventos já passados."""
        now = datetime.now()
        past_time = "00:00:01"   # sempre passado
        future_time = "23:59:00"  # sempre futuro
        eventos = [
            {"name": "Passado", "times": [past_time], "enabled": True},
            {"name": "Futuro", "times": [future_time], "enabled": True},
        ]
        store = self._make_store(tmp_path, events=eventos)
        # Fila de execução deve ter apenas o evento futuro
        future_names = [e["name"] for e in store.daily_queue]
        assert "Futuro" in future_names
        assert "Passado" not in future_names

    def test_daily_queue_full_includes_all(self, tmp_path):
        """daily_queue_full deve incluir eventos passados e futuros."""
        eventos = [
            {"name": "Passado", "times": ["00:00:01"], "enabled": True},
            {"name": "Futuro",  "times": ["23:59:00"], "enabled": True},
        ]
        store = self._make_store(tmp_path, events=eventos)
        nomes = [e["name"] for e in store.daily_queue_full]
        assert "Passado" in nomes
        assert "Futuro" in nomes

    def test_disabled_events_excluded_from_queue(self, tmp_path):
        """Eventos disabled não devem aparecer na fila diária."""
        eventos = [
            {"name": "Desativado", "times": ["23:59:00"], "enabled": False},
        ]
        store = self._make_store(tmp_path, events=eventos)
        assert len(store.daily_queue) == 0

    def test_peek_next_does_not_remove(self, tmp_path):
        """peek_next() não deve alterar a fila."""
        eventos = [{"name": "A", "times": ["23:59:00"], "enabled": True}]
        store = self._make_store(tmp_path, events=eventos)
        size_before = len(store.daily_queue)
        store.peek_next()
        assert len(store.daily_queue) == size_before

    def test_pop_next_removes_first(self, tmp_path):
        """pop_next() deve remover e retornar o primeiro evento da fila."""
        eventos = [{"name": "A", "times": ["23:59:00"], "enabled": True}]
        store = self._make_store(tmp_path, events=eventos)
        if store.daily_queue:
            size_before = len(store.daily_queue)
            ev = store.pop_next()
            assert ev is not None
            assert len(store.daily_queue) == size_before - 1


# ══════════════════════════════════════════════════════════════════════════════
# EventDispatcher
# ══════════════════════════════════════════════════════════════════════════════

class TestEventDispatcher:
    """Testa o serviço de execução de eventos."""

    def _make_dispatcher(self):
        """Helper: cria dispatcher com contexto mockado."""
        from src.modules.scheduler.services.dispatcher import EventDispatcher
        ctx = MagicMock()
        ctx.call_service.return_value = None
        backend = MagicMock()
        backend.isPlaying = False
        return EventDispatcher(ctx, backend_ref=backend), ctx, backend

    def test_dispatch_spawns_thread(self):
        """dispatch() deve iniciar execução em thread separada."""
        dispatcher, ctx, _ = self._make_dispatcher()
        event = {"name": "Teste", "category": "playlist", "action": "play",
                 "params": {}, "priority": "high"}
        # Verifica que dispatch() não bloqueia
        with patch("threading.Thread") as MockThread:
            MockThread.return_value = MagicMock()
            dispatcher.dispatch(event)
            MockThread.assert_called_once()

    def test_sanitize_path_removes_file_prefix(self):
        """_sanitize_path deve remover o prefixo file:///."""
        from src.modules.scheduler.services.dispatcher import EventDispatcher
        path = EventDispatcher._sanitize_path("file:///C:/musica/song.mp3")
        assert not path.startswith("file:///")
        assert "musica" in path or "song" in path

    def test_sanitize_empty_path_returns_empty(self):
        """_sanitize_path com string vazia deve retornar string vazia."""
        from src.modules.scheduler.services.dispatcher import EventDispatcher
        assert EventDispatcher._sanitize_path("") == ""

    def test_resolve_files_nonexistent_returns_empty(self):
        """_resolve_files com caminho inexistente deve retornar lista vazia."""
        from src.modules.scheduler.services.dispatcher import EventDispatcher
        result = EventDispatcher._resolve_files("/nao/existe/caminho.mp3")
        assert result == []

    def test_resolve_files_with_real_file(self, tmp_path):
        """_resolve_files deve retornar o arquivo diretamente."""
        from src.modules.scheduler.services.dispatcher import EventDispatcher
        f = tmp_path / "song.mp3"
        f.write_bytes(b"fake")
        result = EventDispatcher._resolve_files(str(f))
        assert str(f) in result

    def test_resolve_files_with_directory(self, tmp_path):
        """_resolve_files com diretório deve listar arquivos de áudio."""
        from src.modules.scheduler.services.dispatcher import EventDispatcher
        (tmp_path / "a.mp3").write_bytes(b"")
        (tmp_path / "b.mp3").write_bytes(b"")
        (tmp_path / "c.txt").write_bytes(b"")
        result = EventDispatcher._resolve_files(str(tmp_path))
        assert len(result) == 2
        assert all(r.endswith(".mp3") for r in result)

    def test_call_uses_context_first(self):
        """_call deve tentar AppContext antes do fallback legado."""
        dispatcher, ctx, backend = self._make_dispatcher()
        ctx.call_service.return_value = "resultado"
        result = dispatcher._call("core.play")
        ctx.call_service.assert_called_once_with("core.play")

    def test_call_falls_back_to_legacy_when_context_returns_none(self):
        """_call deve usar o backend legado quando AppContext retorna None."""
        dispatcher, ctx, backend = self._make_dispatcher()
        ctx.call_service.return_value = None
        backend.isPlaying = True
        result = dispatcher._call("core.is_playing")
        # Após context retornar None, deve chamar o fallback
        # (backend.isPlaying via LEGACY_MAP)
        assert result is True


# ══════════════════════════════════════════════════════════════════════════════
# SchedulerMonitor
# ══════════════════════════════════════════════════════════════════════════════

class TestSchedulerMonitor:
    """Testa o loop de relógio do agendador."""

    def _make_monitor(self, store):
        from src.modules.scheduler.services.monitor import SchedulerMonitor
        return SchedulerMonitor(store, tick_ms=50)  # tick rápido para testes

    def test_start_creates_daemon_thread(self):
        """start() deve criar uma thread daemon."""
        store = MagicMock()
        store.last_date = datetime.now().strftime("%Y-%m-%d")
        store.events = []
        store.daily_queue = []
        store.peek_next.return_value = None
        monitor = self._make_monitor(store)
        monitor.start()
        assert monitor._running is True
        assert monitor._thread is not None
        assert monitor._thread.daemon is True
        monitor.stop()

    def test_stop_sets_running_false(self):
        """stop() deve definir _running como False."""
        store = MagicMock()
        store.last_date = datetime.now().strftime("%Y-%m-%d")
        store.events = []
        store.peek_next.return_value = None
        monitor = self._make_monitor(store)
        monitor.start()
        monitor.stop()
        assert monitor._running is False

    def test_on_event_registers_callback(self):
        """on_event() deve adicionar o callback à lista."""
        store = MagicMock()
        monitor = self._make_monitor(store)
        cb = MagicMock()
        monitor.on_event(cb)
        assert cb in monitor._callbacks

    def test_on_event_does_not_duplicate_callback(self):
        """Registrar o mesmo callback duas vezes não deve duplicar."""
        store = MagicMock()
        monitor = self._make_monitor(store)
        cb = MagicMock()
        monitor.on_event(cb)
        monitor.on_event(cb)
        assert monitor._callbacks.count(cb) == 1

    def test_fire_calls_all_callbacks(self):
        """_fire() deve chamar todos os callbacks registrados."""
        store = MagicMock()
        monitor = self._make_monitor(store)
        cb1 = MagicMock()
        cb2 = MagicMock()
        monitor.on_event(cb1)
        monitor.on_event(cb2)
        event = {"name": "Teste"}
        monitor._fire(event)
        cb1.assert_called_once_with(event)
        cb2.assert_called_once_with(event)

    def test_fire_continues_if_callback_raises(self):
        """_fire() deve continuar chamando callbacks mesmo se um falhar."""
        store = MagicMock()
        monitor = self._make_monitor(store)
        bad_cb = MagicMock(side_effect=RuntimeError("falhou"))
        good_cb = MagicMock()
        monitor.on_event(bad_cb)
        monitor.on_event(good_cb)
        monitor._fire({"name": "Teste"})  # Não deve levantar exceção
        good_cb.assert_called_once()

    def test_immediate_event_fires_callback(self):
        """Evento com is_immediate=True deve disparar imediatamente."""
        store = MagicMock()
        store.last_date = datetime.now().strftime("%Y-%m-%d")
        store.events = [{"name": "Imediato", "is_immediate": True}]
        store.peek_next.return_value = None
        store.save = MagicMock()

        monitor = self._make_monitor(store)
        cb = MagicMock()
        monitor.on_event(cb)
        monitor._tick_once()

        cb.assert_called_once()
        assert store.events[0]["is_immediate"] is False


# ══════════════════════════════════════════════════════════════════════════════
# SchedulerModule
# ══════════════════════════════════════════════════════════════════════════════

class TestSchedulerModuleProtocol:
    """Verifica que o SchedulerModule implementa o ModuleProtocol."""

    def test_module_name(self):
        from src.modules.scheduler.module import SchedulerModule
        assert SchedulerModule().name == "scheduler"

    def test_module_version(self):
        from src.modules.scheduler.module import SchedulerModule
        m = SchedulerModule()
        parts = m.version.split(".")
        assert len(parts) == 3
        assert int(parts[0]) >= 2  # v2.0+

    def test_implements_protocol(self):
        from src.modules.scheduler.module import SchedulerModule
        from src.spec.protocols import ModuleProtocol
        assert isinstance(SchedulerModule(), ModuleProtocol)

    def test_get_services_has_required_keys(self):
        from src.modules.scheduler.module import SchedulerModule
        m = SchedulerModule()
        services = m.get_services()
        required = {
            "scheduler.add_event", "scheduler.remove_event",
            "scheduler.get_events", "scheduler.get_daily_queue",
            "scheduler.get_queue_full", "scheduler.trigger_now",
        }
        assert required.issubset(set(services.keys()))

    def test_all_services_are_callable(self):
        from src.modules.scheduler.module import SchedulerModule
        m = SchedulerModule()
        for key, svc in m.get_services().items():
            assert callable(svc), f"Serviço '{key}' não é callable"


class TestSchedulerModuleLifecycle:
    """Testa o ciclo de vida initialize/shutdown."""

    def test_shutdown_without_initialize_does_not_raise(self):
        from src.modules.scheduler.module import SchedulerModule
        m = SchedulerModule()
        m.shutdown()  # Não deve lançar

    def test_get_events_before_initialize_returns_empty(self):
        from src.modules.scheduler.module import SchedulerModule
        m = SchedulerModule()
        assert m.get_events() == []

    def test_get_daily_queue_before_initialize_returns_empty(self):
        from src.modules.scheduler.module import SchedulerModule
        m = SchedulerModule()
        assert m.get_daily_queue() == []

    def test_add_event_before_initialize_does_not_raise(self):
        from src.modules.scheduler.module import SchedulerModule
        m = SchedulerModule()
        m.add_event({"name": "Teste"})  # Não deve lançar


class TestSchedulerModuleWithStore:
    """Testa operações do SchedulerModule com EventStore real."""

    def _make_module_with_store(self, tmp_path, events=None):
        """Helper: cria módulo com store apontando para pasta temporária."""
        from src.modules.scheduler.module import SchedulerModule
        from src.modules.scheduler.services.event_store import EventStore

        events_file = tmp_path / "events.json"
        if events:
            events_file.write_text(json.dumps({"events": events}), encoding="utf-8")

        m = SchedulerModule()
        m._store = EventStore(data_path=str(events_file))
        m._dispatcher = MagicMock()
        m._monitor = MagicMock()
        return m

    def test_add_and_get_events(self, tmp_path):
        """Evento adicionado deve aparecer em get_events()."""
        m = self._make_module_with_store(tmp_path)
        m.add_event({"name": "Notícias", "times": ["08:00:00"], "enabled": True})
        events = m.get_events()
        assert len(events) == 1
        assert events[0]["name"] == "Notícias"

    def test_remove_event_by_id(self, tmp_path):
        """remove_event() por ID deve eliminar o evento correto."""
        eventos = [{"id": "x1", "name": "A", "times": ["08:00:00"], "enabled": True}]
        m = self._make_module_with_store(tmp_path, events=eventos)
        result = m.remove_event("x1")
        assert result is True
        assert len(m.get_events()) == 0

    def test_toggle_event(self, tmp_path):
        """toggle_event() deve alternar o estado enabled."""
        eventos = [{"name": "A", "times": ["08:00:00"], "enabled": True}]
        m = self._make_module_with_store(tmp_path, events=eventos)
        m.toggle_event(0)
        assert m.get_events()[0]["enabled"] is False

    def test_trigger_now_dispatches_event(self, tmp_path):
        """trigger_now() deve chamar o dispatcher com o evento correto."""
        eventos = [{"id": "t1", "name": "Evento Teste", "times": ["08:00:00"], "enabled": True}]
        m = self._make_module_with_store(tmp_path, events=eventos)
        result = m.trigger_now("t1")
        assert result is True
        m._dispatcher.dispatch.assert_called_once()

    def test_trigger_now_returns_false_if_not_found(self, tmp_path):
        """trigger_now() com ID inexistente deve retornar False."""
        m = self._make_module_with_store(tmp_path)
        assert m.trigger_now("nao-existe") is False

    def test_backward_compat_events_property(self, tmp_path):
        """Propriedade events deve funcionar como alias de get_events()."""
        eventos = [{"name": "A", "times": ["08:00:00"], "enabled": True}]
        m = self._make_module_with_store(tmp_path, events=eventos)
        assert m.events == m.get_events()

    def test_backward_compat_get_events_for_ui(self, tmp_path):
        """getEventsForUI() deve ser alias de get_events()."""
        eventos = [{"name": "A", "times": ["08:00:00"], "enabled": True}]
        m = self._make_module_with_store(tmp_path, events=eventos)
        assert m.getEventsForUI() == m.get_events()

    def test_backward_compat_scheduler_service_property(self, tmp_path):
        """scheduler_service deve retornar self."""
        m = self._make_module_with_store(tmp_path)
        assert m.scheduler_service is m
