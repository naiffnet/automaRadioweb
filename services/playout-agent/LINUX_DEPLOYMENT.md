# Guia de Migração e Execução no Linux - MediaPlayout v2.0

> **Status:** Este aplicativo foi otimizado para **Windows**. 
> Este guia contém o roteiro técnico necessário caso você deseje portá-lo para Linux no futuro.

---

## 📋 1. Dependências do Sistema (SO)

Diferente do Windows onde usamos `.exe` e instaladores, no Linux (ex: Ubuntu/Debian) você deve instalar as bibliotecas de sistema via terminal:

```bash
# Dependências essenciais
sudo apt update
sudo apt install python3-pip vlc libvlc-dev ffmpeg libportaudio2

# Dependências para Interface Gráfica (Qt6)
sudo apt install libxcb-cursor0 libxcb-xinerama0 libqt6gui6
```

---

## ⚙️ 2. Ambiente Python

Use um ambiente virtual para evitar conflitos com o Python do sistema:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

## 🛠️ 3. Ajustes de Código Necessários

Para que o app funcione 100% no Linux, os seguintes ajustes pontuais seriam necessários:

### A. Tratamento de Caminhos (Paths)
No Windows, os diálogos de arquivo do QML retornam `file:///C:/...`. No Linux, eles retornam `file:///home/...`.
O código atual faz `.replace("file:///", "")`, o que funciona no Windows (sobra `C:/...`), mas no Linux removeria a barra inicial crucial (sobraria `home/...` em vez de `/home/...`).

**Solução recomendada:**
Adicionar um método no `Backend.py` para converter URLs de forma segura:
```python
@pyqtSlot(str, result=str)
def urlToPath(self, url_str):
    from PyQt6.QtCore import QUrl
    return QUrl(url_str).toLocalFile()
```

### B. Case-Sensitivity
O Linux diferencia maiúsculas de minúsculas (`Audio.mp3` != `audio.mp3`). Certifique-se de que todos os `import` e caminhos de arquivos de assets sigam exatamente o nome no disco.

### C. Piper TTS (Voz)
O Piper funciona nativamente no Linux, mas você deve garantir que o binário do Python tenha permissão de execução para rodar o subprocesso da voz.

---

## 🎵 4. Configuração de Áudio (VLC)

No Linux, o VLC pode tentar usar o driver **ALSA** ou **PulseAudio**. Caso haja problemas com o player auxiliar (Overlay), pode ser necessário forçar o driver no `vlc.Instance`:

```python
# No engine.py, talvez seja necessário adicionar:
args.append('--aout=pulse') # Ou 'alsa'
```

---

## 🚀 5. Como Executar

Após os ajustes acima e a instalação das dependências:

```bash
python3 main_qml.py
```

---

*Documento criado em 2026-02-02 como referência técnica para portabilidade futura.*
