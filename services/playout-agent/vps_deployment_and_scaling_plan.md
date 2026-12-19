# Plano de Ação: Implantação e Escalabilidade em VPS
Este documento apresenta o guia arquitetural e o plano de ação passo a passo para implantar o **APP RADIOWEB (MediaPlayout v2.0 - RaaS)** em um servidor VPS (Virtual Private Server), além de detalhar como gerenciar múltiplas instâncias de rádios independentes no mesmo servidor de forma otimizada.

---

## 🏗️ Arquitetura de Produção (Visão Geral)

Para que o sistema seja robusto, isolado e fácil de escalar, a arquitetura recomendada utiliza **Docker** (para isolamento dos processos das rádios), **Caddy/Nginx** (como Proxy Reverso com HTTPS automático) e o **Icecast** (para distribuição do áudio aos ouvintes).

```mermaid
graph TD
    User([Ouvinte / Web Player]) -->|Porta 443 HTTPS| Proxy[Caddy / Nginx Proxy]
    Admin([Administrador / QML Local]) -->|Porta 443 HTTPS| Proxy
    
    subgraph VPS ["Servidor VPS"]
        Proxy -->|Subdomínio radio1.site.com| Container1[Contêiner Rádio 1 - Porta 5000]
        Proxy -->|Subdomínio radio2.site.com| Container2[Contêiner Rádio 2 - Porta 5001]
        Proxy -->|Transmissão Geral| Icecast[Servidor Icecast - Porta 8000]
        
        Container1 -->|Envia MP3/AAC| Icecast
        Container2 -->|Envia MP3/AAC| Icecast
        
        subgraph Volumes ["Armazenamento Persistente (Disco VPS)"]
            Vol1[(Banco SQLite + Configs Rádio 1)] <--> Container1
            Vol2[(Banco SQLite + Configs Rádio 2)] <--> Container2
            Media1[(Músicas/Vinhetas Rádio 1)] ---> Container1
            Media2[(Músicas/Vinhetas Rádio 2)] ---> Container2
        end
    end
    
    Icecast -->|Stream de Áudio| User
```

---

## 📝 Resposta Rápida: Múltiplas Instâncias de Rádios

> [!IMPORTANT]
> **Sim, é totalmente possível rodar instâncias de controladores de rádio separadas na mesma VPS.**
> Cada rádio funcionará como um aplicativo isolado em seu próprio contêiner, utilizando portas web diferentes (ex: `5000`, `5001`, `5002`) e caminhos de arquivos de áudio e bancos de dados distintos no disco do servidor.

---

## 🚀 Plano de Ação Passo a Passo

### Fase 1: Conteinerização (Dockerização)
Transformar o backend do aplicativo em uma imagem Docker portátil e leve.

1. **Ajuste da Dockerfile:**
   * Utilizar uma imagem base leve do Python (ex: `python:3.11-slim`).
   * Instalar o `ffmpeg` e dependências do sistema operacional necessárias para decodificação.
   * Copiar os arquivos da pasta `src/` e instalar os pacotes do `requirements.txt`.
2. **Parametrização por Variáveis de Ambiente (`.env`):**
   * Configurar a aplicação Python para ler dados como porta do painel web, porta do Icecast, credenciais de transmissão e caminhos de mídias dinamicamente das variáveis de ambiente.

---

### Fase 2: Configuração da Estrutura na VPS
Preparar o disco do servidor para hospedar os arquivos de música e configurações de cada rádio.

1. **Criação das pastas de dados:**
   * Criar um diretório base sob `/var/mediaplayout/` para centralizar as instâncias.
   ```bash
   mkdir -p /var/mediaplayout/radio_01/database
   mkdir -p /var/mediaplayout/radio_01/media
   mkdir -p /var/mediaplayout/radio_02/database
   mkdir -p /var/mediaplayout/radio_02/media
   ```
2. **Transferência de Mídia:**
   * Fazer o upload das músicas, vinhetas e carimbos para as respectivas pastas de `media` de cada instância (usando SFTP ou ferramentas de sincronização como `rsync`).

---

### Fase 3: Deploy com Docker Compose
Gerenciar a inicialização dos contêineres de forma simples e unificada.

Abaixo está um exemplo prático de arquivo `docker-compose.yml` para rodar duas rádios independentes e o servidor Icecast na mesma VPS:

```yaml
version: '3.8'

services:
  # Servidor de Streaming de Áudio
  icecast:
    image: moulick/icecast
    ports:
      - "8000:8000"
    environment:
      - ICECAST_SOURCE_PASSWORD=senha_fonte_secreta
      - ICECAST_ADMIN_PASSWORD=senha_admin_secreta
    restart: always

  # Instância da Rádio 01
  radio_1:
    build: .
    command: python main_headless.py --port 5000
    environment:
      - STREAMING_HOST=icecast
      - STREAMING_PORT=8000
      - STREAMING_PASSWORD=senha_fonte_secreta
      - STREAMING_MOUNT=/radio1.mp3
    volumes:
      - /var/mediaplayout/radio_01/database:/app/data
      - /var/mediaplayout/radio_01/media:/app/media
    ports:
      - "5000:5000"
    depends_on:
      - icecast
    restart: always

  # Instância da Rádio 02
  radio_2:
    build: .
    command: python main_headless.py --port 5001
    environment:
      - STREAMING_HOST=icecast
      - STREAMING_PORT=8000
      - STREAMING_PASSWORD=senha_fonte_secreta
      - STREAMING_MOUNT=/radio2.mp3
    volumes:
      - /var/mediaplayout/radio_02/database:/app/data
      - /var/mediaplayout/radio_02/media:/app/media
    ports:
      - "5001:5001"
    depends_on:
      - icecast
    restart: always
```

---

### Fase 4: Proxy Reverso e Segurança (SSL / HTTPS)
Configurar subdomínios para acessar cada rádio com criptografia SSL automática utilizando o **Caddy** (alternativa muito mais simples que o Nginx).

1. Criar um arquivo `Caddyfile` na VPS:
   ```caddy
   radio1.seudominio.com {
       reverse_proxy localhost:5000
   }

   radio2.seudominio.com {
       reverse_proxy localhost:5001
   }

   ouvinte.seudominio.com {
       reverse_proxy localhost:8000
   }
   ```
2. O Caddy gerará e renovará os certificados SSL da Let's Encrypt de forma automática para todos os endereços.

---

### Fase 5: Monitoramento e Gerenciamento Facilitado
Para não depender apenas de comandos de terminal, instale o **Portainer** no servidor. Ele oferece um painel web no qual você pode:
* Ver o consumo de RAM e CPU de cada rádio.
* Acessar o console (terminal) de cada rádio em um clique.
* Visualizar logs de erros e atividades.
* Pausar, iniciar ou atualizar instâncias visualmente.

---

## 📊 Capacidade Recomendada de VPS (Hostinger KVM)

Abaixo está um guia para ajudar a escolher o plano ideal com base na quantidade de rádios que você pretende rodar:

| Plano VPS | Recursos (vCPU / RAM) | Capacidade Recomendada | Uso Indicado |
| :--- | :--- | :--- | :--- |
| **KVM 1** | 1 vCPU / 4 GB RAM | 1 a 2 Rádios | Testes, desenvolvimento ou rádio única de baixo fluxo. |
| **KVM 2** (Recomendado) | 2 vCPU / 8 GB RAM | 3 a 5 Rádios simultâneas | Rádios de produção com uso moderado de locuções de IA e vinhetas. |
| **KVM 4** | 4 vCPU / 16 GB RAM | 8 a 12 Rádios simultâneas | Operação profissional comercial multirrádio em larga escala. |

> [!TIP]
> **Por que o consumo é baixo?** 
> Cada contêiner de rádio headless consome apenas cerca de 60 MB a 120 MB de memória RAM. O uso de CPU cresce momentaneamente apenas durante a codificação e processamento de áudio via FFmpeg, permitindo alta densidade de instâncias no mesmo servidor.
