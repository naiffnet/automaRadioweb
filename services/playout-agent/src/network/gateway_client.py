"""
═══════════════════════════════════════════════════════════════════════════════
            GATEWAY CLIENT — Conexão Agente ↔ API WebSocket (P5-1 / I2)
═══════════════════════════════════════════════════════════════════════════════

Conecta o agente ao gateway da API (`/api/v1/realtime/ws`) autenticado via
`agentToken`, traduz comandos `cmd.*` através do `UnifiedCommandDispatcher`
para o Backend real e publica eventos `evt.*` (estado, níveis reais, as-run,
erros) de volta ao gateway.
"""

from __future__ import annotations

import json
import threading
from typing import Any, Callable, Dict, List, Optional

from src.agent.dispatcher import UnifiedCommandDispatcher
from src.utils.audio_utils import safe_log


class AgentGatewayClient:
    """Ponte bidirecional entre o gateway WebSocket da API e o UnifiedCommandDispatcher."""

    def __init__(
        self,
        ws_url: str,
        station_id: str,
        agent_token: str,
        backend: Any,
        agent_id: Optional[str] = None,
        send_fn: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.ws_url = ws_url
        self.station_id = station_id
        self.agent_token = agent_token
        self._send_fn = send_fn
        self._outbox: List[str] = []
        self._connected = False
        self._stop_event = threading.Event()

        self.dispatcher = UnifiedCommandDispatcher(
            backend_or_player=backend,
            station_id=station_id,
            agent_id=agent_id,
            event_sink=self.publish_event,
        )

    @property
    def connected(self) -> bool:
        return self._connected

    def build_auth_payload(self) -> Dict[str, Any]:
        return {
            "type": "auth",
            "role": "AGENT",
            "stationId": self.station_id,
            "agentToken": self.agent_token,
            "agentId": self.dispatcher.agent_id,
        }

    def handle_incoming_message(self, raw_message: str) -> Optional[Dict[str, Any]]:
        """Processa uma mensagem JSON recebida do gateway (/api/v1/realtime/ws)."""
        try:
            msg = json.loads(raw_message)
        except json.JSONDecodeError:
            safe_log("[AgentGatewayClient] JSON inválido recebido do gateway.")
            return None

        msg_type = str(msg.get("type") or "")
        if msg_type.startswith("cmd."):
            response = self.dispatcher.dispatch(msg)
            self._send_json({
                "type": "evt.command.ack",
                "stationId": self.station_id,
                "commandId": response.get("commandId"),
                "status": response.get("status"),
                "result": response.get("result"),
                "error": response.get("error"),
            })
            return response
        if msg_type == "ping":
            self._send_json({"type": "pong", "stationId": self.station_id})
            return {"status": "pong"}
        return None

    def publish_event(self, event_data: Dict[str, Any]) -> None:
        """Publica um evento `evt.*` para o gateway (ou enfileira se desconectado)."""
        self._send_json(event_data)

    def _send_json(self, payload: Dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False)
        if self._send_fn is not None:
            try:
                self._send_fn(raw)
                return
            except Exception as e:
                safe_log(f"[AgentGatewayClient] Erro ao enviar frame WS: {e}")
        self._outbox.append(raw)

    def flush_outbox(self) -> int:
        """Envia mensagens acumuladas enquanto desconectado."""
        if not self._send_fn or not self._outbox:
            return 0
        sent = 0
        while self._outbox:
            raw = self._outbox[0]
            try:
                self._send_fn(raw)
                self._outbox.pop(0)
                sent += 1
            except Exception:
                break
        return sent
