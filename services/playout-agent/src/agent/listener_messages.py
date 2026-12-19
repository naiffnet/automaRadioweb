"""
═══════════════════════════════════════════════════════════════════════════════
        LISTENER MESSAGES — Recados Moderados da API (P5-7 / F7)
═══════════════════════════════════════════════════════════════════════════════

Consome recados/pedidos de ouvintes vindos da API (`Message`) com filtro de
moderação (palavras bloqueadas, tamanho máximo, apenas não lidos/aprovados)
e formata o texto para a fila de TTS.
"""

from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Optional, Set


@dataclass
class ListenerMessage:
    id: str
    channel: str
    sender_name: str
    content: str
    track_request: Optional[str] = None
    approved: bool = True


class ListenerMessageReader:
    """Lê e modera recados de ouvintes vindos da API RadioHub."""

    def __init__(
        self,
        blocked_words: Optional[Iterable[str]] = None,
        max_length: int = 240,
    ) -> None:
        self._blocked: Set[str] = {w.strip().lower() for w in (blocked_words or []) if w.strip()}
        self._max_length = int(max_length)
        self._seen_ids: Set[str] = set()

    def is_safe(self, text: str) -> bool:
        clean = (text or "").strip()
        if not clean or len(clean) > self._max_length:
            return False
        low = clean.lower()
        for word in self._blocked:
            if re.search(rf"\b{re.escape(word)}\b", low):
                return False
        return True

    def parse_and_filter(self, raw_messages: List[Dict[str, Any]]) -> List[ListenerMessage]:
        accepted: List[ListenerMessage] = []
        for m in raw_messages or []:
            mid = str(m.get("id") or "")
            if not mid or mid in self._seen_ids:
                continue
            if m.get("isRead"):
                continue
            content = str(m.get("content") or "").strip()
            if not self.is_safe(content):
                continue
            self._seen_ids.add(mid)
            accepted.append(
                ListenerMessage(
                    id=mid,
                    channel=str(m.get("channel") or "webchat"),
                    sender_name=str(m.get("fromName") or "Ouvinte"),
                    content=content,
                    track_request=m.get("trackRequest"),
                )
            )
        return accepted

    def format_for_tts(self, msg: ListenerMessage) -> str:
        base = f"Recado de {msg.sender_name}: {msg.content}"
        if msg.track_request:
            base += f". Pedido musical: {msg.track_request}."
        return base

    def fetch_from_api(
        self,
        api_base_url: str,
        agent_token: str,
        fetcher: Optional[Callable[[str, Dict[str, str]], List[Dict[str, Any]]]] = None,
    ) -> List[ListenerMessage]:
        url = f"{api_base_url.rstrip('/')}/api/v1/messages"
        headers = {"Accept": "application/json", "x-agent-token": agent_token}
        if fetcher is not None:
            raw = fetcher(url, headers)
        else:
            req = urllib.request.Request(url, headers=headers, method="GET")
            with urllib.request.urlopen(req, timeout=10.0) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                raw = body.get("data", body) if isinstance(body, dict) else body
        return self.parse_and_filter(raw)
