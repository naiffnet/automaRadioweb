"""
P4-1: as-run ledger wired to the real playback paths of the Backend.

Every item that goes on air (music, jingle, sweeper, AI voice, news, overlay,
scheduled commercial, cartridge) becomes one row in ``data/as_run_ledger.db``
with its real start/end time and played seconds. Rows are sent to the platform
(``POST /api/v1/as-run`` with the agent token) by a background thread, with an
offline queue: nothing is lost while the API is unreachable.

Configuration (the token is never stored in settings or sent to clients):
    RADIOHUB_API_URL      or setting ``radiohubApiUrl``    e.g. http://localhost:3001
    RADIOHUB_STATION_ID   or setting ``radiohubStationId`` the station (Radio) id in the API
    RADIOHUB_AGENT_TOKEN  environment only                 token created for this agent
"""

import os
import threading

from PyQt6.QtCore import QCoreApplication, QTimer

from src.utils.audio_utils import safe_log

AS_RUN_DB_PATH = os.path.join("data", "as_run_ledger.db")
SYNC_INTERVAL_MS = 60_000


def as_run_hook(host, method: str, *args, **kwargs) -> None:
    """Calls an as-run hook when the host has the mixin (partial hosts in tests don't)."""
    fn = getattr(host, method, None)
    if callable(fn):
        try:
            fn(*args, **kwargs)
        except Exception as e:  # the ledger must never interrupt playback
            safe_log(f"[AsRun] {method} falhou: {e}")


class BackendAsRunMixin:
    """Feeds the AsRunTracker from the Backend's playback events."""

    def _setup_as_run(self):
        from src.agent.as_run import AsRunRecorder
        from src.agent.as_run_tracker import AsRunTracker
        from src.utils import get_metadata

        cfg = self._as_run_config()
        self.as_run_recorder = AsRunRecorder(station_id=cfg["station_id"], db_path=AS_RUN_DB_PATH)
        self.as_run = AsRunTracker(self.as_run_recorder, metadata_fn=get_metadata)
        self._as_run_sync_lock = threading.Lock()

        self._as_run_tick_timer = QTimer(self)
        self._as_run_tick_timer.setInterval(1000)
        self._as_run_tick_timer.timeout.connect(self.as_run.tick)
        self._as_run_tick_timer.start()
        # Any pause/resume of the main deck (operator, news break, remote panel) stays out of played_sec
        self.player.stateChanged.connect(self._as_run_on_player_state)

        if cfg["sync_enabled"]:
            self._as_run_sync_timer = QTimer(self)
            self._as_run_sync_timer.setInterval(SYNC_INTERVAL_MS)
            self._as_run_sync_timer.timeout.connect(self._as_run_sync_async)
            self._as_run_sync_timer.start()
            QTimer.singleShot(10_000, self._as_run_sync_async)
            safe_log(f"[AsRun] Ledger ativo; envio à API a cada {SYNC_INTERVAL_MS // 1000}s ({cfg['api_url']}).")
        else:
            safe_log("[AsRun] Ledger ativo só localmente (defina RADIOHUB_API_URL, RADIOHUB_STATION_ID "
                     "e RADIOHUB_AGENT_TOKEN para enviar à plataforma).")

        app = QCoreApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(lambda: self.as_run.end_all("SHUTDOWN"))

    def _as_run_config(self):
        get = self.settings_service.get
        api_url = (os.environ.get("RADIOHUB_API_URL") or get("radiohubApiUrl", "") or "").strip()
        station_id = (os.environ.get("RADIOHUB_STATION_ID") or get("radiohubStationId", "") or "").strip()
        token = (os.environ.get("RADIOHUB_AGENT_TOKEN") or "").strip()
        return {
            "api_url": api_url,
            "station_id": station_id or "local",
            "token": token,
            "sync_enabled": bool(api_url and station_id and token),
        }

    def _as_run_sync_async(self):
        """Sends pending rows on a worker thread (network I/O never blocks the Qt thread)."""
        if not self._as_run_sync_lock.acquire(blocking=False):
            return  # previous sync still running
        cfg = self._as_run_config()

        def work():
            try:
                sent = self.as_run_recorder.sync_pending_to_api(cfg["api_url"], cfg["token"])
                if sent:
                    safe_log(f"[AsRun] {sent} registro(s) enviados à plataforma.")
            except Exception as e:
                safe_log(f"[AsRun] Envio adiado (fila offline mantida): {e}")
            finally:
                self._as_run_sync_lock.release()

        threading.Thread(target=work, name="as-run-sync", daemon=True).start()

    # ── hooks called from the playback paths ────────────────────────────────
    def _as_run_source(self):
        return "AUTO_DJ" if getattr(self, "_playout_mode", "AUTO") == "AUTO" else "MANUAL"

    def _as_run_main_started(self, path, category, source=None):
        tracker = getattr(self, "as_run", None)
        if tracker:
            tracker.begin("main", path, category, source=source or self._as_run_source())

    def _as_run_end(self, channel, reason="COMPLETED"):
        tracker = getattr(self, "as_run", None)
        if tracker:
            tracker.end(channel, reason)

    def _as_run_begin(self, channel, path, category, is_active=None, source="OVERLAY"):
        tracker = getattr(self, "as_run", None)
        if tracker:
            tracker.begin(channel, path, category, source=source, is_active=is_active)

    def _as_run_on_player_state(self):
        tracker = getattr(self, "as_run", None)
        if not tracker:
            return
        try:
            paused = bool(self.player.is_paused)
        except Exception:
            return
        (tracker.pause if paused else tracker.resume)("main")

    def _as_run_cartridge_started(self, index):
        tracker = getattr(self, "as_run", None)
        if not tracker or index not in (getattr(self._cartridge_ctrl, "_active_slots", None) or []):
            return  # slot was empty or did not start
        path = self.cartridge.get_path(index)
        tracker.begin(
            f"cartridge:{index}", path, "cartucho", source="MANUAL",
            is_active=lambda: self.player.is_cartridge_slot_playing(index),
        )
