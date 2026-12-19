from typing import Any, Dict, List

from src.utils.audio_utils import safe_log


class AppContext:
    """Contexto compartilhado da aplicação para comunicação entre módulos."""

    def __init__(self, backend_ref):
        self.backend = backend_ref
        self._modules = {}
        self._services = {}

    def register_module(self, module):
        self._modules[module.name] = module
        safe_log(f"[AppContext] Módulo registrado: {module.name} v{module.version}")

    def register_service(self, name, func):
        """Registra um serviço manualmente no contexto."""
        self._services[name] = func

    def get_module(self, name):
        return self._modules.get(name)

    def get_service(self, name):
        """Retorna um serviço registrado por nome."""
        return self._services.get(name)

    def initialize_all(self):
        for name, module in self._modules.items():
            try:
                module.initialize(self)
                safe_log(f"[AppContext] Módulo inicializado: {name}")
                
                # Registra serviços exportados pelo módulo
                if hasattr(module, 'get_services'):
                    self._services.update(module.get_services())
            except Exception as e:
                safe_log(f"[AppContext] ERRO ao inicializar módulo {name}: {e}")

    def call_service(self, name, *args, **kwargs):
        service = self._services.get(name)
        if service:
            return service(*args, **kwargs)
        return None

    def shutdown_all(self):
        """Encerra todos os módulos registrados de forma coordenada."""
        for name, module in self._modules.items():
            try:
                if hasattr(module, 'shutdown'):
                    module.shutdown()
                    safe_log(f"[AppContext] Módulo encerrado: {name}")
            except Exception as e:
                safe_log(f"[AppContext] ERRO ao encerrar módulo {name}: {e}")

