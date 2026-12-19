"""
Backend glue for the daily log (P3-1) and fixed-time items (P3-2).

- A 500 ms clock checks the playlist for items with a fixed time.
  hard: cuts what is on air at the time (waits only behind another hard item).
  soft: becomes pending and takes the air when the current item ends.
  The sequence then resumes where it was (``PlaylistManager.sequence_anchor``).
- The playlist in force is saved as today's typed ``DailyLog`` in
  ``data/daily_logs.db`` a couple of seconds after each change.
"""

import os
from datetime import datetime

from PyQt6.QtCore import QTimer, pyqtSlot

from src.agent.fixed_time import (
    clear_fixed_time,
    due_items,
    fixed_time_of,
    index_of_id,
    is_fixed,
    mark_fired,
    parse_hhmmss,
    set_fixed_time,
)
from src.utils.audio_utils import safe_log

LOG_DB_PATH = os.path.join("data", "daily_logs.db")
TICK_MS = 500
LOG_SAVE_DEBOUNCE_MS = 2000


def timing_hook(host, method: str, *args, default=None, **kwargs):
    """Calls a timing hook when the host has the mixin (partial hosts in tests don't)."""
    fn = getattr(host, method, None)
    if not callable(fn):
        return default
    try:
        return fn(*args, **kwargs)
    except Exception as e:  # the clock must never interrupt playback
        safe_log(f"[Timing] {method} falhou: {e}")
        return default


class BackendTimingMixin:
    """Fixed-time items on the live playlist and the persisted daily log."""

    def _setup_timing(self):
        from src.spec.log_model import LogStore

        self._timing_now = datetime.now
        self._timing_tick_timer = QTimer(self)
        self._timing_tick_timer.setInterval(TICK_MS)
        self._timing_tick_timer.timeout.connect(self._timing_tick)
        self._timing_tick_timer.start()

        self.log_store = LogStore(LOG_DB_PATH)
        self._log_save_timer = QTimer(self)
        self._log_save_timer.setSingleShot(True)
        self._log_save_timer.setInterval(LOG_SAVE_DEBOUNCE_MS)
        self._log_save_timer.timeout.connect(self._save_daily_log)
        self.playlist.changed.connect(self._log_save_timer.start)
        self._log_save_timer.start()

    # ── clock ───────────────────────────────────────────────────────────────
    def _timing_tick(self, now=None):
        now = now or self._timing_now()
        items = self.playlist.items
        pending = self.playlist.pending_fixed_ids
        changed = False
        for due in due_items(items, now):
            item = items[due.index]
            mark_fired(item, now)
            changed = True
            label = f"'{item.get('title', '')}' ({due.mode} {now:%H:%M:%S})"
            if getattr(self, "_playout_mode", "AUTO") == "MANUAL":
                safe_log(f"[Timing] Horário fixo não executado (modo MANUAL): {label}")
                continue
            if due.mode == "soft" or self._timing_hard_must_wait():
                if due.item_id not in pending:
                    pending.append(due.item_id)
                safe_log(f"[Timing] Horário fixo aguardando o item no ar terminar: {label}")
                continue
            if not self.player.is_playing:
                safe_log(f"[Timing] Horário fixo perdido (playout parado): {label}")
                continue
            safe_log(f"[Timing] Horário fixo HARD: cortando o item no ar para {label}")
            self._timing_take_air(due.index)
        if changed:
            self._sync_playlist_model()

    def _timing_hard_must_wait(self):
        """A hard start never cuts another hard-fixed item that is still on air."""
        current = self.playlist.current_path
        ft = fixed_time_of(current)
        return bool(ft and ft[0] == "hard" and self.player.is_playing)

    def _timing_take_air(self, index):
        anchor = self.playlist.sequence_anchor
        if anchor is None:
            current = self.playlist.current_index
            anchor = current if current >= 0 else None
        self._playing_jingle = False
        self.playIndex(index)
        self.playlist.set_sequence_anchor(anchor)

    def _timing_on_track_ended(self):
        """Called first thing at the end of a main-deck item; True when a soft start took the air."""
        pending = self.playlist.pending_fixed_ids
        if not pending or getattr(self, "_playout_mode", "AUTO") == "MANUAL":
            return False
        while pending:
            item_id = pending.pop(0)
            index = index_of_id(self.playlist.items, item_id)
            if index < 0:
                continue  # removed from the list meanwhile
            safe_log(f"[Timing] Horário fixo SOFT entrando no ar: '{self.playlist.items[index].get('title', '')}'")
            self._timing_take_air(index)
            return True
        return False

    # ── daily log (P3-1) ────────────────────────────────────────────────────
    def _timing_station_id(self):
        cfg = getattr(self, "_as_run_config", None)
        if callable(cfg):
            station = cfg().get("station_id")
            if station and station != "local":
                return station
        return "default"

    def _save_daily_log(self):
        from src.spec.log_model import DailyLog, playlist_item_to_log_item

        try:
            items = [playlist_item_to_log_item(dict(it), source="PLAYLIST")
                     for it in self.playlist.items if isinstance(it, dict)]
            log = DailyLog(log_date=self._timing_now().date().isoformat(),
                           station_id=self._timing_station_id(), source="LOCAL", items=items)
            self.log_store.save_log(log)
        except Exception as e:
            safe_log(f"[Timing] Falha ao gravar o log do dia: {e}")

    # ── slots for the UI ────────────────────────────────────────────────────
    @pyqtSlot(int, str, str, result=bool)
    def setItemFixedTime(self, index, time_text, mode):
        """Gives playlist row `index` a fixed air time ('HH:MM[:SS]', mode 'hard' or 'soft')."""
        seconds = parse_hhmmss(time_text)
        items = self.playlist.items
        if seconds is None or mode not in ("hard", "soft") or not (0 <= index < len(items)):
            return False
        set_fixed_time(items[index], seconds, mode)
        self._timing_after_edit()
        return True

    @pyqtSlot(int)
    def clearItemFixedTime(self, index):
        items = self.playlist.items
        if 0 <= index < len(items) and isinstance(items[index], dict):
            item_id = str(items[index].get("id"))
            if item_id in self.playlist.pending_fixed_ids:
                self.playlist.pending_fixed_ids.remove(item_id)
            clear_fixed_time(items[index])
            self._timing_after_edit()

    @pyqtSlot(int, result=bool)
    def isItemFixedTime(self, index):
        items = self.playlist.items
        return 0 <= index < len(items) and is_fixed(items[index])

    def _timing_after_edit(self):
        self.playlist.changed.emit()
        self.playlistChanged.emit()
        self._sync_playlist_model()
