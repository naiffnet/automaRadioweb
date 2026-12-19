using System;
using System.IO;
using System.Net.Security;
using System.Net.Sockets;
using System.Security.Authentication;
using System.Text;
using System.Threading;
using System.Threading.Channels;
using System.Threading.Tasks;
using Eldoradio.Models;
using Eldoradio.Models.Enums;
using Eldoradio.Services.Interfaces;

namespace Eldoradio.Services
{
    /// <summary>
    /// Gerencia conexões e transmissão de áudio em tempo real para servidores de streaming (Icecast e Shoutcast).
    /// Arquitetura resiliente com canal produtor-consumidor (System.Threading.Channels),
    /// suporte a SSL/TLS e reconexão com recuo exponencial e jitter.
    /// </summary>
    public class StreamingManager : IStreamingManager
    {
        private TcpClient? tcpClient;
        private Stream? activeStream; // NetworkStream ou SslStream
        private CancellationTokenSource? streamCts;
        private StreamingService? activeService;
        private StreamingStatus status = StreamingStatus.Disconnected;
        private bool isDisposed = false;
        private long totalBytesSent = 0;
        private int reconnectAttempts = 0;
        private readonly object syncLock = new();

        // Canal de áudio com limite de buffer para absorver latência de rede sem engasgar o player
        private Channel<byte[]>? audioChannel;
        private Task? backgroundSenderTask;

        // ===== EVENTOS =====

        /// <summary>Disparado quando o status do streaming se altera.</summary>
        public event EventHandler<StreamingStatusChangedEventArgs>? StatusChanged;

        /// <summary>Disparado periodicamente com a quantidade de bytes enviados.</summary>
        public event EventHandler<long>? BytesSentUpdated;

        // ===== PROPRIEDADES =====

        /// <summary>Serviço atualmente ativo.</summary>
        public StreamingService? ActiveService => activeService;

        /// <summary>Status atual da transmissão.</summary>
        public StreamingStatus Status => status;

        /// <summary>Indica se está ativamente conectado e transmitindo.</summary>
        public bool IsStreaming => status == StreamingStatus.Connected;

        /// <summary>Total de bytes transmitidos na sessão atual.</summary>
        public long TotalBytesSent => totalBytesSent;

        public StreamingManager()
        {
        }

        /// <summary>
        /// Inicia a transmissão para o serviço especificado.
        /// </summary>
        public async Task<bool> StartStreamingAsync(StreamingService service)
        {
            if (isDisposed) throw new ObjectDisposedException(nameof(StreamingManager));

            if (status == StreamingStatus.Connected || status == StreamingStatus.Connecting)
            {
                await StopStreamingAsync();
            }

            activeService = service;
            totalBytesSent = 0;
            reconnectAttempts = 0;
            streamCts = new CancellationTokenSource();

            SetStatus(StreamingStatus.Connecting, "Conectando ao servidor...");

            try
            {
                bool connected = await ConnectAsync(service, streamCts.Token);
                if (connected)
                {
                    // Inicializa a fila de streaming não-bloqueante (Bounded Channel)
                    var channelOptions = new BoundedChannelOptions(50)
                    {
                        FullMode = BoundedChannelFullMode.DropOldest, // Evita estouro de memória em rede lenta
                        SingleReader = true,
                        SingleWriter = false
                    };
                    audioChannel = Channel.CreateBounded<byte[]>(channelOptions);

                    // Dispara consumidor em background
                    backgroundSenderTask = Task.Run(() => ProcessAudioQueueAsync(streamCts.Token));

                    SetStatus(StreamingStatus.Connected, "Transmitindo ao vivo");
                    LogService.Info($"Streaming conectado com sucesso: {service.Name} ({service.ServerUrl}:{service.Port})");
                    return true;
                }
                else
                {
                    SetStatus(StreamingStatus.Error, "Falha na negociação com o servidor de streaming");
                    return false;
                }
            }
            catch (Exception ex)
            {
                LogService.Error($"Erro ao conectar streaming para {service.Name}", ex);
                SetStatus(StreamingStatus.Error, ex.Message);
                return false;
            }
        }

        /// <summary>
        /// Interrompe a transmissão atual e drena os recursos.
        /// </summary>
        public async Task StopStreamingAsync()
        {
            if (status == StreamingStatus.Disconnected) return;

            try
            {
                streamCts?.Cancel();
                audioChannel?.Writer.TryComplete();
            }
            catch { }

            if (backgroundSenderTask != null)
            {
                try
                {
                    await Task.WhenAny(backgroundSenderTask, Task.Delay(1000));
                }
                catch { }
            }

            lock (syncLock)
            {
                try
                {
                    activeStream?.Dispose();
                    activeStream = null;
                }
                catch { }

                try
                {
                    tcpClient?.Close();
                    tcpClient?.Dispose();
                    tcpClient = null;
                }
                catch { }
            }

            SetStatus(StreamingStatus.Disconnected, "Desconectado");
            LogService.Info("Streaming desconectado");
        }

        /// <summary>
        /// Enfileira um bloco de dados de áudio no buffer de transmissão de forma não-bloqueante.
        /// </summary>
        public Task<bool> SendAudioAsync(byte[] buffer, int offset, int count)
        {
            if (status != StreamingStatus.Connected || audioChannel == null || streamCts == null || streamCts.IsCancellationRequested)
                return Task.FromResult(false);

            byte[] chunk = new byte[count];
            Buffer.BlockCopy(buffer, offset, chunk, 0, count);

            // Escrita rápida no channel (não bloqueia a thread de áudio/UI)
            return Task.FromResult(audioChannel.Writer.TryWrite(chunk));
        }

        /// <summary>
        /// Tarefa consumidora em background que descarrega o canal de áudio no stream de rede.
        /// </summary>
        private async Task ProcessAudioQueueAsync(CancellationToken ct)
        {
            if (audioChannel == null || activeStream == null) return;

            try
            {
                var reader = audioChannel.Reader;
                while (await reader.WaitToReadAsync(ct))
                {
                    while (reader.TryRead(out byte[]? chunk))
                    {
                        if (chunk != null && chunk.Length > 0 && activeStream != null)
                        {
                            await activeStream.WriteAsync(chunk.AsMemory(0, chunk.Length), ct);
                            Interlocked.Add(ref totalBytesSent, chunk.Length);
                            BytesSentUpdated?.Invoke(this, totalBytesSent);
                        }
                    }
                }
            }
            catch (OperationCanceledException) { }
            catch (Exception ex)
            {
                LogService.Warning($"Erro na transmissão contínua de áudio: {ex.Message}");
                SetStatus(StreamingStatus.Error, "Conexão perdida com o servidor de streaming");
                _ = HandleReconnectAsync();
            }
        }

        /// <summary>
        /// Atualiza metadados da faixa tocando no Icecast/Shoutcast.
        /// </summary>
        public async Task UpdateMetadataAsync(string title, string artist)
        {
            if (activeService == null || !IsStreaming) return;

            try
            {
                string songInfo = string.IsNullOrWhiteSpace(artist) ? title : $"{artist} - {title}";
                if (string.IsNullOrWhiteSpace(songInfo)) return;

                if (string.Equals(activeService.ServerType, "Icecast", StringComparison.OrdinalIgnoreCase))
                {
                    await UpdateIcecastMetadataAsync(activeService, songInfo);
                }
            }
            catch (Exception ex)
            {
                LogService.Warning($"Não foi possível atualizar metadados no stream: {ex.Message}");
            }
        }

        private async Task UpdateIcecastMetadataAsync(StreamingService service, string songInfo)
        {
            try
            {
                using var client = new System.Net.Http.HttpClient();
                client.Timeout = TimeSpan.FromSeconds(5);

                string auth = Convert.ToBase64String(Encoding.ASCII.GetBytes($"{service.Username ?? "source"}:{service.Password ?? ""}"));
                client.DefaultRequestHeaders.Authorization = new System.Net.Http.Headers.AuthenticationHeaderValue("Basic", auth);

                string mount = service.MountPoint ?? "/live";
                if (!mount.StartsWith("/")) mount = "/" + mount;

                string scheme = service.Port == 443 ? "https" : "http";
                string url = $"{scheme}://{service.ServerUrl}:{service.Port}/admin/metadata?mode=updinfo&mount={Uri.EscapeDataString(mount)}&song={Uri.EscapeDataString(songInfo)}";
                
                var response = await client.GetAsync(url);
                if (response.IsSuccessStatusCode)
                {
                    LogService.Debug($"Metadados de streaming atualizados: {songInfo}");
                }
            }
            catch (Exception ex)
            {
                LogService.Debug($"Erro ao atualizar metadados Icecast via HTTP: {ex.Message}");
            }
        }

        private async Task<bool> ConnectAsync(StreamingService service, CancellationToken ct)
        {
            tcpClient = new TcpClient();
            string host = service.ServerUrl ?? "localhost";
            int port = service.Port > 0 ? service.Port : 8000;

            await tcpClient.ConnectAsync(host, port, ct);
            var netStream = tcpClient.GetStream();

            // Suporte a SSL/TLS se porta segura (443 ou 8443)
            if (port == 443 || port == 8443)
            {
                var sslStream = new SslStream(netStream, false, (sender, cert, chain, errors) => true);
                await sslStream.AuthenticateAsClientAsync(host);
                activeStream = sslStream;
            }
            else
            {
                activeStream = netStream;
            }

            string serverType = service.ServerType ?? "Icecast";
            if (serverType.Equals("Shoutcast", StringComparison.OrdinalIgnoreCase))
            {
                return await HandshakeShoutcastAsync(service, ct);
            }
            else
            {
                return await HandshakeIcecastAsync(service, ct);
            }
        }

        private async Task<bool> HandshakeIcecastAsync(StreamingService service, CancellationToken ct)
        {
            if (activeStream == null) return false;

            string mount = service.MountPoint ?? "/live";
            if (!mount.StartsWith("/")) mount = "/" + mount;

            string authUser = string.IsNullOrEmpty(service.Username) ? "source" : service.Username;
            string authPass = service.Password ?? "";
            string authHeader = Convert.ToBase64String(Encoding.ASCII.GetBytes($"{authUser}:{authPass}"));

            var sb = new StringBuilder();
            sb.Append($"SOURCE {mount} HTTP/1.0\r\n");
            sb.Append($"Authorization: Basic {authHeader}\r\n");
            sb.Append($"Content-Type: audio/mpeg\r\n");
            sb.Append($"ice-name: {service.StreamName ?? service.Name ?? "EldoRadio"}\r\n");
            sb.Append($"ice-description: {service.Description ?? "Broadcasted with EldoRadio"}\r\n");
            sb.Append($"ice-genre: {service.Genre ?? "Various"}\r\n");
            sb.Append($"ice-bitrate: {(service.Bitrate > 0 ? service.Bitrate : 128)}\r\n");
            sb.Append($"ice-public: 1\r\n");
            sb.Append("\r\n");

            byte[] headerBytes = Encoding.ASCII.GetBytes(sb.ToString());
            await activeStream.WriteAsync(headerBytes.AsMemory(0, headerBytes.Length), ct);

            byte[] responseBuffer = new byte[1024];
            int bytesRead = await activeStream.ReadAsync(responseBuffer.AsMemory(0, responseBuffer.Length), ct);
            string response = Encoding.ASCII.GetString(responseBuffer, 0, bytesRead);

            return response.Contains("200 OK") || response.Contains("200");
        }

        private async Task<bool> HandshakeShoutcastAsync(StreamingService service, CancellationToken ct)
        {
            if (activeStream == null) return false;

            string password = service.Password ?? "";
            byte[] passBytes = Encoding.ASCII.GetBytes(password + "\r\n");
            await activeStream.WriteAsync(passBytes.AsMemory(0, passBytes.Length), ct);

            byte[] responseBuffer = new byte[1024];
            int bytesRead = await activeStream.ReadAsync(responseBuffer.AsMemory(0, responseBuffer.Length), ct);
            string response = Encoding.ASCII.GetString(responseBuffer, 0, bytesRead);

            return response.Contains("OK2");
        }

        /// <summary>
        /// Reconexão resiliente usando recuo exponencial com Jitter aleatório.
        /// </summary>
        private async Task HandleReconnectAsync()
        {
            if (activeService == null || streamCts == null || streamCts.IsCancellationRequested) return;

            reconnectAttempts++;

            // Exponential backoff: base 2s, máx 30s + variação aleatória de 500ms a 2000ms
            int backoffSec = (int)Math.Min(30, 2 * Math.Pow(1.5, Math.Min(reconnectAttempts, 8)));
            int jitterMs = Random.Shared.Next(500, 2000);
            int totalDelayMs = (backoffSec * 1000) + jitterMs;

            SetStatus(StreamingStatus.Reconnecting, $"Reconectando em {totalDelayMs / 1000}s (Tentativa {reconnectAttempts})...");

            try
            {
                await Task.Delay(totalDelayMs, streamCts.Token);
                if (streamCts.IsCancellationRequested) return;

                LogService.Info($"Tentativa {reconnectAttempts} de reconexão de streaming ({activeService.Name})...");
                bool reconnected = await StartStreamingAsync(activeService);
                if (reconnected)
                {
                    reconnectAttempts = 0;
                }
            }
            catch { }
        }

        private void SetStatus(StreamingStatus newStatus, string? message = null)
        {
            status = newStatus;
            StatusChanged?.Invoke(this, new StreamingStatusChangedEventArgs(newStatus, message, activeService));
        }

        public void Dispose()
        {
            if (!isDisposed)
            {
                isDisposed = true;
                _ = StopStreamingAsync();
            }
        }
    }
}
