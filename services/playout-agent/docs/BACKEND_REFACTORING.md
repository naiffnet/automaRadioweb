# 🏗️ Proposta de Refatoração: Backend.py

> **Status**: Planejado | **Prioridade**: P2 | **Esforço**: 4-6 horas

---

## 📊 Situação Atual

O arquivo `backend.py` está com **653 linhas** e **62 métodos**, violando o princípio de responsabilidade única.

### Métodos por Categoria

| Categoria | Qtd | Métodos |
|-----------|-----|---------|
| **Player** | 8 | play, pause, stop, next, previous, playIndex, seek, setVolume |
| **Playlist** | 7 | addToPlaylist, removeFromPlaylist, moveInPlaylist, loadPlaylistFromFile, savePlaylistToFile, getPlaylist, addFolderToPlaylist |
| **Audio DSP** | 12 | setPreamp, setEnhancer, setDesser, setLowCut, setRatio, setSpatialWidth/Room/Wet, setFadeIn/Out, setEqBand, setManualEqBands |
| **Cartridge** | 4 | loadSlot, clearSlot, setSlotColor, playSlot |
| **Explorer** | 3 | listDir, getParentDir, explorerPath |
| **Settings** | 4 | settings, updateSettings, setTheme, _reset_audio_settings_to_factory |
| **Metadata** | 6 | currentTrack, currentArtist, nextTrackName, getAudioDetails, normalizeFile, _update_info |

---

## 🎯 Arquitetura Proposta

```
src/backend/
├── __init__.py              # Re-exports (mantém compatibilidade com QML)
├── backend.py               # Fachada central (apenas properties e signals)
│
├── controllers/
│   ├── __init__.py
│   ├── player_facade.py     # Controles de reprodução
│   ├── playlist_facade.py   # Operações de playlist
│   ├── audio_dsp_facade.py  # Controles de DSP (EQ, compressor, etc)
│   ├── cartridge_facade.py  # Slots de áudio rápido
│   └── explorer_facade.py   # Navegação de arquivos
│
├── services/                # Já existente ✅
│   ├── cartridge_service.py
│   ├── explorer_service.py
│   ├── history_service.py
│   └── tts_service.py
│
└── models/                  # Já existente ✅
    └── playlist_model.py
```

---

## 📝 Mudanças Necessárias

### 1. Backend.py (Fachada)
```python
class Backend(QObject):
    """Ponte QML - apenas signals e properties"""
    
    def __init__(self):
        # Inicializa facades
        self.player = PlayerFacade()
        self.playlist_ctrl = PlaylistFacade()
        self.audio_dsp = AudioDSPFacade()
        # ...
        
        # Conecta signals
        self.player.stateChanged.connect(self.playerStateChanged.emit)
```

### 2. QML Import Changes
```qml
// Antes
Backend.play()
Backend.setPreamp(0.5)

// Depois (se expor facades diretamente)
Backend.player.play()
Backend.audioDsp.setPreamp(0.5)

// OU manter compatibilidade (recomendado)
Backend.play()  // Delega para self.player.play()
```

---

## ⚠️ Riscos e Mitigações

| Risco | Mitigação |
|-------|-----------|
| Quebrar calls do QML | Manter métodos wrapper no Backend |
| Perda de signals | Re-emit todos na fachada |
| Complexidade adicional | Documentar bem a arquitetura |

---

## 📅 Plano de Execução

1. **Fase 1**: Criar `controllers/` vazio
2. **Fase 2**: Mover AudioDSP (12 métodos, menos crítico)
3. **Fase 3**: Testar extensivamente
4. **Fase 4**: Mover Playlist (7 métodos)
5. **Fase 5**: Mover Player (8 métodos)
6. **Fase 6**: Cleanup e documentação

---

> Esta refatoração pode ser feita incrementalmente sem quebrar o sistema existente.
