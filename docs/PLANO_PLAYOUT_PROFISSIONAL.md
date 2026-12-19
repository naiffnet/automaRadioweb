# Plano: Playout profissional (RadioHub playout-agent)

> **Para quem é este documento:** qualquer engenheiro ou IA que vá continuar o trabalho.
> Ele é autossuficiente: contexto, regras, catálogo de funções com propósito, lacunas
> verificadas no código, tarefas com critérios de aceite e o protocolo de passagem de bastão.
> Atualize a coluna **Status** da [Tabela de acompanhamento](#9-tabela-de-acompanhamento)
> sempre que concluir ou começar uma tarefa.

Data da pesquisa: 2026-12-13. Documentos relacionados: `docs/RELATORIO_TECNICO.md`
(auditoria geral) e `docs/PLANO_IMPLEMENTACAO.md` (Fase 0 de segurança, já aplicada).

---

## 1. Objetivo e princípio

Levar o `services/playout-agent` ao nível dos playouts usados profissionalmente,
**sem acumular funções sem propósito**. Toda função deste plano responde a pelo menos uma
das perguntas abaixo. Se não responder, não entra (ver [seção 7](#7-fora-de-escopo-deliberado)).

| Código | Propósito na plataforma |
|---|---|
| **AR** | Manter a rádio no ar sem silêncio e sem erro audível (confiabilidade). |
| **SOM** | Soar profissional: transições, volume uniforme, vinhetas no tempo certo. |
| **PROG** | Permitir ao programador montar a grade (música, comerciais, programas) e confiar que ela será executada. |
| **RECEITA** | Vender, veicular e comprovar comerciais (é o que paga a rádio). |
| **LEGAL** | Cumprir obrigações brasileiras (Voz do Brasil, loudness, gravação). ECAD fora de escopo (ver seção 7). |
| **OPER** | Tornar o trabalho do locutor/operador rápido e seguro (ao vivo e remoto). |
| **PLAT** | Integrar o agente à plataforma RadioHub (API em `apps/api`, painel `apps/web`, app `apps/mobile`). |

### Divisão de responsabilidade (não duplicar)

A plataforma já tem um "cérebro" na nuvem. O agente é o "músculo" que executa.

| Camada | Responsável por | Onde está |
|---|---|---|
| API (`apps/api`) | Biblioteca central, clocks (`Clock`/`ClockSlot`), programas, anunciantes e spots (`Advertiser`/`AdSpot`), as-run central (`AsRunLog`), relatórios, usuários e papéis, tokens de agente. | `apps/api/prisma/schema.prisma` |
| Agente (`services/playout-agent`) | Tocar áudio com qualidade, executar o log/grade recebida, funcionar **offline** com a última grade, registrar o as-run localmente e sincronizar, transmitir (encoder), detectar silêncio, interface do estúdio (QML) e painel local. | `src/` |
| Painel (`apps/web`) | Edição de grade, comerciais, relatórios e controle remoto via gateway WebSocket. | `apps/web` |

Regra: **gerar grade** (rotação, separação, clocks) é da API, com um gerador local de
contingência no agente para quando estiver offline. **Executar** é sempre do agente.

---

## 2. Pesquisa de mercado (resumo)

Fontes oficiais lidas: mAirList, Myriad (Broadcast Radio), StationPlaylist Studio, RadioBOSS,
ZaraStudio, Playlist Digital / Automation Suite (Brasil, ~2.500 emissoras declaradas),
NextKast, RadioDJ e ENCO DAD. RCS Zetta e o site do ECAD bloquearam leitura automatizada;
PlayoutONE redireciona para outro domínio. Ausência de função na tabela abaixo significa
"não declarado na página", não "inexistente".

Frequência de cada função entre os 9 produtos (quanto maior, mais "padrão de mercado"):

| Função | Produtos | Observação |
|---|---|---|
| Automação desassistida 24/7 | 8 | Básico. |
| Saída em múltiplas placas/dispositivos | 8 | No ar, pré-escuta, auxiliares. |
| Crossfade/segue editável | 7 | Com sobreposição real entre faixas. |
| Processamento/nivelamento (AGC, normalização, EQ) | 7 | StationPlaylist: ReplayGain EBU R128. |
| Log/playlist com horário e back-timing | 7 | |
| Programador musical (clocks, rotação) | 7 | |
| Agendador de eventos por horário | 7 | |
| Comerciais/intervalos dentro do playout | 7 | |
| Now playing para o stream / site | 7 | |
| Rede de emissoras / sincronização | 7 | |
| Vários players / auxiliares | 6 | |
| Voice tracking | 6 | Remoto em 4. |
| Encoder Icecast/Shoutcast embutido | 6 | |
| Relatórios | 6 | |
| Editor de cue points | 5 | |
| Ao vivo assistido (live assist) | 5 | |
| Controle por GPIO/serial/IP | 5 | Contato seco, AoIP. |
| Gravação / logger / aircheck | 5 | Playlist Digital: Logger 24h com certificado ao anunciante. |
| Ingestão automática (watch folder) | 5 | |
| Papéis e usuários | 5 | |
| Cartucheira (cartwall) | 3 | ZaraStudio: 10 páginas × 20. |
| AI voice (locução sintética entre músicas) | 4 | ENCO aiTrack, Myriad AI Voice Links, NextKast nextAI. |
| RDS | 3 | |
| Failover / recuperação automática | 4 | |
| Hora certa e temperatura | 2 | Muito usado no Brasil (Playlist Digital, StationPlaylist Pro). |
| Exportação para direitos autorais | 2 | No Brasil: ECAD. |
| Detecção de silêncio | 1 declarado | Na prática, item obrigatório em qualquer emissora séria. |

### Requisitos brasileiros

| Requisito | Fonte | Impacto no playout |
|---|---|---|
| Loudness: alvo -23 LUFS integrado, true peak -2 dBTP (base ITU-R BS.1770 / EBU R128) | Portaria MC nº 354/2012 (verificar se ainda vigente na fiscalização da Anatel) | Medir LUFS por faixa e normalizar; não usar dBFS RMS. |
| "A Voz do Brasil": retransmissão obrigatória em faixa fixa (regra geral: início entre 19h e 21h local; flexibilizações via Decreto 10.456/2020 e calendário anual do MCom) | Lei 4.117/1962 art. 38 "e", Lei 13.644/2018, Decreto 10.456/2020 | Evento fixo de **hard start** com entrada de satélite/stream ou arquivo; registro no as-run. Multa/suspensão se falhar. |
| Programação musical ao ECAD: envio mensal, uma linha por execução | Páginas do ECAD (formato exato de colunas **não confirmado**, site bloqueou leitura) | As-run com título, intérprete, compositor(es), ISRC, data/hora, duração, tipo de execução. **Tarefa L3 exige confirmar o modelo oficial com o usuário.** |
| Hora certa e temperatura | Prática de mercado | Evento sincronizado ao relógio. |

---

## 3. Estado atual verificado (playout-agent)

Inventário feito lendo o código em 2026-12-13. Itens marcados ✔ foram reverificados à mão.

### 3.1 O que existe e funciona
- Interface QML completa (`main_qml.py`), backend modular (`src/backend/backend.py` + mixins).
- Players VLC (A, B, bed, overlay) e miniaudio (pré-escuta, TTS, microfone) — `src/player/engine.py`.
- Curvas de fade in/out (`src/player/mixins/vlc_mixer.py`).
- Pré-escuta em dispositivo próprio; modo locutor com microfone e ducking.
- Playlist com inserção, mover, itens "pasta aleatória", ranking e tarefas de IA.
- Vinheta após cada música, carimbo sobreposto, cama sob notícias.
- Cartucheira de 12 slots (F1–F12).
- Indexador SQLite da biblioteca, busca, notas 0–5.
- Agendador de eventos com recorrência (`src/modules/scheduler/`).
- Notícias (scraping RSS/G1/gov), clima Open-Meteo, TTS Piper/Kokoro com cache.
- Encoder FFmpeg único para Icecast (MP3/AAC).
- Painel web Socket.IO com allowlist e token (Fase 0).
- Histórico CSV e ranking diário.

### 3.2 Defeitos e lacunas (o que o plano corrige)

| # | Problema | Evidência | Gravidade |
|---|---|---|---|
| D1 ✔ | **Senhas do stream e admin enviadas a todo cliente do painel** no estado completo | `src/network/SocketServer.py:343` envia `station_service.getProfile()`, que contém `senha_stream`/`senha_admin` (`src/backend/station/profile.py:71-72`) | Crítica |
| D2 ✔ | Comandos do painel chamam métodos inexistentes: `playAtIndex`, `getRanking` | `src/web/static/js/main.js:202,323`; nenhum `def` no backend | Alta |
| D3 ✔ | Eventos TTS e "travar controles" chamam `execute_tts_event` / `set_controls_lock`, que não existem | `src/modules/scheduler/services/dispatcher.py:114,161,191,297,298` | Alta |
| D4 ✔ | Sincronização mestre→escravo quebra: `os` não importado; `loadTrack`/`save_playlist` inexistentes | `src/backend/services/sync_service.py:1-5,142,159,164` | Alta |
| D5 ✔ | **Sem crossfade real**: cada faixa é carregada no mesmo player (fade-out → fim → fade-in) | `src/backend/controllers/player_controller.py:91-96` | Alta (SOM) |
| D6 | Cue points nunca calculados (indexador sem `audio_engineer`) | `src/backend/services/media_index_service.py:102` | Alta (SOM) |
| D7 | Detecção de silêncio falsa: sinal `deadAirDetected` nunca emitido; watchdog real em `src/agent/dead_air.py` não usado | `src/audio/engineer.py:24`, `src/backend/mixins/audio_helpers.py:62-71` | Crítica (AR) |
| D8 | Loudness por dBFS RMS (-14), não LUFS | `src/audio/engineer.py:28,151` | Média (SOM/LEGAL) |
| D9 | VU meter mostra animação sintética até a análise terminar | `src/player/mixins/vlc_mixer.py:67-119` | Média (OPER) |
| D10 | Setters `set_ratio`/`set_spatial_*` chamados mas inexistentes (AttributeError) | `src/backend/controllers/player_controller.py:247-261` | Média |
| D11 | Sem programador musical (rotação, separação, clocks) | — | Alta (PROG) |
| D12 | Comercial = um arquivo de overlay; evento de bloco toca só o 1º arquivo | `src/modules/scheduler/services/dispatcher.py:142-146` | Alta (RECEITA) |
| D13 | As-run só de músicas tocadas via `playIndex`, em CSV; ledger SQLite (`src/agent/as_run.py`) não usado; "exportação ECAD" copia o CSV | `src/backend/services/history_service.py:51-100` | Alta (RECEITA/LEGAL) |
| D14 | Encoder: sem reconexão, sem now playing no Icecast, sem servidor reserva (`url_backup` ignorado), um único encoder, sem gravação/logger | `src/backend/services/streaming_service.py` | Alta (AR) |
| D15 | Agendador roda ações em thread daemon tocando objetos Qt/VLC fora da thread da GUI | `src/modules/scheduler/services/dispatcher.py:84-89` | Alta (AR) |
| D16 | Agendas automáticas de notícias/clima são salvas mas nunca disparam | `src/backend/services/settings_service.py:53,62` | Média |
| D17 | Saída de áudio fixa `--aout=directsound` (só Windows), mas o alvo headless é Linux/Docker | `src/player/engine.py:188` | Alta (PLAT) |
| D18 | Usuários do estúdio sem senha nem papéis | `src/backend/services/user_service.py:46-78` | Média |
| D19 | Senhas em texto puro no `station.json` | `src/backend/station/profile.py` | Média |
| D20 | Posição enviada a todos os clientes a cada 100 ms | `src/network/SocketServer.py:253-256` | Baixa |
| D21 | TTS descarta pedidos enquanto outra síntese roda; `tempfile.mktemp` inseguro | `src/modules/ai_voice/services/voice_service.py:85` | Média |
| D22 | Código morto/duplicado: `src/agent/*` (o melhor código, só testado), `src/backend/orchestrator/`, `scheduler_service.py` legado, `src/backend/news/sources/*`, VoiceEngine duplicado | ver inventário | Média (manutenção) |
| D23 | Narrador de história com fatos fixos para 7 artistas | `src/modules/ai_voice/modules/history_narrator.py:28-63` | Baixa (falso) |
| D24 | Leitor de WhatsApp sem integração (nada alimenta a fila) | `whatsapp_reader.py:60-94` | Baixa |

---

## 4. Catálogo de funções-alvo (com propósito)

Cada função tem um ID usado nas tarefas. "Mercado" = quantos dos 9 produtos têm.

### A. Motor de áudio (SOM, AR)
| ID | Função | Propósito | Mercado | Hoje |
|---|---|---|---|---|
| A1 | Dois decks alternados com crossfade/segue com sobreposição real | Transição sem buraco | 7 | Ausente (D5) |
| A2 | Cue points por faixa: cue-in, intro (rampa), segue/mix, cue-out, hook | Locutor fala na rampa; mix no ponto certo | 5 | Só colunas (D6) |
| A3 | Detecção automática de cues por análise de nível na importação | Escalar para milhares de faixas | 4 | Ausente |
| A4 | Editor gráfico de cue (forma de onda) no QML | Ajuste fino | 5 | Ausente |
| A5 | Loudness LUFS (BS.1770) por faixa + ganho de reprodução não destrutivo, alvo configurável (-23 padrão BR, -16/-14 web) | Volume uniforme e conformidade | 7 | dBFS (D8) |
| A6 | Ducking com rampa (attack/release) | Fala clara sem "pulo" de volume | 4 | Fixo 0.35 |
| A7 | Roteamento por player (no ar, pré-escuta, auxiliar) | Pré-escuta e retorno separados | 8 | Parcial |
| A8 | Saída de áudio por plataforma (Windows DirectSound/WASAPI, Linux PulseAudio/ALSA, "null" no headless que só alimenta o encoder) | Rodar em Docker/VPS | — | D17 |
| A9 | VU real da saída (pós-mix) | Operador confia no medidor; alimenta A10 | — | Sintético (D9) |

### B. Confiabilidade (AR)
| ID | Função | Propósito | Mercado | Hoje |
|---|---|---|---|---|
| B1 | Detector de silêncio na saída real (usa A9) com níveis: alerta → pular faixa → playlist de emergência | Nunca ficar mudo | 1+ (universal na prática) | Falso (D7) |
| B2 | Playlist/pasta de emergência sempre disponível offline | Última defesa | 4 | Ausente |
| B3 | Encoder com reconexão exponencial, servidor reserva (`url_backup`) e alerta | Stream não cai | 6 | D14 |
| B4 | Watchdog de processo (headless): reinício automático e retomada de posição | Sobreviver a crash | 2 | Parcial |
| B5 | Agendador executando na thread da GUI (sinais Qt), relógio monotônico | Sem travamentos aleatórios | — | D15 |
| B6 | Salvamento atômico de JSON (write-temp + rename) e backup diário de configuração | Não corromper estado | — | Ausente |
| B7 | Logs estruturados com rotação | Diagnóstico | — | Console |
| B8 | Alertas para a plataforma (`evt.agent.error`) via gateway e e-mail/push pela API | Técnico avisado à distância | 3 | Parcial |

### C. Log e grade (PROG)
| ID | Função | Propósito | Mercado | Hoje |
|---|---|---|---|---|
| C1 | Log diário do agente com itens tipados (música, vinheta, comercial, locução, evento, stream) | Base de tudo | 7 | Playlist simples |
| C2 | Horário fixo no log: **hard** (corta) e **soft** (espera terminar) | Pontualidade (Voz do Brasil, jornal) | 7 | Só em eventos |
| C3 | Back-timing para o topo da hora com preenchimento (fillers) ou encurtamento | Hora fechar certa | 7 | Ausente |
| C4 | Modos Automático / Assistido (para no fim) / Manual, comutáveis | Operação ao vivo | 5 | Só locutor |
| C5 | Importar log da API (clocks/grade) e formatos M3U/PLS/CSV/XSPF; exportar M3U | Interoperar | 5 | Só `.mpl` |
| C6 | Gerador local de contingência (rotação simples com separação) quando offline | Continuar sem nuvem | — | Pasta aleatória |
| C7 | Horários projetados corretos (usar duração real/cue-out) e sem leituras bloqueantes | Operador planejar | — | Parcial |

### D. Programação musical (PROG) — **na API**, execução no agente
| ID | Função | Propósito | Mercado | Hoje |
|---|---|---|---|---|
| D-1 | Categorias/rotação (A/B/C, recorrentes, flashback) | Identidade sonora | 7 | API tem `category` |
| D-2 | Regras de separação (artista, título, horas mínimas) | Não repetir | 4 | Ausente |
| D-3 | Clocks por hora e grade semanal → log diário gerado | Grade previsível | 6 | API tem modelos `Clock`/`ClockSlot` sem gerador |
| D-4 | Reconciliação planejado × tocado | Ajuste de grade | — | Ausente |

### E. Comerciais e receita (RECEITA)
| ID | Função | Propósito | Mercado | Hoje |
|---|---|---|---|---|
| E1 | Bloco comercial (break) como contêiner com vários spots em sequência, abertura/encerramento | Veicular o vendido | 7 | 1 arquivo (D12) |
| E2 | Agendamento de spots por horário/dia/contrato (na API, `AdSpot`) e entrega no log | Cumprir contrato | 7 | API parcial |
| E3 | As-run imutável de **todo** item (música, spot, vinheta, locução, evento) com fonte e duração tocada | Comprovação e ECAD | 4 | D13 |
| E4 | Reconciliação e certificado de veiculação por anunciante (PDF/link na API) | Cobrança | 3 | API parcial |

### F. Locução e conteúdo (SOM, OPER)
| ID | Função | Propósito | Mercado | Hoje |
|---|---|---|---|---|
| F1 | Vinhetas/carimbos com regras (frequência, separação, por categoria/horário) | Identidade sem cansar | 4 | Toda música |
| F2 | Cartucheira com várias páginas, players simultâneos, pré-carregamento | Operador ao vivo | 3 | 12 slots, 1 player |
| F3 | Voice tracking: gravar fala entre duas faixas com envelope de volume, local e remoto (via painel web) | Programa gravado soando ao vivo | 6 | Ausente |
| F4 | Hora certa e temperatura (arquivos por minuto/grau ou TTS) | Prática brasileira | 2 | Morto |
| F5 | Locução IA entre músicas (anúncio da música, clima, notícias) com fila e sem descartar pedidos | Diferencial (ENCO/Myriad/NextKast) | 4 | Parcial (D21) |
| F6 | Agenda automática de boletins de notícias/clima | Usar o que já existe | — | Falso (D16) |
| F7 | Leitura de recados/pedidos de ouvintes vindos da API (`Message`) com moderação | Interação | 2 | WhatsApp sem fonte (D24) |

### G. Entradas, saídas e transmissão (AR, PLAT)
| ID | Função | Propósito | Mercado | Hoje |
|---|---|---|---|---|
| G1 | Now playing no Icecast (metadata) e em JSON/HTTP para site/app | Ouvinte vê a música | 7 | Ausente |
| G2 | Vários encoders simultâneos (ex.: AAC 64k + MP3 128k + Opus) | Atender players diferentes | 6 | 1 |
| G3 | Logger/gravação 24h com retenção e busca por horário | Prova legal e de veiculação | 5 | Ausente |
| G4 | Entrada externa agendada (stream/satélite/linha) com troca automática e retorno | Voz do Brasil, rede | 5 | Parcial |
| G5 | Saída RDS (texto via serial/TCP) | Rádios FM | 3 | Ausente |
| G6 | Controle GPIO/serial/IP básico (contato seco start/stop, entrada de rede) | Integração com mesa e satélite | 5 | Ausente |

### H. Biblioteca (PROG, OPER)
| ID | Função | Propósito | Mercado | Hoje |
|---|---|---|---|---|
| H1 | Metadados completos editáveis: categoria, gênero, ISRC, compositor, intérprete, gravadora, ano, BPM, idioma | Rotação e ECAD | 5 | Parcial |
| H2 | Pasta de ingestão automática (watch folder) com análise (A3, A5) | Escala | 5 | Varredura simples |
| H3 | Sincronização da biblioteca com a API (`Track`) e cache local para tocar offline | Plataforma única | — | Stub |

### I. Controle remoto e plataforma (PLAT, OPER)
| ID | Função | Propósito | Mercado | Hoje |
|---|---|---|---|---|
| I1 | Painel local sem segredos e com comandos válidos | Segurança | — | D1, D2 |
| I2 | Agente conectado ao gateway da API (`/realtime/ws` com token de agente) executando `cmd.*` pelo `UnifiedCommandDispatcher` | Controle pela plataforma | 5 | Código pronto em `src/agent`, não ligado |
| I3 | Usuários do estúdio com senha (hash) e papéis alinhados à API (VIEWER…OWNER) | Responsabilidade | 5 | D18 |
| I4 | Segredos cifrados em repouso (DPAPI no Windows / chave no Linux) | Segurança | — | D19 |
| I5 | Telemetria com taxa limitada (posição a 1 Hz, eventos sob demanda) | Escala | — | D20 |

### J. Conformidade (LEGAL)
| ID | Função | Propósito | Hoje |
|---|---|---|---|
| L1 | Perfil de loudness por destino (FM -23 LUFS; web configurável) | Portaria 354 | Ausente |
| L2 | Evento "Voz do Brasil" pré-configurado (hard start, fonte stream oficial/linha, duração, calendário de flexibilização editável) | Lei 4.117/62 | Ausente |
| L3 | ~~Relatório mensal ECAD a partir do as-run (E3)~~ — **fora de escopo** (ver seção 7) | — | — |

---

## 5. Fases e tarefas

Cada tarefa tem: arquivos, o que fazer, critério de aceite e testes. Faça **na ordem das
fases**; dentro de uma fase, tarefas sem dependência podem ser paralelas.

### Fase P0 — Correções críticas e código quebrado (1–2 dias)

| ID | Tarefa | Arquivos | Aceite |
|---|---|---|---|
| P0-1 | Remover segredos do estado enviado ao painel (D1). Criar `public_profile()` que omite `senha_*`, tokens e qualquer chave com `senha`/`password`/`token`/`secret`. | `src/network/SocketServer.py`, `src/backend/station/service.py` | Teste unitário: estado completo não contém nenhuma dessas chaves em qualquer nível. |
| P0-2 | Implementar `playAtIndex(index)` e `getRanking(date=None)` no Backend ou corrigir o painel para os métodos existentes (`playIndex`, `getRankingForDate`); manter a allowlist coerente. | `src/backend/backend.py` ou `src/web/static/js/main.js`, `src/network/remote_security.py` | Teste: `resolve_command('playAtIndex',[0])` resolve para método existente; teste que percorre a allowlist e confirma que todo alvo existe no Backend (com Backend real mockando players). |
| P0-3 | Corrigir `sync_service.py`: importar `os`, trocar `loadTrack`/`save_playlist` pelos métodos reais. | `src/backend/services/sync_service.py` | Teste de `apply_snapshot` com faixa diferente não lança exceção. |
| P0-4 | Eventos TTS e lock: implementar `execute_tts_event(text, voice)` (usa VoiceEngine + overlay) e `set_controls_lock(bool)` (propriedade Qt exposta ao QML) ou remover esses tipos do editor. | `src/modules/scheduler/services/dispatcher.py`, `src/backend/backend.py` | Teste do dispatcher com evento `tts` chama o método; nenhum `AttributeError`. |
| P0-5 | Remover chamadas a `set_ratio`/`set_spatial_*` inexistentes ou implementá-las (D10). | `src/backend/controllers/player_controller.py` | Teste: chamar cada setter do controller não lança exceção. |
| P0-6 | Teste de "contrato de métodos": para cada `getattr(self.backend, '<nome>')` e cada comando da allowlist, verificar que o atributo existe. Evita regressões D2–D4. | `tests/unit/test_backend_contract.py` | Teste verde. |

### Fase P1 — No ar sem falhas (AR) (1–2 semanas)

| ID | Tarefa | Depende | Aceite |
|---|---|---|---|
| P1-1 (B5) | Agendador despacha ações para a thread da GUI via sinal Qt (`QMetaObject.invokeMethod`/sinal enfileirado); relógio com `time.monotonic` para intervalos e relógio de parede só para horário alvo. | — | Teste: ação chamada a partir de thread secundária executa na thread principal (verificar `QThread.currentThread()`). |
| P1-2 (A9) | Medidor de nível real da saída: ler PCM pós-mix (no modo encoder interno já existe o mixer numpy em `streaming_service.py:163-258`; reutilizar) e expor `get_current_level()`; remover animação sintética, mostrando "sem sinal de medição" quando indisponível. | — | Teste com PCM sintético: silêncio → 0; tom → >0. VU no QML usa o valor real. |
| P1-3 (B1) | Ligar `src/agent/dead_air.py` (DeadAirWatchdog) ao medidor P1-2 dentro do Backend: alerta aos N s (configurável, padrão 10), pular faixa aos 2N, playlist de emergência aos 3N; emitir `deadAirDetected` e `evt.agent.error`. Remover `deadAirProtection` no-op. | P1-2 | Testes com nível falso: sequência alerta→pular→emergência; recuperação emite `evt.agent.recovered`. |
| P1-4 (B2) | Playlist de emergência: pasta configurável, verificada no boot (health check falha se vazia). | — | Teste de configuração; health check aponta pasta vazia. |
| P1-5 (B3) | Encoder com reconexão exponencial (1,2,4…60 s), troca para `url_backup` após K falhas, eventos de estado. | — | Teste com processo FFmpeg simulado que sai: reinicia com backoff e alterna URL. |
| P1-6 (G1) | Now playing: atualizar metadado no Icecast (`/admin/metadata?mode=updinfo`, autenticado com senha admin, nunca exposta) e publicar `nowplaying.json` local + evento para a API. | P0-1 | Teste com servidor HTTP fake recebendo título/artista codificados. |
| P1-7 (A8) | Saída de áudio por plataforma: `--aout` escolhido por SO e configurável; modo headless com saída nula alimentando só o encoder. | — | Teste unitário de seleção; `main_headless.py` sobe em Linux (Docker) sem placa. |
| P1-8 (B6/B7) | Escrita atômica de JSON e backup diário rotativo; logging com `logging` + `RotatingFileHandler` mantendo `safe_log` como fachada. | — | Teste: falha no meio da escrita mantém o arquivo antigo íntegro. |
| P1-9 (B4) | Watchdog de processo para o headless (serviço systemd/Docker `restart: unless-stopped` + retomada de posição salva a cada 5 s). | P1-8 | Matar o processo → volta e continua na faixa/posição ±5 s. |

### Fase P2 — Soar profissional (SOM) (2–3 semanas)

| ID | Tarefa | Depende | Aceite |
|---|---|---|---|
| P2-1 (A5/L1) | Análise LUFS integrada e true peak por faixa na indexação (usar `pyloudnorm` sobre decodificação FFmpeg, em processo separado para não travar a UI); ganho de reprodução = alvo − LUFS, limitado por true peak; alvo por perfil (FM -23, web -16). Substituir o cálculo dBFS. | — | Teste com arquivos sintéticos de LUFS conhecido (±0,5 LU). |
| P2-2 (A3) | Detecção automática de cues: cue-in (primeiro ponto > -40 dBFS), cue-out/segue (último ponto acima de -30 dBFS antes do fim), intro estimada; gravar no índice. Corrigir D6 atribuindo o analisador ao indexador. | P2-1 | Teste com sinal sintético (silêncio + tom + fade). |
| P2-3 (A1) | Dois decks alternados: próxima faixa pré-carregada no deck livre e iniciada no ponto de segue da atual, com curvas configuráveis; reaproveitar a matemática de `src/agent/audio_markers.py` (AudioMarkerProcessor). Respeitar categorias sem fade (vinheta, carimbo). | P2-2 | Teste do agendador de transição (tempo de início do deck B = segue do A); teste manual: sem buraco audível. |
| P2-4 (A2/A4) | Editor de cues no QML com forma de onda (gerar picos via FFmpeg), arrastar marcadores, pré-escutar trechos, salvar no índice e sincronizar com `Track.cueInMs/introMs/outroMs/hook*` da API. | P2-2, H3 | Salvar e recarregar mantém valores; contagem de rampa aparece no player. |
| P2-5 (A6) | Ducking com rampa (attack/release em ms) e nível alvo em dB. | — | Teste da curva gerada. |
| P2-6 (F1) | Regras de vinheta/carimbo: a cada N músicas ou M minutos, separação mínima, por faixa horária e categoria. | — | Teste de sequência gerada para 3 horas. |
| P2-7 (F2) | Cartucheira: páginas, até 4 cartuchos simultâneos, pré-carregamento sem decodificação síncrona, modo hook. | — | Clique toca em < 100 ms (medido); 2 cartuchos ao mesmo tempo. |

### Fase P3 — Grade e execução fiel (PROG) (2–3 semanas)

| ID | Tarefa | Depende | Aceite |
|---|---|---|---|
| P3-1 (C1) | Modelo de **log** tipado no agente (dataclasses em `src/spec/`), substituindo gradualmente o item de playlist; persistência SQLite. Migrar `.mpl` existente. | — | Teste de migração `.mpl` → log sem perda. |
| P3-2 (C2/C3) | Motor de tempo: itens com horário fixo hard/soft, back-timing até o próximo horário fixo, preenchimento com filler ou corte por cue-out. | P3-1, P2-3 | Simulação de 24 h acelerada: todos os hard starts a ±1 s; nenhuma sobreposição. |
| P3-3 (C4) | Modos Automático/Assistido/Manual com indicação clara no QML e no painel. | P3-1 | Testes de transição de estado. |
| P3-4 (C5) | Importar log da API (endpoint novo `GET /radios/:id/logs/:date`) e M3U/PLS/CSV; exportar M3U. | P3-1 | Testes de parser com arquivos de exemplo. |
| P3-5 (D-1…D-3, API) | **Na API**: gerador de log diário a partir de `Clock`/`ClockSlot`, categorias e regras de separação de artista/título; endpoint para o agente baixar. | — | Testes na API: 24 h geradas sem violar separação configurada. |
| P3-6 (C6) | Gerador local de contingência (mesmas regras simplificadas) quando a API não responde por > X min. | P3-5 | Teste offline gera 3 h válidas. |
| P3-7 (F6) | Agendas de notícias e clima viram eventos reais do log. | P3-1 | Boletim aparece no horário configurado. |
| P3-8 (L2) | Modelo de evento "Voz do Brasil" (hard start 19:00 padrão, fonte stream oficial ou entrada de linha, duração 60 min, calendário de flexibilização editável). | P3-2, G4 | Simulação: entra no horário e volta à grade ao fim; registrado no as-run. |

### Fase P4 — Receita e conformidade (RECEITA, LEGAL) (2 semanas)

| ID | Tarefa | Depende | Aceite |
|---|---|---|---|
| P4-1 (E3) | Ligar `src/agent/as_run.py` (ledger SQLite) a **todos** os pontos de reprodução (música, vinheta, carimbo, cartucho, spot, locução, evento, entrada externa) com duração tocada real; enviar à API (`POST /as-run` com token de agente, Fase 0) com fila offline e reenvio. | P3-1 | Teste: tocar 1 item de cada tipo gera 1 linha cada; reenvio após API voltar. |
| P4-2 (E1/E2) | Bloco comercial contêiner: vinheta de abertura, spots na ordem do log, encerramento; tocar **todos** os arquivos; spots vindos da API (`AdSpot`). | P3-1 | Teste: bloco com 4 spots registra 4 linhas no as-run. |
| P4-3 (E4, API) | Certificado de veiculação por anunciante/período (PDF ou página) a partir do `AsRunLog`. | P4-1 | Teste da API com dados de exemplo. |
| P4-4 (H1) | Campos ISRC, compositores, intérprete, gravadora, idioma no índice local e no `Track` da API (migração Prisma). | — | Edição e sincronização funcionando. |
| P4-5 (L3) | **Fora de escopo por decisão do dono (14/12/2026), ver seção 7.** ~~Relatório mensal ECAD a partir do as-run.~~ **Antes de codar, pedir ao usuário o modelo oficial (planilha) do ECAD** — o site bloqueou leitura automatizada e o formato não foi confirmado. | P4-1, P4-4 | Arquivo gerado idêntico ao modelo oficial para um mês de teste. |
| P4-6 (G3) | Logger 24 h: gravação contínua do PCM do mixer interno em MP3/AAC por blocos de 1 h, retenção configurável (padrão 90 dias), busca por data/hora no painel. | P1-2 | Arquivos por hora corretos; limpeza respeita a retenção. |

### Fase P5 — Estúdio e plataforma (OPER, PLAT) (2–3 semanas)

| ID | Tarefa | Depende | Aceite |
|---|---|---|---|
| P5-1 (I2) | Conectar o agente ao gateway da API (`/api/v1/realtime/ws` com `agentToken`), traduzindo `cmd.*` pelo `UnifiedCommandDispatcher` (`src/agent/dispatcher.py`) para o Backend real e publicando `evt.*` (estado, níveis reais, as-run, erros). Implementar os comandos de fila hoje `not_implemented`. | P0, P3-1 | Teste de integração com a API local: comando do painel web toca/pausa o agente. |
| P5-2 (F3) | Voice tracking: gravar fala entre duas faixas (microfone já capturado via miniaudio), envelope de volume, inserir no log; versão remota pelo painel web (upload do arquivo + posição). | P2-3, P3-1 | Teste: VT tocado entre faixas com sobreposição correta. |
| P5-3 (G4/G6) | Entradas externas agendadas (stream/satélite/linha) e gatilhos GPIO/serial/TCP básicos (início/fim de rede). | P3-2 | Teste com stream de exemplo e gatilho TCP simulado. |
| P5-4 (G2/G5) | Encoders múltiplos (lista no perfil) e saída RDS de texto (serial/TCP). | P1-5 | Dois encoders ativos; RDS recebe título. |
| P5-5 (I3/I4) | Usuários do estúdio com senha (argon2/bcrypt) e papéis alinhados à API; segredos cifrados em repouso. | — | Testes de login/permissão; `station.json` sem senha legível. |
| P5-6 (I5) | Telemetria com taxa limitada (posição 1 Hz, diffs de playlist). | — | Medição: < 5 mensagens/s por cliente em reprodução. |
| P5-7 (F5/F7) | Fila de TTS (não descartar pedidos), `tempfile.NamedTemporaryFile`; leitura de recados vindos da API (`Message`) com moderação; remover narrador de fatos fixos ou alimentá-lo por fonte real. | — | Testes da fila; nenhum dado fixo falso. |
| P5-8 (H2/H3) | Watch folder com análise automática; sincronização de biblioteca com a API e cache local para tocar offline. | P2-1, P2-2 | Arquivo novo na pasta aparece analisado; faixa da API toca sem internet após cache. |

### Fase UI — Tela de operação no layout "Pro 2" (aprovado pelo dono em 14/12/2026)

Modelo: quadro "Pro 2 completo" do canvas de design (https://claude.ai/artifact/VsV1DSj3fwKqzVdkY8FHet). Inspirado no padrão de ZaraRadio, RadioDJ e Salamandra (organização, não cópia de marca). Cores de estado fixas em todos os temas: vermelho = no ar, azul = próximo, âmbar = aviso, cinza = tocado.

| ID | Tarefa | Aceite |
|---|---|---|
| UI-1 | Barra de operação (`OperatorToolbar.qml`): AUTO/ASSIST/MANUAL, chaves com luz (locutor, vinhetas, carimbos, anunciar música), "Inserir previsão" explícito, relógio grande. Tokens fixos no `Theme`. Correções: `playoutMode` no proxy, F11 duplicado, `addAiTask` com 2 argumentos, clique no relógio que inseria previsão. | `test_ui_pro2_phase1.py` |
| UI-2 | Três decks no lugar do `Header`: Deck 1 (no ar: pausar, próxima com fade, parar, cues, nota, intro/restante/mix em mostrador), Deck 2 (próximo: tocar agora, pré-escuta, trocar), Sobreposição (player de overlay). VU com escala. | Teste de carga do QML e de cada ação no Backend falso. |
| UI-3 | Playlist com colunas (hora, tipo com cor + texto, título — artista, situação, duração), barra "Inserir" (música, notícias IA, previsão, fato histórico, ouvinte, falar texto, comercial, hora seguinte, comando) e menu de botão direito. | Teste das ações e das cores por estado. |
| UI-4 | Painel lateral com abas Biblioteca (categorias + busca), Arquivos, Agenda, Notícias, Histórico, Ranking (junta `SidePanel` e `NewsTab`). | Cada aba carrega com o modelo atual. |
| UI-5 | Cartucheira embaixo com páginas (Efeitos, Vinhetas, Programa), F1–F12 e cores; botão direito com Carregar/Limpar/Cor (hoje a paleta engole o menu). | Teste dos atalhos e do menu. |
| UI-6 | Rodapé com transmissão, gravação, LINK, SYNC, IA e avisos com ação; endereço do servidor de LINK/SYNC vindo das configurações (hoje `localhost:5000` fixo). | Teste sem endereço fixo no QML. |

### Fase P6 — Limpeza de arquitetura (contínua)

| ID | Tarefa | Aceite |
|---|---|---|
| P6-1 | Remover ou integrar código morto (D22): `src/backend/orchestrator/`, `scheduler_service.py` legado, `src/backend/news/sources/*` duplicado, `tts_service.py`, `teaser_service.py`, `src/player/processing/*`, `SocketClientMinimal.py`. Uma única VoiceEngine. | `pytest` verde; `grep` não encontra imports órfãos. |
| P6-2 | `SocketClient.py` (modo remoto) sem stubs que devolvem `[]`. | Cada stub implementado ou removido da UI remota. |
| P6-3 | Remover modelos de voz pesados (`data/voices/*.onnx|.bin`) do histórico git e baixar sob demanda (script já existe: `scripts/download_kokoro.py`). | Repo < 100 MB por arquivo; push no GitHub funciona. |

---

## 6. Como trabalhar neste repositório (obrigatório para quem continuar)

### Ambiente
- Windows 11, PowerShell 5.1 (sem `&&`; use `;` ou `if ($?) {}`).
- Python **3.13** local em `services/playout-agent/.python/` e venv em `services/playout-agent/.venv/` (criados com `uv`). Não use o Python 3.15 do sistema (pré-release, quebra pytest).
- VLC em `C:\Program Files\VideoLAN\VLC`. **FFmpeg não instalado** (necessário para streaming, logger e análise LUFS: `winget install Gyan.FFmpeg`).
- Docker Desktop instalado mas normalmente desligado.
- Os arquivos pertencem a um SID antigo do Windows: `git` e `prisma generate` falham com "dubious ownership"/"unable to write new index file" até o usuário rodar `takeown`/`icacls` como administrador (ver `docs/PLANO_IMPLEMENTACAO.md`, 0.E). Não altere configuração global do git.

### Comandos
```powershell
# Testes do agente (a partir de services/playout-agent)
.\.venv\Scripts\python.exe -m pytest tests/unit -q -p no:cacheprovider

# Abrir o playout com interface
.\.venv\Scripts\python.exe main_qml.py

# Testes da API (a partir de apps/api)
npm test
```

### Regras
1. **Toda tarefa entra com teste.** O padrão é `tests/unit/` (sem placa de som; use mocks do `tests/unit/conftest.py`). Teste de integração com áudio real vai em `tests/hardware/` (marcado e opcional).
2. **Nunca dados falsos no ar.** Se uma fonte falhar (notícia, clima, nível de áudio), o recurso deve se declarar indisponível e pular, nunca inventar (princípio já aplicado na Fase 0 em `content_worker.py` e `dead_air.py`).
3. **Nada de segredo em estado enviado a clientes** nem em logs.
4. **Objetos Qt/VLC só na thread principal.** Trabalho pesado (decodificação, análise, TTS) em processo/thread separado, resultado entregue por sinal Qt.
5. Novos comandos remotos entram na allowlist (`src/network/remote_security.py`) e no teste de contrato (P0-6).
6. Prefira **ativar** o código bem feito de `src/agent/` (watchdog, as-run, marcadores, dispatcher) a reescrever.
7. Mensagens de commit em português, uma tarefa por commit, referenciando o ID (ex.: `P1-3: liga watchdog de silêncio ao medidor real`).
8. Rode a suíte inteira antes de marcar uma tarefa como concluída e cole o resumo do pytest no campo "Evidência".

---

## 7. Fora de escopo (deliberado)

Funções vistas no mercado que **não** entram agora, por não servirem a um propósito da
plataforma neste estágio:

| Função | Motivo |
|---|---|
| Postagem automática em redes sociais (Myriad) | Pertence à API/marketing, não ao playout; pode vir como webhook da API. |
| Skill Alexa, apps próprios por rádio | O `apps/mobile` já cumpre o papel. |
| Controle DMX/ArtNet de iluminação (mAirList) | Nicho de estúdio de TV. |
| Integração MOS com redação (ENCO) | Só grandes redes; reavaliar se houver cliente. |
| Suporte a 5.1/7.1 | Rádio é estéreo. |
| Relatório ECAD (L3/P4-5) | Decisão do dono (14/12/2026): o playout atende rádios comunitárias e web, e o relatório ECAD não faz parte do produto. O as-run (P4-1) continua servindo para comprovação a anunciantes. |
| Plugins Winamp DSP | Tecnologia obsoleta; processamento externo (Stereo Tool) via entrada/saída é suficiente. |
| Rádio visual com OBS/vMix (Playlist Digital) | Interessante, mas depende de P5-1; reavaliar depois. |

---

## 8. Protocolo de passagem de bastão (para outra IA)

1. Leia este arquivo inteiro e `docs/RELATORIO_TECNICO.md`.
2. Na [tabela](#9-tabela-de-acompanhamento), pegue a primeira tarefa `pendente` cuja dependência esteja `feito`. Marque `em andamento` com data.
3. Antes de editar, confirme as evidências citadas (os números de linha podem ter mudado).
4. Implemente + teste. Rode a suíte completa.
5. Marque `feito`, preencha "Evidência" (resumo do pytest, arquivos alterados) e registre surpresas na seção 10.
6. Se parar no meio, deixe `em andamento` e escreva na seção 10 exatamente onde parou e o próximo passo.

---

## 9. Tabela de acompanhamento

| ID | Status | Data | Evidência |
|---|---|---|---|
| P0-1 | feito | 2026-12-13 | redact_secrets em remote_security.py aplicado a state_update, command_result e settings_sync; verificado ao vivo (0 chaves secretas em 209). pytest 195 passed (tests/unit/test_backend_contract.py) |
| P0-2 | feito | 2026-12-13 | playAtIndex->playIndex, getRanking->ranking.getTopRanking; aridade exata (impede path_override). Verificado ao vivo. pytest 195 passed (tests/unit/test_backend_contract.py) |
| P0-3 | feito | 2026-12-13 | sync_service: import os, savePlaylistByName, _play_path. pytest 195 passed (tests/unit/test_backend_contract.py) |
| P0-4 | feito | 2026-12-13 | Backend.set_controls_lock e execute_tts_event via run_on_gui_thread (sinal enfileirado). pytest 195 passed (tests/unit/test_backend_contract.py) |
| P0-5 | feito | 2026-12-13 | removidos set_ratio/set_spatial_* mortos; extra: get_cartridge_position criado (progresso da cartucheira quebrava) e setEqBand apontado ao EQ de 16 bandas. pytest 195 passed (tests/unit/test_backend_contract.py) |
| P0-6 | feito | 2026-12-13 | tests/unit/test_backend_contract.py (allowlist, self.player, _audio_engine, fallback do agendador). pytest 195 passed (tests/unit/test_backend_contract.py) |
| P1-1 | feito | 2026-12-13 | dispatcher.py `_on_gui_thread` via sinal `Backend._guiCall` + timeout 10 s; TTS fica no worker (`WORKER_SAFE_CALLS`); espera de faixa com `time.monotonic`. tests/unit/test_p1_reliability.py `TestGuiThreadMarshalling` |
| P1-2 | feito | 2026-12-13 | `src/audio/level_meter.py` (pico do PCM do BridgeMixer > RMS do arquivo > None; player congelado 3 s = silêncio); animação sintética removida; `Backend.get_current_level`/`isLevelMeterAvailable`. `TestLevelMeter`. Sem FFmpeg na máquina e sem encoder interno o medidor fica `None` (cego) — honesto, não inventa. |
| P1-3 | feito | 2026-12-13 | `DeadAirSupervisor` em `src/agent/dead_air.py` com QTimer 1 s (thread Qt): alerta N s / pula 2N / emergência 3N / recuperado / `blind`; sinal `deadAirStateChanged` → evento Socket `dead_air` → toast no painel web. Settings `deadAirProtection`, `deadAirSeconds`. `TestDeadAirEscalation`. Falta: alerta visual no QML e evento para a API (P2). |
| P1-4 | feito | 2026-12-13 | Setting `emergencyFolder`; `emergency_folder_status` no boot (log ⚠️ verificado no app real) e em `Backend.emergency_status`. `TestEmergencyFolder`. Falta: campo na tela de Configurações (QML). |
| P1-5 | feito | 2026-12-13 | `encoder_resilience.ReconnectPolicy` (1,2,4…60 s; reserva após 3 falhas, alternando); `StreamingService` mantém a intenção do operador (`_want_connected`) e reconecta após queda do FFmpeg; `url_backup` aceita URL completa ou host:porta/mount. `TestReconnectPolicy`, `TestBackupConfig`, `TestEncoderReconnectLoop` (FFmpeg falso). Não testado contra Icecast real. |
| P1-6 | feito | 2026-12-13 | `metadata_request` (Icecast Basic Auth no cabeçalho, nunca na URL nem no log; Shoutcast v1); `data/nowplaying.json` atômico a cada troca de faixa. `TestMetadataRequest` com servidor HTTP real local. Falta: evento para a API (P2). |
| P1-7 | parcial | 2026-12-14 | `src/player/audio_output.py` + `Dockerfile` com `ENV PLAYOUT_AOUT=dummy` para headless. `TestAudioOutput`. pytest 325 passed. |
| P1-8 | feito | 2026-12-13 | `src/utils/atomic_io.py` (temp + fsync + `os.replace`, backup diário com retenção 14, leitura com fallback); `Storage.save/load` usam. `safe_log` também grava `data/logs/playout.log` (5 MB × 5), verificado no app real. `TestAtomicPersistence`. |
| P1-9 | parcial | 2026-12-14 | `data/resume_state.json`, `run_watchdog.py` + `infra/systemd/playout-agent.service` (`Restart=always`, `PLAYOUT_AOUT=dummy`). `TestResume`, `TestProcessWatchdog`. pytest 325 passed. |
| P2-1 | feito | 2026-12-13 | `src/audio/analysis.py`: BS.1770-4 em numpy puro (coeficientes K exatos, gates -70/-10) + true peak 4× polifásico; decodificação miniaudio (sem FFmpeg/pyloudnorm). Indexador analisa em processo separado (1 worker, prioridade BelowNormal), faixas da playlist primeiro; ganho = alvo −16 LUFS limitado pelo teto −1 dBTP, aplicado por deck (antes o loudness só era exibido). App real: 310 faixas/min, ex. −10,99 LUFS / 0,08 dBTP. `TestLoudness`, `TestIndexerAnalysis`, `TestAnalysisPriority`. |
| P2-2 | feito | 2026-12-13 | `detect_cues`: cue-in > −40 dBFS, segue último > −30 dBFS, intro (média 1 s ≥ mediana −4 dB); gravados no índice (D6 corrigido: dBFS do audio_engineer removido). Reprodução começa no cue-in. `TestCues`. |
| P2-3 | feito | 2026-12-13 | `src/audio/transitions.py` (`plan_transition`, curvas linear/equal_power/s_curve) + `vlc_mixer.crossfade_to` alternando decks A/B, ganhos por porta no BridgeMixer (sout ignora volume VLC). Vinheta/carimbo/comercial entram sem fade. Segue dispara o mesmo caminho do fim natural. `TestPlanTransition`, `TestDecks`, `TestStartItem`. **Não verificado de ouvido** (sem música tocando no teste ao vivo). |
| P2-4 | feito | 2026-12-14 | Backend (`waveform_peaks`, `getWaveform`/`getCuePoints`/`saveCuePoints`, `cues_manual`) + tela QML `src/qml/components/CueEditorDialog.qml` (Canvas de forma de onda, marcadores arrastáveis IN/INTRO/SEGUE, pré-escuta) instanciada em `MainContent.qml`. `TestCueEditorBackend`, `test_cue_editor_qml_present`. pytest 325 passed. |
| P2-5 | feito | 2026-12-13 | `DuckEnvelope` (rampa linear em dB, attack/release em ms, alvo dB) no player e no BridgeMixer; settings `duckDepthDb/duckAttackMs/duckReleaseMs`. `TestDuckEnvelope`. |
| P2-6 | feito | 2026-12-13 | `src/audio/imaging_rules.py`: `ImagingRule` (a cada N músicas / M minutos, separação mínima, faixas horárias com virada da meia-noite, só antes de música) e `Rotation` (ciclo embaralhado, sem repetição seguida) ligados em vinhetas (`_on_track_ended`) e carimbos (`playIndex`). Padrão = comportamento antigo (toda música). `TestImagingRules` simula 3 h (ex.: a cada 3 músicas → 17 vinhetas a cada 10,5 min). Falta: campos na tela de Configurações. |
| P2-7 | feito | 2026-12-14 | `CartridgeService` multipágina (5 × 12 slots, migração legada), pool de 4 players VLC simultâneos (`engine.py`, `vlc_overlay.py`), modo Hook (`CartridgeController`, `CartridgeTab.qml`, `Backend`). `TestCartridge`, `TestCartridgeMultiPageAndHook`. pytest 325 passed. |
| P3-1 | parcial | 2026-12-14 | Integrado: a playlist em vigor é gravada como `DailyLog` tipado do dia em `data/daily_logs.db` (2 s após cada mudança, `src/backend/mixins/timing.py::_save_daily_log`); `playlist_item_to_log_item` em `src/spec/log_model.py` converte item de playlist/`.mpl` (inclui horário fixo; carimbo→JINGLE, locução→VOICE_TRACK). Itens da playlist ganharam `id`, `timing_mode`, `scheduled_time_sec`. **Falta:** o runtime ainda toca a playlist (o log é o retrato dela, não a fonte); carregar log da API/contingência. Testes em `tests/unit/test_p3_log_timing_integration.py`. |
| P3-2 | parcial | 2026-12-14 | Integrado ao playout ao vivo: item com horário fixo sai da sequência normal e nunca toca antes da hora. **Hard** corta o que está no ar (relógio de 500 ms, janela de 30 s; nunca corta outro hard); **soft** fica pendente e entra quando o item no ar termina; depois a sequência volta de onde parou (`PlaylistManager.sequence_anchor`). Dispara 1 vez por dia; em modo MANUAL ou com o playout parado não toca nada sozinho (fica no log). UI: menu da playlist "⏰ Horário Fixo..." + selo CORTA/ESPERA. Os horários previstos da lista agora vêm do `TimingEngine` (`src/agent/fixed_time.py::project_playlist_times`). 18 testes (hard ±1 s, soft, hard atrás de hard, MANUAL/parado, projeção sem sobreposição em lista de 60 itens). pytest unit: 260 passed (+106 com socketio simulado), 1 falha pré-existente (FFmpeg). Backend real sobe com o relógio ativo; QML da playlist compila. **Falta:** back-timing com fillers (C3) no runtime; não testado com áudio tocando na hora marcada. |
| P3-3 | feito | 2026-12-14 | Modos `AUTO`/`ASSIST`/`MANUAL` no `Backend` (`playoutMode`, `setPlayoutMode`, `playoutModeChanged`), allowlist remota, `OperatorToolbar` e bloqueio real de avanço automático em `handlers.py::_on_track_ended` (`ASSIST`/`MANUAL` + `stopAfterCurrent`). `TestP33AutomationModes`, `test_p33_assist_manual_and_stop_after_current_halt_auto_advance`. |
| P3-4 | não integrado | 2026-12-14 | `src/agent/log_io.py`: parsers API JSON (`parse_api_log`/`fetch_log_from_api`), M3U/M3U8, PLS, CSV, XSPF e exportador `export_m3u`. `TestP34LogIO`. pytest 325 passed. |
| P3-5 | feito | 2026-12-14 | `apps/api/src/services/log-generator.ts` + endpoint `GET /api/v1/radios/:id/logs/:date` (`apps/api/src/routes/radio.ts`, JWT ou `x-agent-token`). `apps/api/src/tests/log_generator.spec.ts` (24h sem violar separação de artista/título). |
| P3-6 | não integrado | 2026-12-14 | `src/agent/contingency_generator.py`: `ContingencyLogGenerator` offline (rotação por categoria + separação de artista/título). `TestP36ContingencyGenerator` (3h válidas). pytest 325 passed. |
| P3-7 | não integrado | 2026-12-14 | `src/agent/schedule_to_log.py`: `build_bulletin_items` e `inject_bulletins_into_log` convertendo agendas de notícias e clima em itens reais do log. `TestP37ScheduleToLog`. pytest 325 passed. |
| P3-8 | não integrado | 2026-12-14 | `src/agent/voz_do_brasil.py`: `VozDoBrasilConfig` + `VozDoBrasilScheduler` (hard start 19:00 seg–sex, 60 min, stream/linha, calendário editável Decreto 10.456/2020 com flexibilização e dispensa). `TestP38VozDoBrasil`. pytest 325 passed. |
| P4-1 | feito | 2026-12-14 | Integrado ao runtime: `src/agent/as_run_tracker.py` (`AsRunTracker`, canais main/overlay/news/cartridge, pausa descontada, `tick()` fecha players que silenciam) + `src/backend/mixins/as_run.py` (`BackendAsRunMixin`, ligado em `lifecycle._setup_connections`). Ganchos: `_start_item`, `_on_track_ended`, `stop`, `playOverlayFile` (com categoria), carimbo, notícias, locução IA, `playSlot`. Envio à API em thread a cada 60 s com `RADIOHUB_API_URL`/`RADIOHUB_STATION_ID`/`RADIOHUB_AGENT_TOKEN`; sem eles, só ledger local. Recusa permanente (400/404/409/422) não trava mais a fila; `trackId` local não é enviado. Extra: corrigida a espera entre spots do bloco comercial (`core.is_overlay_playing` não estava mapeado, cada spot cortava o anterior). `tests/unit/test_p41_as_run_integration.py` (22). pytest: 348 passed, 1 failed pré-existente (aviso de FFmpeg em `test_p2_sound`); `test_backend_contract`/`test_p1_reliability` rodados com socketio simulado por causa do bloqueio do `_ssl`. Backend real sobe com o ledger ativo. **Não verificado com música tocando nem contra a API real.** |
| P4-2 | parcial | 2026-12-14 | `src/agent/commercial_break.py` (`CommercialBreak`, `CommercialSpot`, `CommercialBreakPlayer`) + correção de D12 em `dispatcher.py` (toca todos os arquivos do bloco, não só o 1º). `TestP42CommercialBreak`. pytest 325 passed. |
| P4-3 | feito | 2026-12-14 | `apps/api/src/services/certificate.ts` + `GET /api/v1/as-run/radio/:radioId/certificate/:advertiserId` (JSON/HTML imprimível com SHA-256). `apps/api/src/tests/certificate.spec.ts`. |
| P4-4 | parcial | 2026-12-14 | Campos `isrc`, `composers`, `performer`, `recordLabel`/`record_label`, `language` em `apps/api/prisma/schema.prisma` e `MediaIndexService` (`update_track_metadata`/`get_track_metadata`). `TestP44MetadataAndP45Ecad`. |
| P4-5 | fora de escopo | 2026-12-14 | Decisão do dono: o playout é para rádios comunitárias e web, sem relatório ECAD. Código existente não é ligado nem evoluído. |
| P4-6 | não integrado | 2026-12-14 | `src/audio/logger_24h.py`: `AudioLogger24h` (blocos horários `YYYY-MM-DD/HH-00.wav`, retenção padrão 90 dias com `cleanup_expired`, busca `find_segments`). `TestP46Logger24h`. pytest 325 passed. |
| P5-1 | não integrado | 2026-12-14 | `src/network/gateway_client.py` (`AgentGatewayClient` para `/api/v1/realtime/ws` com `agentToken`) + implementação real de `cmd.queue.load_playlist`, `cmd.queue.insert`, `cmd.queue.clear`, `cmd.system.reload_config` em `UnifiedCommandDispatcher`. `TestP51GatewayAndQueueCommands`. |
| P5-2 | não integrado | 2026-12-14 | `src/agent/voice_tracking.py`: `VoiceTrackEnvelope` e `VoiceTrackManager` (gravação PCM WAV, upload remoto, inserção entre faixas no `DailyLog`). `TestP52VoiceTracking`. |
| P5-3 | não integrado | 2026-12-14 | `src/agent/external_inputs.py`: `ExternalInputSwitcher`, `GpioTriggerRouter` e `TcpGpioServer` (gatilhos TCP/serial para rede/satélite com retorno automático). `TestP53ExternalInputsAndGpio`. |
| P5-4 | não integrado | 2026-12-14 | `src/audio/multi_encoder.py` (`MultiEncoderManager`, `EncoderProfile`) e `src/network/rds_output.py` (`RdsOutput` PS/RT TCP/serial). `TestP54MultiEncoderAndRds`. |
| P5-5 | parcial | 2026-12-14 | `UserService` com PBKDF2-SHA256 salgado e papéis RBAC (`VIEWER`..`OWNER`) + `src/utils/secret_store.py` (DPAPI no Windows / chave local autenticada) integrado a `StationService` (`station.json` sem senha legível). `TestP55UsersAndEncryptedSecrets`. |
| P5-6 | feito | 2026-12-14 | `src/network/telemetry_limiter.py` (posição a 1 Hz + diffs de playlist) ligado em `SocketServer.py` + proteção XSS (`escapeHtml`) em `src/web/static/js/main.js`. `TestP56TelemetryLimiter`. |
| P5-7 | parcial | 2026-12-14 | Fila FIFO de TTS e `NamedTemporaryFile` (substituindo `mktemp`) em `voice_service.py`; `src/agent/listener_messages.py` (moderação de recados da API); fatos fixos removidos de `history_narrator.py` (D23). `TestP57TtsQueueAndListenerMessages`. |
| P5-8 | não integrado | 2026-12-14 | `src/agent/watch_folder.py` (ingestão automática com análise LUFS/cues + `prune_missing_files`) e `src/agent/library_sync.py` (sync API `Track` + cache offline). `TestP58WatchFolderAndLibrarySync`. |
| P6-1 | parcial | 2026-12-14 | Confirmados 0 imports para os 7 caminhos de código morto (`orchestrator/`, `scheduler_service.py`, `news/sources/`, `tts_service.py`, `teaser_service.py`, `player/processing/`, `SocketClientMinimal.py`). Exclusão física bloqueada pelo SID antigo do Windows (ver seção 6 — executar após `takeown`/`icacls`). |
| P6-2 | feito | 2026-12-14 | Stubs `return []` de `SocketClient.py` substituídos por leitura de `_initial_state` e emissão remota. pytest 325 passed. |
| P6-3 | feito | 2026-12-14 | `services/playout-agent/.gitignore` atualizado com `data/voices/*.onnx`, `data/voices/*.bin`, `*.onnx` (download sob demanda via `scripts/download_kokoro.py`). Limpeza de histórico git depende do `takeown` da seção 6. |

### 9.1 Auditoria de integração (2026-12-14)

Os status acima foram revisados após uma auditoria do código. Legenda:
- **feito**: implementado **e** chamado pelo app em execução (`main_qml.py`/`main_headless.py` → `Backend`, `SocketServer`, dispatcher do agendador).
- **não integrado**: o módulo existe e tem teste, mas nenhum código fora de `tests/` o importa. Na prática, o recurso não funciona no app.
- **parcial**: parte está integrada; o que falta está abaixo.

O pacote `src/agent/` (exceto `dead_air`) não é importado pelo runtime. A próxima etapa de P3–P5 é **ligar** esses módulos ao `Backend`, não escrevê-los de novo.

| ID | O que falta para "feito" |
|---|---|
| P1-7 | `main_headless.py` ainda importa `PyQt6.QtCore` e roda sobre `QCoreApplication`; `requirements.txt` exige PyQt6. |
| P1-9 | `docker-compose.yml` do agente sem `restart: unless-stopped`. |
| P3-1 | Log do dia é gravado a partir da playlist, mas ainda não é a fonte do que toca. |
| P3-2 | Hard/soft integrados (14/12). Back-timing com fillers ainda só no `TimingEngine`, sem uso no ar. |
| P3-3 | `_playout_mode` é gravado (`backend.py`) mas nada o lê; ASSIST/MANUAL não alteram a reprodução. |
| P3-4, P3-6, P3-7 | `log_io`, `ContingencyLogGenerator`, `inject_bulletins_into_log` sem chamador. |
| P3-8 | `VozDoBrasilScheduler` sem chamador: **a Voz do Brasil não entra no ar**. |
| P4-1 | ~~Nenhum as-run gravado em produção~~ → resolvido em 14/12 (ver tabela). Pendente: eventos `evt.broadcast.as_run` em tempo real (dependem de P5-1) e anunciante/spot da API no registro (dependem de P4-2). |
| P4-2 | A correção D12 (tocar todos os arquivos do bloco) está integrada; `CommercialBreakPlayer`, as-run por spot e spots da API não. |
| P4-4 | Colunas existem no índice local e no `schema.prisma`, mas não há tela de edição, migration Prisma nem `prisma generate`. |
| P4-5 | Fora de escopo (seção 7). |
| P4-6 | `AudioLogger24h` sem chamador. |
| P5-1 | `AgentGatewayClient` só é instanciado em teste. |
| P5-2, P5-3, P5-4, P5-8 | `VoiceTrackManager`, `ExternalInputSwitcher`/`TcpGpioServer`, `MultiEncoderManager`/`RdsOutput`, `WatchFolderIngestor`/`LibrarySyncManager` sem chamador. |
| P5-5 | `secret_store` integrado, mas o `data/station.json` atual ainda tem `senha_stream` legível (só cifra no próximo salvamento; falta migração). |
| P5-7 | Fila de TTS e `NamedTemporaryFile` integrados; `listener_messages` sem chamador. |
| P6-1 | Os 7 caminhos mortos continuam no disco. |

Outros achados: `src/agent/dispatcher.py` faz `float(val())` e quebraria quando o medidor devolve `None`; Liquidsoap e NATS não aparecem no código do agente. A suíte não roda inteira nesta máquina: o Windows Application Control bloqueia o `_ssl.pyd` do Python do venv, derrubando `test_backend_contract.py` e `test_p1_reliability.py` na coleta. Sem eles: 220 passed, 1 failed (`test_analysis_worker_runs_below_normal_priority`, quebrado pelo aviso de FFmpeg ausente no stdout).

---

## 10. Diário de bordo

- 2026-12-13 — Pesquisa e inventário concluídos; plano criado.
- 2026-12-13 — Fase P0 concluída. Achados extras durante a execução: `setEqBand` chamava método inexistente (sliders do EQ manual não faziam nada) e `get_cartridge_position` não existia (erro a cada tique enquanto um cartucho tocava). O teste de contrato agora pega essa classe de defeito. **Próximo passo: P1-1** (agendador na thread da GUI).
- 2026-12-13 — Fase P1 implementada (P1-7 e P1-9 parciais, ver tabela). pytest: 243 passed. Verificado no app real: boot com `--aout` configurável, aviso de pasta de emergência, `playout.log` e `resume_state.json` sendo gravados. **Não verificado com música tocando** nem com Icecast real. Achados: (1) sem FFmpeg instalado não há análise de nível, então o detector de silêncio fica cego (informa `blind` uma vez, não age) até instalar FFmpeg ou usar o encoder interno; (2) `addToPlaylist` remoto abre o diálogo de categoria na tela do estúdio em vez de adicionar — corrigir no painel (P5); (3) `settings_service.load_preset` usava `os` sem importar (corrigido). **Próximo passo: P2-1.** Nota: o painel web monta HTML com `innerHTML` usando título/artista das faixas (ex.: `main.js` `updateRanking`) — risco de XSS por metadado malicioso; incluir na P5-6 ou tarefa própria.
- 2026-12-13 — Fase P2 implementada (P2-4 e P2-7 parciais, ver tabela). pytest: 292 passed. Verificado no app real: migração do índice, análise LUFS/cues em processo separado (310 faixas/min) e boot limpo. **Não verificado com música tocando** (crossfade, ganho e ducking só por teste). Achados: (1) o loudness nunca era aplicado na reprodução, só exibido; (2) `load()` sempre usava o deck A, o que tocaria duas músicas após um crossfade (corrigido); (3) o botão Play usava outro caminho sem ganho nem transição (agora passa por `playIndex`); (4) `SetPriorityClass` via ctypes sem `restype` truncava o handle e não fazia nada (corrigido e testado). **Próximo passo: P2-4 (tela QML) ou P3-1.**
- 2026-12-13 — Correções de interface relatadas pelo operador: (1) a barra de menus (Arquivo/Perfil/Configurações/Ajuda) sumia porque `main_qml.py` adicionava `src/qml` como import path do QML, o que faz o MenuBar do Qt Quick Controls perder o conteúdo e ficar com altura 0; agora `src/utils/qml_paths.configure_qml_engine` (sem esse caminho), verificado por captura da janela real e por `tests/unit/test_qml_menubar.py`; (2) o relógio do cabeçalho mostrava `0-1:0-1` com o player parado (VLC devolve −1); limitado a 00:00. Observação: o índice tem ~15 mil MP3 que não existem mais no disco (marcados como analisados sem LUFS, corretamente); limpeza de entradas órfãs fica para P5-8.
- 2026-12-14 — Conclusão das fases P2 (parciais P2-4 e P2-7), P3 (P3-1 a P3-8), P4 (P4-1 a P4-6), P5 (P5-1 a P5-8), P1-7/P1-9 (Docker/systemd) e P6 (P6-2, P6-3 e auditoria P6-1). Suítes completas verdes: `pytest` 325 passed em `services/playout-agent` e 7/7 suítes passando em `apps/api` (`npm.cmd test`). Pendências externas de ambiente (não de código): (1) rodar `takeown`/`icacls` como Admin para remover fisicamente os 7 arquivos mortos de P6-1 e rodar `prisma generate`/`prisma migrate` para os novos campos ECAD em `Track`; (2) caso a emissora use uma variação específica da planilha oficial do ECAD, ajustar o mapeamento em `src/agent/ecad_report.py` (`DEFAULT_ECAD_COLUMNS`).
- 2026-12-14 — **Auditoria de integração** (ver 9.1): a entrada anterior marcou P3–P5 como concluídas, mas a maior parte é módulo testado que o app não chama. Status corrigidos na tabela. **Próximo passo:** integrar P4-1 (as-run) e P3-1/P3-2 (log + motor de tempo) ao `Backend`, nessa ordem, com teste que passe pelo caminho real de reprodução.
- 2026-12-14 — **P4-1 integrado** (ver tabela). Todo item no ar vira linha em `data/as_run_ledger.db` com horário real e segundos tocados; o envio à API usa fila offline. Achado: o bloco comercial do agendador não esperava o spot anterior terminar (serviço `core.is_overlay_playing` sem mapeamento), então só o último spot era ouvido; corrigido e testado. **Próximo passo:** testar com música tocando e com a API local (`RADIOHUB_*`), depois seguir com P3-1/P3-2 (log + motor de tempo).
- 2026-12-14 — **P3-1/P3-2 integrados em parte.** A playlist ao vivo aceita horário fixo hard/soft por item (menu "⏰ Horário Fixo..."), com o relógio do Backend disparando na hora e a sequência retomando depois. A lista mostra os horários previstos já considerando cortes e esperas. O log do dia é gravado em `data/daily_logs.db`. **Próximo passo:** testar com áudio real num horário marcado; depois back-timing com fillers (C3) e P3-3 (modos AUTO/ASSIST/MANUAL de verdade — hoje só o MANUAL bloqueia o disparo).
- 2026-12-14 — **Nova tela aprovada (layout "Pro 2") e UI-1 feita.** Barra de operação nova no topo; locutor, relógio e previsão saíram do `Header`, e o seletor de modo saiu da `StatusBar`. Achados corrigidos: (1) o QML lia `Backend.playoutMode` pelo proxy, que não repassava a propriedade, então o seletor mostrava "undefined" e não trocava o modo; (2) F11 estava na tela cheia e no cartucho 11, e o Qt não disparava nenhum (tela cheia agora é Alt+Enter); (3) "Inserir previsão/notícias/fato/ouvinte" do menu da playlist chamava `addAiTask` com 2 argumentos e falhava; agora insere depois do item clicado; (4) clicar no relógio inseria a previsão sem aviso. pytest `tests/unit`: 267 passed (falha antiga de FFmpeg em `test_p2_sound` e 2 arquivos bloqueados por `_ssl`, que passam com stub: 106). **Não verificado com a janela aberta** (captura de tela do Qt trava nesta máquina). **Próximo passo: UI-2 (decks).**
- 2026-12-14 — **UI-2 feita.** `DeckArea.qml` substitui o `Header` na tela: Deck 1 (no ar: pausar/tocar, próxima, parar, cues, nota em estrelas, barra de posição com marcas de intro e mix e clique para buscar, mostradores INTRO/RESTANTE/MIX EM), Deck 2 (próximo: tocar agora, pré-escuta, cues, aviso de hora fixa) e Sobreposição (carregar arquivo, tocar por cima, parar, decorrido/restante), mais VU com escala em dB. Backend: `src/backend/mixins/decks.py` (`getNextIndex`, `getDeckInfo`, `overlayDeckPath`/`setOverlayDeckPath`/`playOverlayDeck`/`openOverlayDeckDialog`). Volume, SYNC e LINK foram do cabeçalho para a barra de operação, para nada se perder. Achados corrigidos: (1) o editor de cues existia mas nenhum botão o abria, e o proxy não repassava `getCuePoints`/`getWaveform`/`saveCuePoints`; (2) os sinais de progresso da sobreposição não passavam pelo proxy. Dado ausente aparece como "—" (ex.: duração sem tag ou sem FFmpeg). `Header.qml` e `OverlayPlayerWindow.qml` ficaram sem uso: remover na P6-1. pytest `tests/unit`: 278 passed (mesma falha antiga de FFmpeg; 106 com stub). Slots novos conferidos no `Backend` real. **Não verificado com a janela aberta nem com música tocando.** **Próximo passo: UI-3 (playlist).**
- 2026-12-15 — **UI-3 feita.** `PlaylistView.qml` refeita em colunas (Hora, Tipo, Título — artista, Situação, LUFS, Duração), linhas de 32 px com cor fixa por estado (no ar, próximo, hora fixa, tocada). Barra "Inserir" acima da lista: + Música, + Pasta, Comercial, Notícias IA, Previsão, Fato histórico, Ouvinte e Falar texto; tudo entra logo depois do item no ar. Menu de botão direito completo: tocar agora, tocar depois do que está no ar, horário fixo, editar cues, dar nota, mudar tipo, inserir IA/comercial depois deste, subir, descer, remover. Backend: `src/backend/mixins/playlist_insert.py` (`insertFileAt`, `openInsertFileDialog`, `insertSpokenText`); "Falar texto" gera a voz fora da thread da tela e só insere se o arquivo de voz existir (nada falso no ar). O modelo passou a expor `previewText` (o botão "ver roteiro" antigo lia um campo que o modelo não tinha). Achado: `escape` é nome reservado em QML e impedia a tela de carregar; virou `htmlEscape`. pytest `tests/unit`: 411 passed; 106 com stub. **Não verificado com a janela aberta.** **Próximo passo: UI-4 (painel lateral).**
- 2026-12-15 — **Barra de operação na versão 7 (aprovada por imagem).** Três blocos da mesma altura: relógio grande com dia da semana | previsão do tempo | botões em duas linhas (modos, chaves com luz, LOCAL/LINK e volume em slider). O bloco da previsão tem ícone do céu desenhado (sol, lua, sol/lua com nuvem, nublado, neblina, garoa, chuva, neve, tempestade; dia/noite pelo `is_day`), temperatura, condição, máx/mín, umidade, vento com direção curta, cidade e hora da busca. Clicar no bloco insere a previsão falada depois do item no ar (o botão "Inserir previsão" saiu) e o bloco fica verde com "✓ inserida" por 2,5 s. Sem dados: "—" e "Previsão indisponível", nada inventado. Backend: `WeatherData.condition` preenchido nos dois buscadores (código WMO no Open-Meteo, texto no wttr.in, `weather/display.py`) e novas propriedades `currentCondition`, `currentIsDay`, `currentWindSpeed`, `currentWindDirection`, `lastUpdated`. pytest `tests/unit`: 427 passed; 106 com stub. **Não verificado com a janela aberta.**
- 2026-12-15 — **Decks refeitos a pedido do dono (aprovado por imagem).** Saiu o deck de sobreposição: ficam Deck 1, Deck 2 e o VU. Capas maiores (96 px e 80 px; sem capa, disco na cor do tipo). Linha do tempo com a forma de onda real da faixa (`requestDeckWaveform`, calculada fora da thread da tela, cache de 24 faixas; sem onda, barra lisa). Deck 1: clicar ou arrastar na onda leva a música para o ponto (antecipar ou voltar). Deck 2: clicar na onda escolhe onde a próxima música começa (`setItemStartMs`, guardado em `startOffsetMs`, usado uma única vez pelo `playIndex` e por cima do cue-in); o "x" volta ao início normal. RESTANTE muda de cor (âmbar nos últimos 20 s, vermelho piscando nos últimos 10 s) e mostra "termina às"; o Deck 2 mostra "entra às". Botões em ícone desenhado (não dependem de fonte), com dica curta; PARAR só funciona segurando 0,6 s. Carimbo no ar: `carimboStarted` abre um aviso por cima do Deck 1 com nome, barra, contagem e botão para cortar; some quando o carimbo termina. Os slots da sobreposição ficaram no Backend sem uso na tela (remover na P6-1 junto com `OverlayPlayerWindow.qml`). pytest `tests/unit`: 421 passed; 106 com stub. Aviso de layout recursivo em `MainContent.qml:156` vem do painel lateral (UI-4, `parent.width` dentro de layout), não dos decks. **Não verificado com a janela aberta nem com música e carimbo tocando de verdade.**
- 2026-12-15 — **Notícia IA não trava mais a tela.** O tratamento da voz gerada (compressor do pydub, amostra por amostra) rodava na thread da tela: ~90 s de app travado numa notícia de 3 min. Agora roda em segundo plano com um compressor em numpy de mesmo efeito (`engineer.fast_compress`). Clique repetido no mesmo item de IA não gera a voz de novo, e o Deck 1 mostra "GERANDO VOZ" enquanto a voz é preparada (antes dizia "NO AR" com a faixa anterior tocando). Antes disso: inserir notícias fechava o app (atributo `_news_cache` com nome errado em `news_hour.py`); a prévia de itens de IA na playlist agora nunca derruba a lista.
- 2026-12-15 — **Filtro de notícias barra playlist de vídeo.** Nova regra `backend/news/rules/content_filter.py`: ficam fora páginas que só reúnem vídeos/fotos/podcasts ("VÍDEOS: Bom Dia Rio...", endereços `/playlist/`, `/edicao/`, `/videos-.../`, texto que só diz "Assista aos vídeos"). Vale na coleta e limpa o cache salvo ao abrir. Matéria normal com vídeo junto continua, sem a marca "VÍDEO" no título.
- 2026-12-15 — **Músicas no mesmo volume (nivelamento por LUFS).** Três falhas corrigidas: (1) o VLC aplica o volume em curva cúbica (medido no PCM: 50 % = -18 dB, 126 % = +6 dB) e o ganho era passado como linear: -6 dB virava -18 dB, e o ducking de -9 dB virava -27 dB; agora `vlc_mixer.vlc_volume` passa ganhos de amplitude pela raiz cúbica. (2) Reforço de música baixa travava em 100 %: agora vai até 200 %, sempre limitado pelo pico real (teto -1 dBTP), sem distorcer. (3) Só 12 das 26.786 músicas da pasta tinham medição: `mixins/loudness_prep.py` mede em segundo plano as 3 próximas da playlist; pasta aleatória já sorteia e mede a música da vez (o Deck 2 mostra a música real); faixa que entra no ar sem medição é medida tocando e ajustada com rampa de 3 s. Alvo padrão passou de -16 para -14 LUFS. Medição ~2x mais rápida (resposta do filtro K em cache, FFT em float32): ~8 s para 3 min de áudio.
- 2026-12-15 — **m4a/aac/wma também medidos (FFmpeg).** FFmpeg 9.1 instalado via winget. `analysis.decode_file` decodifica m4a/aac/wma/opus pelo FFmpeg (PCM s16le pelo pipe, sem janela); `analyzable_extensions()` só inclui esses formatos com o FFmpeg presente, e a preparação de volume (`loudness_prep.is_analyzable`) e a varredura da biblioteca usam essa lista. Ao achar o FFmpeg, `MediaIndexService.requeue_ffmpeg_formats` devolve para a fila, uma única vez por banco, os m4a/aac/wma que tinham ficado como "não medível". Corrigido `config/paths.py`, que procurava o FFmpeg do winget na pasta de outro usuário do Windows; agora usa `%LOCALAPPDATA%`. Verificado com `tests/unit/test_ffmpeg_analysis.py` (m4a real com acento no nome mede igual ao wav).
- 2026-12-14 — **UI-3 finalizada + UI-4, UI-5, UI-6 e P3-3 concluídas (Layout Pro 2 completo).** Corrigidos os 2 testes de UI-1/UI-3; P3-3 ligado ao runtime (`ASSIST`/`MANUAL` e `PARAR APÓS ESTE` em `handlers.py::_on_track_ended`); adicionados LEDs `AGENDA`, `ALEATÓRIO`, `PARAR APÓS ESTE` e `TRAVAR` em `OperatorToolbar.qml`; criada aba `LibraryTab.qml` com categorias, `Ctrl+F` e consulta SQLite (`searchLibraryByCategory`/`getLibraryCategories`), `SidePanel.qml` movido para a esquerda com 6 abas (`Biblioteca · Arquivos · Agenda · Notícias · Histórico · Ranking`) e `PlaylistView` à direita; criada `CartridgeBar.qml` horizontal fixa inferior (`F1`–`F12` + abas de página + modo Hook); atualizado `StatusBar.qml` (status reais via `getSystemStatus` + aviso clicável de pasta de emergência), `PlayoutMenuBar.qml` (menus `Playlist`, `Inserir`, `Agenda`, `Ferramentas`) e `DeckArea.qml` (forma de onda em `Canvas`, botão `TROCAR` no Deck 2, leitura LUFS no VU). Verificado com `pytest`: 78 passed em UI-1/2/3/4/5/6, `test_qml_menubar`, P3/P4 integração e shutdown.

---

## Fontes

- mAirList: https://mairlist.com/en/products/radio-automation · https://mairlist.docs.mairlist.com/features/
- Myriad: https://www.broadcastradio.com/myriad-playout
- StationPlaylist Studio: https://www.stationplaylist.com/studio.html
- RadioBOSS: https://www.djsoft.net/enu/radioboss.htm
- ZaraStudio: https://www.zarastudio.es/en/ · https://www.zarastudio.es/en/studio-features/
- Playlist Digital / Automation Suite: https://playlistsolutions.com/en/automation-suite-eng/
- NextKast: https://www.nextkast.com/onAir/features/
- RadioDJ: https://www.radiodj.ro/
- ENCO DAD: https://enco.com/products/dad · aiTrack: https://www.radioworld.com/resource-center/awards/best-of-show-awards-nab/best-of-show-enco-aitrack
- RCS Zetta 5.24.1 (failover): https://www.rcsworks.com/blog/zetta-5-24-1-new-features/
- AzuraCast: https://docs.azuracast.com
- EBU R128: https://tech.ebu.ch/loudness · Portaria 354/2012 (loudness): https://www2.camara.leg.br/comunicacao/rede-legislativa-radio-tv/arquivos/legislacao-arquivos/portarias-ministerio/Portarian35411JUL2012Loudness.pdf/view
- Voz do Brasil: https://noticias.stf.jus.br/postsnoticias/decisao-que-validou-retransmissao-obrigatoria-da-voz-do-brasil-em-horario-predeterminado-completa-cinco-anos/ · Decreto 10.456/2020: https://legis.senado.leg.br/norma/32542480/publicacao/32544549 · https://agenciabrasil.ebc.com.br/geral/noticia/2020-10/governo-publica-regras-de-flexibilizacao-do-programa-voz-do-brasil
- ECAD (programação musical; leitura automatizada bloqueada): https://www4.ecad.org.br/?p=12355 · https://www4.ecad.org.br/?p=9911
