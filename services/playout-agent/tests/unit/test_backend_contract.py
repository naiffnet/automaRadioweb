"""
P0 regressions (docs/PLANO_PLAYOUT_PROFISSIONAL.md):
  * every remote command and every internal call targets a method that exists;
  * secrets never reach panel clients;
  * slave sync, scheduler TTS/lock and cartridge progress no longer crash.
"""

import pathlib
import re
import types

import pytest

from src.backend.backend import Backend
from src.backend.controllers.player_controller import PlayerController
from src.backend.services.ranking_service import RankingService
from src.backend.station.service import StationService
from src.network.remote_security import (
    ALLOWED_COMMANDS,
    CommandRejected,
    redact_secrets,
    resolve_command,
)
from src.player.engine import AudioEngine

ROOT = pathlib.Path(__file__).resolve().parents[2]

# Attributes created at runtime on Backend, mapped to their class.
BACKEND_CHILDREN = {"station_service": StationService, "ranking": RankingService}


def _resolve_owner(path):
    parts = path.split(".")
    owner = Backend
    for part in parts[:-1]:
        owner = BACKEND_CHILDREN[part]
    return owner, parts[-1]


class TestRemoteCommandContract:
    @pytest.mark.parametrize("cmd", sorted(ALLOWED_COMMANDS))
    def test_every_allowed_command_targets_an_existing_method(self, cmd):
        owner, name = _resolve_owner(ALLOWED_COMMANDS[cmd][0])
        assert hasattr(owner, name), f"{cmd} -> {owner.__name__}.{name} does not exist"

    def test_play_at_index_cannot_smuggle_a_file_path(self):
        assert resolve_command("playAtIndex", [3]) == ("playIndex", [3])
        with pytest.raises(CommandRejected):
            resolve_command("playAtIndex", [0, "C:/Windows/win.ini"])

    def test_list_dir_takes_its_three_arguments(self):
        assert resolve_command("listDir", ["D:/music", "", "all"]) == ("listDir", ["D:/music", "", "all"])


class TestInternalCallContract:
    def _calls(self, pattern, files):
        found = set()
        for f in files:
            found.update(re.findall(pattern, f.read_text(encoding="utf-8")))
        return found

    def test_backend_only_calls_existing_player_controller_methods(self):
        files = [ROOT / "src/backend/backend.py", *(ROOT / "src/backend/mixins").glob("*.py")]
        missing = {n for n in self._calls(r"self\.player\.(\w+)\(", files) if not hasattr(PlayerController, n)}
        assert not missing, f"PlayerController lacks: {sorted(missing)}"

    def test_player_controller_only_calls_existing_engine_methods(self):
        files = [ROOT / "src/backend/controllers/player_controller.py"]
        missing = {n for n in self._calls(r"self\._audio_engine\.(\w+)\(", files) if not hasattr(AudioEngine, n)}
        assert not missing, f"AudioEngine lacks: {sorted(missing)}"

    def test_scheduler_legacy_fallback_targets_exist(self):
        files = [ROOT / "src/modules/scheduler/services/dispatcher.py"]
        missing = {n for n in self._calls(r"self\._backend\.(\w+)\(", files) if not hasattr(Backend, n)}
        assert not missing, f"Backend lacks: {sorted(missing)}"


class TestSecretsNeverReachClients:
    def test_station_and_settings_secrets_are_removed(self):
        state = {
            "station": {
                "empresa": {"nome_fantasia": "Rádio Teste"},
                "streaming": {"servidor_endereco": "stream.local", "porta": 8000,
                              "senha_stream": "s1", "senha_admin": "s2"},
                "remote_token": "t",
            },
            "settings": {"weatherApiKey": "k", "weatherCity": "Porto Alegre"},
            "history": [{"title": "x", "elevenlabs_api_key": "k2"}],
        }
        clean = redact_secrets(state)
        flat = repr(clean)
        for secret in ("s1", "s2", "'t'", "'k'", "k2"):
            assert secret not in flat
        assert clean["station"]["streaming"] == {"servidor_endereco": "stream.local", "porta": 8000}
        assert clean["station"]["empresa"]["nome_fantasia"] == "Rádio Teste"
        assert clean["settings"] == {"weatherCity": "Porto Alegre"}

    def test_musical_key_is_not_treated_as_secret(self):
        assert redact_secrets({"key": "Am", "keyboard": 1}) == {"key": "Am", "keyboard": 1}


class _FakePlaylist:
    def __init__(self, paths):
        self.items = [{"path": p} for p in paths]

    def add(self, path):
        self.items.append({"path": path})


class TestSlaveSync:
    def _service(self, backend):
        from src.backend.services.sync_service import SyncService
        svc = SyncService.__new__(SyncService)  # skip Qt/socket setup
        svc.backend = backend
        return svc

    def test_plays_row_already_in_playlist(self):
        played = []
        backend = types.SimpleNamespace(playlist=_FakePlaylist(["a.mp3", "D:/m/b.mp3"]), playIndex=played.append)
        assert self._service(backend)._play_path("D:\\m\\b.mp3") is True
        assert played == [1]

    def test_missing_file_is_skipped_without_crashing(self):
        played = []
        backend = types.SimpleNamespace(playlist=_FakePlaylist([]), playIndex=played.append)
        assert self._service(backend)._play_path("Z:/nao/existe.mp3") is False
        assert played == []

    def test_existing_file_is_appended_and_played(self, tmp_path):
        f = tmp_path / "c.mp3"
        f.write_bytes(b"ID3")
        played = []
        backend = types.SimpleNamespace(playlist=_FakePlaylist(["a.mp3"]), playIndex=played.append)
        assert self._service(backend)._play_path(str(f)) is True
        assert played == [1]


class TestSchedulerHooks:
    def _fake_backend(self):
        fake = types.SimpleNamespace(_controls_locked=False, emitted=[], played=[])
        fake.controlsLockedChanged = types.SimpleNamespace(emit=fake.emitted.append)
        fake.run_on_gui_thread = lambda fn: fn()
        fake.playOverlayFile = lambda path, as_run_category=None: fake.played.append(path) or fake.categories.append(as_run_category)
        fake.categories = []
        fake.settings_service = types.SimpleNamespace(get=lambda k, d=None: d)
        return fake

    def test_controls_lock_toggles_and_notifies(self):
        fake = self._fake_backend()
        Backend.set_controls_lock(fake, True)
        Backend.set_controls_lock(fake, True)  # no duplicate notification
        Backend.set_controls_lock(fake, False)
        assert fake.emitted == [True, False]

    def test_tts_event_plays_synthesized_file(self):
        fake = self._fake_backend()
        fake.voice_engine = types.SimpleNamespace(synthesizeSync=lambda *a: "C:/cache/tts.wav")
        assert Backend.execute_tts_event(fake, "Boa tarde", False, "locutor") == "C:/cache/tts.wav"
        assert fake.played == ["C:/cache/tts.wav"]
        assert fake.categories == ["locucao"]  # P4-1: TTS events enter the as-run as VOICE

    def test_failed_tts_plays_nothing(self):
        fake = self._fake_backend()
        fake.voice_engine = types.SimpleNamespace(synthesizeSync=lambda *a: "")
        assert Backend.execute_tts_event(fake, "Boa tarde") == ""
        assert fake.played == []


class TestCartridgeProgress:
    def _engine(self, time_ms, length_ms):
        player = types.SimpleNamespace(get_time=lambda: time_ms, get_length=lambda: length_ms)
        return types.SimpleNamespace(cartridge_player=player)

    def test_position_in_seconds(self):
        assert AudioEngine.get_cartridge_position(self._engine(1500, 30000)) == (1.5, 30.0)

    def test_unknown_length_reports_zero(self):
        assert AudioEngine.get_cartridge_position(self._engine(-1, 0)) == (0.0, 0.0)
