from src.utils.audio_utils import safe_log

# Maior volume que o VLC aceita (200 % = +18 dB pela curva cúbica)
VLC_MAX_VOLUME = 200


def vlc_volume(master_pct: float, amplitude: float, fade: float = 1.0) -> int:
    """Volume do VLC (%) para multiplicar a amplitude do som por ``amplitude``.

    O VLC aplica o volume em curva cúbica: v % vira amplitude (v/100)³, abaixo
    e acima de 100 % (medido no PCM que ele entrega: 50 % = -18 dB, 126 % = +6 dB).
    Ganhos em amplitude (loudness da faixa, ducking, crossfade) passam pela raiz
    cúbica; o master do operador e o fade continuam na escala do próprio VLC.
    """
    amplitude = max(0.0, float(amplitude))
    value = float(master_pct) * float(fade) * (amplitude ** (1.0 / 3.0))
    return int(round(max(0.0, min(VLC_MAX_VOLUME, value))))


class EngineVLCMixerMixin:
    """Mixin para controle de volume, ducking, fade e VU Meter no VLC."""

    # ── P2-3 / P2-5: per-deck gains, crossfade and ramped ducking ─────────
    MIX_TICK_MS = 25

    def _mix_state(self):
        """Lazy per-deck state (engine __init__ predates it)."""
        if not hasattr(self, "_deck_gain"):
            from src.audio.transitions import DuckEnvelope
            self._deck_gain = {}      # deck -> linear loudness gain of the loaded track
            self._deck_xfade = {}     # deck -> crossfade multiplier
            self._xfade = None        # (CrossfadeState, start_ms, old_deck, new_deck)
            self._duck_env = DuckEnvelope()
            self.deck_gain_sink = getattr(self, "deck_gain_sink", None)  # internal encoder mixer
        return self

    def _now_ms(self) -> float:
        import time
        return time.monotonic() * 1000.0

    def _ensure_mix_timer(self):
        if getattr(self, "_mix_timer", None) is None:
            from PyQt6.QtCore import QTimer
            self._mix_timer = QTimer(self)
            self._mix_timer.timeout.connect(self._mix_tick)
        if not self._mix_timer.isActive():
            self._mix_timer.start(self.MIX_TICK_MS)

    def _decks(self):
        return [d for d in (getattr(self, "_player_a", None), getattr(self, "_player_b", None)) if d]

    def _deck_volume(self, deck) -> int:
        """master x (fade, active deck) na escala do VLC; ducking x ganho da faixa x crossfade em amplitude."""
        self._mix_state()
        amplitude = self._ducking_multiplier * self._deck_gain.get(deck, 1.0) * self._deck_xfade.get(deck, 1.0)
        fade = self._fade_multiplier if deck is self.player else 1.0
        # Reforço de faixa baixa vai acima de 100 %: o ganho já vem limitado
        # pelo pico real (truePeakCeiling), então não leva o som à distorção.
        return vlc_volume(self._master_volume, amplitude, fade)

    def _push_port_gains(self):
        """Crossfade/track gains for the internal encoder mixer (VLC volume does not reach UDP sout)."""
        sink = getattr(self, "deck_gain_sink", None)
        if not sink:
            return
        ports = getattr(self, "_streaming_ports", {})
        gains = {}
        for deck, name in ((getattr(self, "_player_a", None), "player_a"), (getattr(self, "_player_b", None), "player_b")):
            if deck and name in ports:
                g = self._deck_gain.get(deck, 1.0) * self._deck_xfade.get(deck, 1.0)
                if deck is self.player:
                    g *= self._fade_multiplier
                gains[ports[name]] = g
        try:
            sink(gains)
        except Exception as e:
            safe_log(f"AudioEngine: deck gains -> mixer: {e}")

    def set_track_gain_db(self, gain_db: float, deck=None, ramp_ms: int = 0):
        """Loudness normalisation gain of the track on ``deck`` (default: the deck on air).

        ``ramp_ms`` > 0: chega ao novo ganho aos poucos (medição que terminou com a
        música já no ar), para o ouvinte não perceber um degrau de volume.
        """
        from src.audio.transitions import db_to_gain
        self._mix_state()
        deck = deck or self.player
        if not deck:
            return
        target = db_to_gain(float(gain_db or 0.0))
        ramps = self.__dict__.setdefault("_gain_ramps", {})
        if ramp_ms and ramp_ms > 0:
            ramps[deck] = (self._deck_gain.get(deck, 1.0), target, self._now_ms(), float(ramp_ms))
            self._ensure_mix_timer()
            return
        ramps.pop(deck, None)
        self._deck_gain[deck] = target
        self._apply_effective_volume()

    def _advance_gain_ramps(self, now) -> bool:
        """Move os ganhos em rampa (em dB, linear no tempo). True enquanto alguma não terminou."""
        import math
        ramps = self.__dict__.get("_gain_ramps") or {}
        for deck, (start_g, end_g, t0, dur) in list(ramps.items()):
            k = min(1.0, max(0.0, (now - t0) / dur))
            a = 20 * math.log10(max(start_g, 1e-6))
            b = 20 * math.log10(max(end_g, 1e-6))
            self._deck_gain[deck] = 10 ** ((a + (b - a) * k) / 20)
            if k >= 1.0:
                self._deck_gain[deck] = end_g
                ramps.pop(deck, None)
        return bool(ramps)

    def configure_ducking(self, depth_db: float = -9.0, attack_ms: int = 300, release_ms: int = 800):
        self._mix_state()
        env = self._duck_env
        env.depth_db, env.attack_ms, env.release_ms = min(0.0, float(depth_db)), int(attack_ms), int(release_ms)

    def crossfade_to(self, path: str, transition, gain_db: float = 0.0, start_ms: int = 0) -> bool:
        """Loads ``path`` on the free deck and overlaps it with the one on air."""
        from src.audio.transitions import CrossfadeState, db_to_gain
        self._mix_state()
        old = self.player
        a, b = getattr(self, "_player_a", None), getattr(self, "_player_b", None)
        if not (a and b and old in (a, b)):
            return False
        new_id = "player_b" if old is a else "player_a"
        new = b if old is a else a
        # a running simple fade-out would emit trackEnded: the crossfade owns the old deck now
        self._fade_timer.stop()
        self._is_fading_in = self._is_fading_out = False
        if self._xfade:  # a crossfade still running: finish it at once
            prev_old = self._xfade[2]
            if prev_old is not new:
                prev_old.stop()
            self._xfade = None
        new.stop()
        if not self.load(path, new_id, start_ms=start_ms):
            return False
        state = CrossfadeState(transition)
        out_g, in_g, _, _ = state.gains(0)
        self.__dict__.get("_gain_ramps", {}).pop(new, None)
        self._deck_gain[new] = db_to_gain(float(gain_db or 0.0))
        self._deck_xfade[new] = in_g
        self._deck_xfade[old] = out_g
        self._fade_multiplier = 1.0
        self._temp_disable_fade = True
        self._apply_effective_volume()
        new.play()
        self._was_playing = True
        self._xfade = [state, self._now_ms(), old, new, False]  # last: old deck stopped
        self._ensure_mix_timer()
        safe_log(f"AudioEngine: Crossfade {transition.fade_out_ms}/{transition.fade_in_ms} ms ({transition.curve})")
        return True

    def is_crossfading(self) -> bool:
        return bool(getattr(self, "_xfade", None))

    def _mix_tick(self):
        self._mix_state()
        now = self._now_ms()
        self._ducking_multiplier = self._duck_env.update(now)
        busy = not self._duck_env.settled
        if self._advance_gain_ramps(now):
            busy = True
        if self._xfade:
            state, start, old, new, old_stopped = self._xfade
            out_g, in_g, out_done, in_done = state.gains(now - start)
            self._deck_xfade[new] = in_g
            if out_done:
                if not old_stopped:
                    try:
                        old.stop()
                    except Exception:
                        pass
                    self._xfade[4] = True
                self._deck_xfade[old] = 1.0
            else:
                self._deck_xfade[old] = out_g
            if out_done and in_done:
                self._xfade = None
            else:
                busy = True
        self._apply_effective_volume()
        if not busy and getattr(self, "_mix_timer", None):
            self._mix_timer.stop()

    def stop_other_deck(self):
        """Stops the off-air deck (used by stop() during a crossfade)."""
        self._mix_state()
        for deck in self._decks():
            if deck is not self.player:
                try:
                    deck.stop()
                except Exception:
                    pass
                self._deck_xfade[deck] = 1.0
        self._xfade = None

    def set_volume(self, volume: int):
        """Define o volume master."""
        self._master_volume = int(volume)
        safe_log(f"AudioEngine: Volume Master definido para {volume}%")
        self._apply_effective_volume()

    def _apply_effective_volume(self):
        """Volume of each deck = master x ducking x fade x track gain x crossfade."""
        self._mix_state()
        for deck in self._decks():
            deck.audio_set_volume(self._deck_volume(deck))

        # Sincroniza o ponteiro 'player' se for diferente de A ou B (ex: overlay)
        if hasattr(self, 'player') and self.player and self.player not in self._decks():
            self.player.audio_set_volume(vlc_volume(self._master_volume, self._ducking_multiplier, self._fade_multiplier))
        self._push_port_gains()

    def set_ducking(self, active: bool):
        """Music under voice: ramps to the ducking depth (attack) and back (release)."""
        self._mix_state()
        self._duck_env.set_active(active, self._now_ms())
        safe_log(f"AudioEngine: Ducking {'ATIVADO' if active else 'DESATIVADO'} ({self._duck_env.depth_db} dB)")
        self._ensure_mix_timer()

    def get_volume(self) -> int:
        return self._master_volume

    def set_fade_in_duration(self, duration_ms: int):
        self._fade_in_duration = int(duration_ms)
        safe_log(f"AudioEngine: Fade-In: {duration_ms}ms")

    def set_fade_out_duration(self, duration_ms: int):
        self._fade_out_duration = int(duration_ms)
        safe_log(f"AudioEngine: Fade-Out: {duration_ms}ms")

    def _start_fade_in(self):
        if getattr(self, '_is_fading_in', False) or self._fade_in_duration <= 0:
            return
        self._is_fading_in = True
        self._is_fading_out = False
        self._fade_multiplier = 0.0
        self._fade_progress = 0.0  # Progresso linear [0..1]
        num_steps = max(1, self._fade_in_duration // 25)
        self._fade_step = 1.0 / num_steps
        self._fade_timer.start(25)  # 40Hz para suavidade
        safe_log(f"AudioEngine: Fade-In INICIADO ({self._fade_in_duration}ms, {num_steps} steps)")

    def _start_fade_out(self):
        if getattr(self, '_is_fading_out', False) or self._fade_out_duration <= 0:
            return
        self._is_fading_out = True
        self._is_fading_in = False
        self._fade_progress = 0.0  # Progresso linear [0..1]
        num_steps = max(1, self._fade_out_duration // 25)
        self._fade_step = 1.0 / num_steps
        self._fade_timer.start(25)  # 40Hz para suavidade
        safe_log(f"AudioEngine: Fade-Out INICIADO ({self._fade_out_duration}ms, {num_steps} steps)")

    def get_live_levels(self) -> list:
        """VU levels [L, R]; [0, 0] when there is no real measurement (never synthetic)."""
        levels = self.get_content_levels()
        return levels if levels is not None else [0.0, 0.0]

    def get_content_levels(self):
        """
        Level of the playing file at the current position (pre-analysed RMS x
        master volume x fades x ducking). Returns None while the analysis is not
        available, so callers can tell "unknown" from "silent".
        """
        if not self.is_playing():
            return [0.0, 0.0]

        if not self._audio_levels:
            return None  # analysis not ready (or FFmpeg missing): unknown, not silent

        # 1. Obtém o sample da waveform baseada na posição atual
        pos = self.get_position()
        idx = pos // self._levels_chunk_ms
        
        if 0 <= idx < len(self._audio_levels):
            rms_l, rms_r = self._audio_levels[idx]
            
            # 2. Aplica multiplicadores de ganho dinâmico (PGM Logic)
            gain = (self._master_volume / 100.0) * self._fade_multiplier * self._ducking_multiplier
            final_l = min(1.0, rms_l * gain)
            final_r = min(1.0, rms_r * gain)
            
            return [final_l, final_r]
            
        return [0.0, 0.0]

    def _update_fade(self):
        """Precision Fading v37: Curva quadrática a 40Hz."""
        if not hasattr(self, 'player') or not self.player:
            self._fade_timer.stop()
            return

        if self._is_fading_in:
            self._fade_progress = min(1.0, self._fade_progress + self._fade_step)
            # Curva Ease-Out (quadrática): sobe rápido no início, suaviza no final
            self._fade_multiplier = 1.0 - (1.0 - self._fade_progress) ** 2
            self._apply_effective_volume()
            if self._fade_progress >= 1.0:
                self._fade_timer.stop()
                self._is_fading_in = False
                self._fade_multiplier = 1.0
                self._apply_effective_volume()
                safe_log("AudioEngine: Fade-In CONCLUÍDO")

        elif self._is_fading_out:
            self._fade_progress = min(1.0, self._fade_progress + self._fade_step)
            # Curva Ease-In (quadrática): desce suave no início, acelera no final
            self._fade_multiplier = (1.0 - self._fade_progress) ** 2
            self._apply_effective_volume()
            if self._fade_progress >= 1.0:
                self._fade_timer.stop()
                self._is_fading_out = False
                self._fade_multiplier = 0.0
                self.trackEnded.emit()


    # --- LÓGICA DE FADE PARA CARTUCHEIRA (v31.0) ---
    def _apply_cartridge_effective_volume(self):
        if hasattr(self, 'cartridge_player') and self.cartridge_player:
            effective_vol = int(self._cartridge_volume * self._cartridge_fade_multiplier)
            self.cartridge_player.audio_set_volume(effective_vol)

    def _start_cartridge_fade_in(self):
        if getattr(self, '_is_cartridge_fading_in', False) or self._fade_in_duration <= 0:
            return
        self._is_cartridge_fading_in = True
        self._is_cartridge_fading_out = False
        self._cartridge_fade_multiplier = 0.0
        self._cartridge_fade_progress = 0.0
        num_steps = max(1, self._fade_in_duration // 25)
        self._cartridge_fade_step = 1.0 / num_steps
        self._cartridge_fade_timer.start(25)
        safe_log(f"AudioEngine: Cartucheira Fade-In INICIADO ({self._fade_in_duration}ms)")

    def _start_cartridge_fade_out(self):
        if getattr(self, '_is_cartridge_fading_out', False) or self._fade_out_duration <= 0:
            return
        self._is_cartridge_fading_out = True
        self._is_cartridge_fading_in = False
        self._cartridge_fade_progress = 0.0
        num_steps = max(1, self._fade_out_duration // 25)
        self._cartridge_fade_step = 1.0 / num_steps
        self._cartridge_fade_timer.start(25)
        safe_log(f"AudioEngine: Cartucheira Fade-Out INICIADO ({self._fade_out_duration}ms)")

    def _update_cartridge_fade(self):
        """Precision Fading v37 para cartucheira."""
        if not hasattr(self, 'cartridge_player') or not self.cartridge_player:
            self._cartridge_fade_timer.stop()
            return

        if self._is_cartridge_fading_in:
            self._cartridge_fade_progress = min(1.0, self._cartridge_fade_progress + self._cartridge_fade_step)
            self._cartridge_fade_multiplier = 1.0 - (1.0 - self._cartridge_fade_progress) ** 2
            self._apply_cartridge_effective_volume()
            if self._cartridge_fade_progress >= 1.0:
                self._cartridge_fade_timer.stop()
                self._is_cartridge_fading_in = False
                self._cartridge_fade_multiplier = 1.0
                self._apply_cartridge_effective_volume()
                safe_log("AudioEngine: Cartucheira Fade-In CONCLUÍDO")

        elif self._is_cartridge_fading_out:
            self._cartridge_fade_progress = min(1.0, self._cartridge_fade_progress + self._cartridge_fade_step)
            self._cartridge_fade_multiplier = (1.0 - self._cartridge_fade_progress) ** 2
            self._apply_cartridge_effective_volume()
            if self._cartridge_fade_progress >= 1.0:
                self._cartridge_fade_timer.stop()
                self._is_cartridge_fading_out = False
                self.cartridge_player.stop()
                self.cartridgeEnded.emit()


