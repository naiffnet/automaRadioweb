"""
Unified RadioHub Contracts (Python)
Compatible with Python 3.10+, Pydantic v1/v2 or standalone dataclasses.
Provides strong typing and serialization for Playout Commands and Events.
"""

from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any, Literal
import json
from datetime import datetime, timezone

PlaybackState = Literal['IDLE', 'PLAYING', 'PAUSED', 'STOPPED', 'BUFFERING', 'ERROR']
MediaCategory = Literal[
    'MUSIC', 'JINGLE', 'AD_SPOT', 'VOICE_OVER', 'NEWS',
    'WEATHER', 'TIME_ANNOUNCEMENT', 'STATION_ID'
]
AgentType = Literal['CLOUD_HEADLESS', 'STUDIO_EDGE', 'SIMULATOR']
AgentStatus = Literal['ONLINE', 'OFFLINE', 'DEGRADED', 'DISCONNECTED']


@dataclass
class AudioMarkers:
    cueInMs: Optional[int] = None
    cueOutMs: Optional[int] = None
    introMs: Optional[int] = None
    outroMs: Optional[int] = None
    hookStartMs: Optional[int] = None
    hookEndMs: Optional[int] = None


@dataclass
class LoudnessProfile:
    integratedLufs: float  # e.g. -14.0
    truePeakDbfs: float    # e.g. -1.0
    lra: float             # e.g. 7.0


@dataclass
class VuMeterLevels:
    leftPeak: float
    rightPeak: float
    leftRms: float
    rightRms: float
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class NowPlayingTrack:
    trackId: str
    title: str
    artist: str
    durationMs: int
    category: MediaCategory
    fileUrl: str
    album: Optional[str] = None
    coverUrl: Optional[str] = None
    waveformUrl: Optional[str] = None
    loudness: Optional[LoudnessProfile] = None
    markers: Optional[AudioMarkers] = None
    startedAt: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class AgentInfo:
    agentId: str
    stationId: str
    type: AgentType
    status: AgentStatus
    version: str
    uptimeSec: int = 0
    cpuPercent: float = 0.0
    memoryMb: float = 0.0
    outputLatencyMs: float = 0.0
    isOfflineBufferActive: bool = False
    lastHeartbeat: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ── Commands ──────────────────────────────────────────

@dataclass
class CommandMessage:
    id: str
    stationId: str
    type: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    correlationId: Optional[str] = None
    payload: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict) -> "CommandMessage":
        return cls(
            id=data.get("id", ""),
            stationId=data.get("stationId", ""),
            type=data.get("type", ""),
            timestamp=data.get("timestamp", datetime.now(timezone.utc).isoformat()),
            correlationId=data.get("correlationId"),
            payload={k: v for k, v in data.items() if k not in ("id", "stationId", "type", "timestamp", "correlationId")}
        )

    def to_json(self) -> str:
        data = asdict(self)
        payload = data.pop("payload", {})
        data.update(payload)
        return json.dumps(data)


# ── Events ────────────────────────────────────────────

@dataclass
class EventMessage:
    id: str
    stationId: str
    type: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    correlationId: Optional[str] = None
    payload: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = asdict(self)
        payload = d.pop("payload", {})
        d.update(payload)
        return d

    def to_json(self) -> str:
        return json.dumps(self.to_dict())
