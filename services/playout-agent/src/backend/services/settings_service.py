"""
=====================================================================
NOME DO MÓDULO: SettingsService
DESCRIÇÃO: Gerenciamento centralizado de configurações e persistência.
RESPONSABILIDADE: Carregar, salvar e fornecer valores padrão do sistema.
MANUTENÇÃO: Adicione novos campos nos dicionários de defaults aqui.
=====================================================================
"""

import os

from src.utils.storage import load_config, save_config


class SettingsService:
    def __init__(self):
        self.defaults = {
            "masterFolder": "D:/RME OK",
            "stationName": "MediaPlayout",
            "stationLogo": "",
            "audioMode": "auto",
            "audioPreamp": 0.0,
            "eqBands": [0.0] * 16,
            "compressorThreshold": -20.0,
            "compressorRatio": 4.0,
            "spatialWidth": 1.0,
            "spatialRoom": 0.2,
            "enhancerLevel": 0.0,
            "desserLevel": 0.0,
            "lowCutEnabled": False,
            "themeName": "obsidian",
            "fadeInDuration": 0,
            "fadeOutDuration": 0,
            "playlistOutputDevice": "",
            "prelistenDeviceId": -1,
            "streamingCaptureDevice": "",
            "microphoneDevice": "",
            # P1: keep the station on air
            "deadAirProtection": True,
            "deadAirSeconds": 10,
            "emergencyFolder": "",
            "audioOutputModule": "auto",  # auto | directsound | mmdevice | pulse | alsa | headless ...
            # P2: professional sound
            "loudnessNormalization": True,
            "loudnessTarget": -14.0,       # LUFS: -14 rádio web/comunitária (alto, sem distorcer); -23 FM/TV (Portaria 354)
            "truePeakCeiling": -1.0,       # dBTP
            "crossfadeMs": 1500,           # 0 = hard cuts
            "crossfadeCurve": "equal_power",  # linear | equal_power | s_curve
            "duckDepthDb": -9.0,
            "duckAttackMs": 300,
            "duckReleaseMs": 800,
        }

        self.ai_defaults = {
            "aiEnabled": True,
            "songAnnouncerEnabled": True,
            "songAnnouncerFrequency": 3,
            "songAnnouncerVoice": "locutor1",
            "songAnnouncerStyle": "natural",
            "vinhetasEnabled": False,
            "vinhetasPath": "",
            "carimbosEnabled": False,
            "carimbosPath": "",
            "carimbosOffset": 5,
            # P2-6: imaging rules (every N songs / M minutes, min gap, hour bands "06-10,17-20")
            "vinhetasEveryNSongs": 1,
            "vinhetasEveryMinutes": 0,
            "vinhetasMinGapMinutes": 0,
            "vinhetasHours": "",
            "carimbosEveryNSongs": 1,
            "carimbosEveryMinutes": 0,
            "carimbosMinGapMinutes": 0,
            "carimbosHours": "",
            "newsHourEnabled": True,
            "newsHourSource": "g1",
            "newsHourCategory": "geral",
            "newsHourMaxNews": 5,
            "newsHourSchedule": ["07:00", "12:00", "19:00"],
            "newsCacheInterval": 6,
            "newsAudioEnabled": False,
            "newsAudioMaxDuration": 300,
            "newsCategories": ["geral", "politica", "economia", "esportes", "tecnologia", "entretenimento", "internacional", "ciencia", "natureza", "educacao", "turismo", "loterias", "curiosidades"],
            "userState": "PR",
            "newsTeams": "",
            "weatherEnabled": True,
            "weatherCity": "São Paulo",
            "weatherApiKey": "",
            "weatherSchedule": ["06:00", "12:00", "18:00"],
            "musicBlockEnabled": True,
            "musicBlockThreshold": 3,
            "historyNarratorEnabled": True,
            "historyNarratorChance": 20,
            "whatsappReaderEnabled": True,
            "whatsappAutoRead": True,
            "schedulerEnabled": True,
            # Granular AI Settings
            "weatherVoice": "locutor1",
            "weatherSpeed": 0.0,
            "newsVoice": "locutor1",
            "newsSpeed": 0.0,
            "songsVoice": "locutor1",
            "songsSpeed": 0.0,
            "whatsappVoice": "locutor1",
            "whatsappSpeed": 0.0,
            "historyVoice": "locutor1",
            "historySpeed": 0.0,
        }

        self.startup_defaults = {
            "startupMode": "resume",
            "startupDelay": 2,
            "defaultPlaylist": "",
            "lastPlaylist": "",
            "lastTrackIndex": 0,
        }

        self._settings = self.load()

    def load(self, custom_path=None):
        """Carrega configurações mesclando com os defaults"""
        data = load_config(custom_path or "app_settings") or {}

        # Mescla todos os grupos de defaults
        all_defaults = {**self.defaults, **self.ai_defaults, **self.startup_defaults}

        for k, v in all_defaults.items():
            if k not in data:
                data[k] = v

        # Validação específica (ex: eqBands)
        if "eqBands" in data:
            if len(data["eqBands"]) < 16:
                data["eqBands"] += [0.0] * (16 - len(data["eqBands"]))
            elif len(data["eqBands"]) > 16:
                data["eqBands"] = data["eqBands"][:16]

        # v7.0: Garante timestamps
        if "_fieldTimestamps" not in data:
            data["_fieldTimestamps"] = {}
        if "_lastModified" not in data:
            data["_lastModified"] = self._now()

        return data

    def switch_user_context(self, user_settings_path: str):
        """Troca o arquivo de configurações para o do usuário novo"""
        from src.utils.audio_utils import safe_log
        safe_log(f"[SettingsService] Trocando contexto para: {user_settings_path}")
        self._settings = self.load(user_settings_path)

    def save(self, data=None):
        """Persiste as configurações no disco com timestamps por campo."""
        import datetime
        now = self._now()
        if data:
            for key in data:
                if not key.startswith("_"):
                    self._settings.setdefault("_fieldTimestamps", {})[key] = now
            self._settings.update(data)
        self._settings["_lastModified"] = now
        save_config("app_settings", self._settings)

    def get(self, key, default=None):
        return self._settings.get(key, default)

    @property
    def all_settings(self):
        return self._settings

    # ═══════════════════════════════════════════════════════
    # SYNC: Merge offline configs (v7.0)
    # ═══════════════════════════════════════════════════════
    def merge_sync(self, remote_data: dict) -> dict:
        """
        Faz merge inteligente com dados de outra plataforma.
        Usa last-write-wins POR CAMPO com base nos timestamps.
        Retorna dict com os campos efetivamente alterados.
        """
        remote_ts = remote_data.get("_fieldTimestamps", {})
        local_ts = self._settings.get("_fieldTimestamps", {})
        changed = {}

        for key, value in remote_data.items():
            if key.startswith("_"):
                continue
            r_time = remote_ts.get(key, "")
            l_time = local_ts.get(key, "")
            # Se o campo remoto é mais recente ou não existe localmente
            if r_time > l_time or key not in self._settings:
                if self._settings.get(key) != value:
                    changed[key] = value

        if changed:
            self.save(changed)
        
        return changed

    def get_sync_payload(self) -> dict:
        """Retorna payload completo para sincronização entre plataformas."""
        return {
            "_syncVersion": 1,
            "_lastModified": self._settings.get("_lastModified", ""),
            "_fieldTimestamps": self._settings.get("_fieldTimestamps", {}),
            **{k: v for k, v in self._settings.items() if not k.startswith("_")}
        }

    # ═══════════════════════════════════════════════════════
    # PRESETS (v7.0)
    # ═══════════════════════════════════════════════════════
    def save_preset(self, name: str) -> bool:
        """Salva as configurações atuais como preset nomeado."""
        import os
        preset_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "presets")
        os.makedirs(preset_dir, exist_ok=True)
        # Remove campos internos do preset
        data = {k: v for k, v in self._settings.items() if not k.startswith("_")}
        preset = {"name": name, "_savedAt": self._now(), "settings": data}
        save_config(os.path.join("presets", name), preset)
        return True

    def load_preset(self, name: str) -> dict:
        """Carrega e aplica um preset nomeado. Retorna os campos aplicados."""
        preset = load_config(os.path.join("presets", name))
        if not preset or "settings" not in preset:
            return {}
        self.save(preset["settings"])
        return preset["settings"]

    def list_presets(self) -> list:
        """Lista presets disponíveis."""
        import os, glob, json
        preset_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "presets")
        if not os.path.exists(preset_dir):
            return []
        presets = []
        for f in glob.glob(os.path.join(preset_dir, "*.json")):
            try:
                with open(f, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                    presets.append({
                        "name": data.get("name", os.path.basename(f).replace(".json", "")),
                        "savedAt": data.get("_savedAt", ""),
                        "file": os.path.basename(f)
                    })
            except:
                pass
        return presets

    def delete_preset(self, name: str) -> bool:
        """Remove um preset."""
        import os
        preset_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "presets")
        path = os.path.join(preset_dir, f"{name}.json")
        if os.path.exists(path):
            os.remove(path)
            return True
        return False

    @staticmethod
    def _now() -> str:
        """Retorna timestamp ISO atual."""
        import datetime
        return datetime.datetime.utcnow().isoformat() + "Z"
