"""
Serviços do SchedulerModule.

Exporta os três serviços especializados que compõem o módulo:
    EventStore     — persistência de eventos (JSON)
    EventDispatcher — execução de ações via AppContext
    SchedulerMonitor — loop de relógio (thread daemon)
"""

from .dispatcher import EventDispatcher
from .event_store import EventStore
from .monitor import SchedulerMonitor

__all__ = ["EventStore", "EventDispatcher", "SchedulerMonitor"]
