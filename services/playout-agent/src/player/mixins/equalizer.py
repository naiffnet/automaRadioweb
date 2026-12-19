import vlc

from src.utils.audio_utils import safe_log


class EngineEqualizerMixin:
    """Mixin para gestão de equalização e presets VLC."""

    EQ_PRESETS = {
        'flat': [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        'rock': [5, 4, 3, 1, -1, -1, 0, 2, 3, 4],
        'pop': [1, 3, 5, 4, 1, -1, -1, 1, 2, 3],
        'jazz': [3, 2, 1, 2, -2, -2, 0, 1, 2, 3],
        'classical': [4, 3, 2, 1, -1, -1, 0, 2, 3, 4],
        'bass_boost': [6, 5, 4, 2, 0, 0, 0, 0, 0, 0],
        'treble_boost': [0, 0, 0, 0, 0, 0, 2, 4, 5, 6],
        'vocal': [-2, -1, 0, 3, 5, 5, 3, 0, -1, -2],
        'loudness': [5, 4, 0, 0, -2, -2, 0, 0, 4, 5],
    }

    def _setup_equalizer(self):
        if not hasattr(self, 'player') or not self.player: return
        try:
            self.equalizer = vlc.AudioEqualizer()
            if getattr(self, '_processing_mode', 'auto') == 'manual':
                self._apply_manual_bands()
            else:
                self.apply_eq_preset(getattr(self, '_eq_preset', 'flat'))
            self.player.set_equalizer(self.equalizer)
        except Exception as e:
            safe_log(f"Equalizer setup error: {e}")

    def apply_eq_preset(self, preset_name: str):
        if not self.equalizer: return
        if preset_name in self.EQ_PRESETS:
            self._eq_preset = preset_name
            bands = self.EQ_PRESETS[preset_name]
            self.equalizer.set_preamp(0.0)
            for i, value in enumerate(bands):
                self.equalizer.set_amp_at_index(float(value), i)
            if self.player:
                self.player.set_equalizer(self.equalizer)

    def set_eq_band(self, band_index: int, value: float):
        if self.equalizer and 0 <= band_index < 10:
            self.equalizer.set_amp_at_index(float(value), band_index)
            if self.player: self.player.set_equalizer(self.equalizer)

    def set_manual_eq_band(self, band_index: int, value: float):
        if 0 <= band_index < 16:
            self._manual_bands[band_index] = float(value)
            if getattr(self, '_processing_mode', 'auto') == 'manual':
                self._apply_manual_bands()

    def set_manual_eq_bands(self, bands_list):
        if len(bands_list) == 16:
            self._manual_bands = [float(v) for v in bands_list]
            if getattr(self, '_processing_mode', 'auto') == 'manual':
                self._apply_manual_bands()

    def _apply_manual_bands(self):
        if not self.equalizer: return
        final_bands = self._manual_bands.copy()
        if self._lowcut_enabled:
            final_bands[0:4] = [-20.0, -20.0, -15.0, -5.0]
        if self._enhancer_level > 0:
            final_bands[14] += self._enhancer_level * 0.8
            final_bands[15] += self._enhancer_level * 1.0
        if self._desser_level > 0:
            final_bands[11:14] = [final_bands[11]-self._desser_level*0.4, final_bands[12]-self._desser_level*0.7, final_bands[13]-self._desser_level*0.9]

        vlc_bands = [0.0] * 10
        for i in range(10):
            idx = (i * 15) / 9
            idx_low = int(idx)
            idx_high = min(15, idx_low + 1)
            frac = idx - idx_low
            vlc_bands[i] = (1.0 - frac) * final_bands[idx_low] + frac * final_bands[idx_high]

        for i, value in enumerate(vlc_bands):
            self.equalizer.set_amp_at_index(max(-20.0, min(20.0, float(value))), i)
        if self.player: self.player.set_equalizer(self.equalizer)

    def set_preamp(self, value: float):
        if self.equalizer:
            self.equalizer.set_preamp(float(value))
            if self.player: self.player.set_equalizer(self.equalizer)

    def get_preamp(self) -> float:
        return self.equalizer.get_preamp() if self.equalizer else 0.0

    def get_eq_preset(self) -> str: return self._eq_preset
    def get_eq_presets(self) -> list: return list(self.EQ_PRESETS.keys())

    def set_enhancer(self, level: float):
        self._enhancer_level = float(level)
        if getattr(self, '_processing_mode', 'auto') == 'manual': self._apply_manual_bands()

    def set_desser(self, level: float):
        self._desser_level = float(level)
        if getattr(self, '_processing_mode', 'auto') == 'manual': self._apply_manual_bands()

    def set_lowcut(self, enabled: bool):
        self._lowcut_enabled = bool(enabled)
        if getattr(self, '_processing_mode', 'auto') == 'manual': self._apply_manual_bands()
