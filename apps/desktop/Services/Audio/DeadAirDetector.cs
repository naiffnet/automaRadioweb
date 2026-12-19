using System;
using System.IO;
using System.Threading;
using System.Threading.Tasks;

namespace Eldoradio.Services.Audio
{
    /// <summary>
    /// Monitor de Silêncio no Ar ("Dead Air Watchdog").
    /// Garante que a rádio nunca fique muda. Se o nível de áudio cair abaixo do limiar
    /// por tempo excessivo durante a reprodução, aciona failover e notificações de emergência.
    /// </summary>
    public class DeadAirDetector : IDisposable
    {
        private readonly System.Threading.Timer monitorTimer;
        private readonly Func<bool> isPlayingCheck;
        private readonly Func<float> getCurrentLevelCheck;
        private readonly Action? onFailoverAction;

        private float silenceThreshold = 0.001f; // ~ -60 dB
        private int silenceTimeoutSeconds = 8;
        private int consecutiveSilentSeconds = 0;
        private bool isAlarmTriggered = false;
        private bool isEnabled = true;
        private bool isDisposed = false;

        // ===== EVENTOS =====

        /// <summary>Disparado quando silêncio prolongado é detectado no ar.</summary>
        public event EventHandler<DeadAirEventArgs>? DeadAirDetected;

        /// <summary>Disparado quando o áudio retorna ao nível normal.</summary>
        public event EventHandler? AudioRecovered;

        // ===== PROPRIEDADES =====

        public bool IsEnabled
        {
            get => isEnabled;
            set
            {
                isEnabled = value;
                if (!value) ResetState();
            }
        }

        public int SilenceTimeoutSeconds
        {
            get => silenceTimeoutSeconds;
            set => silenceTimeoutSeconds = Math.Max(2, value);
        }

        public float SilenceThreshold
        {
            get => silenceThreshold;
            set => silenceThreshold = Math.Clamp(value, 0.0001f, 0.1f);
        }

        public int ConsecutiveSilentSeconds => consecutiveSilentSeconds;

        /// <summary>
        /// Construtor do Watchdog de Silêncio.
        /// </summary>
        /// <param name="isPlaying">Delegate que retorna se o player deveria estar emitindo som.</param>
        /// <param name="getCurrentLevel">Delegate que retorna o nível de amplitude atual (0.0 a 1.0).</param>
        /// <param name="onFailover">Ação a disparar em caso de emergência (ex: tocar vinheta de contingência).</param>
        public DeadAirDetector(Func<bool> isPlaying, Func<float> getCurrentLevel, Action? onFailover = null)
        {
            this.isPlayingCheck = isPlaying ?? (() => false);
            this.getCurrentLevelCheck = getCurrentLevel ?? (() => 0f);
            this.onFailoverAction = onFailover;

            // Timer de verificação a cada 1 segundo
            monitorTimer = new System.Threading.Timer(CheckAudioLevel, null, 1000, 1000);
        }

        private void CheckAudioLevel(object? state)
        {
            if (!isEnabled || isDisposed) return;

            try
            {
                bool isPlaying = isPlayingCheck();
                float level = getCurrentLevelCheck();

                if (isPlaying)
                {
                    if (level <= silenceThreshold)
                    {
                        consecutiveSilentSeconds++;

                        if (consecutiveSilentSeconds >= silenceTimeoutSeconds && !isAlarmTriggered)
                        {
                            isAlarmTriggered = true;
                            LogService.Warning($"[DEAD AIR ALERTA] Silêncio contínuo detectado há {consecutiveSilentSeconds} segundos!");
                            
                            DeadAirDetected?.Invoke(this, new DeadAirEventArgs(consecutiveSilentSeconds));
                            onFailoverAction?.Invoke();
                        }
                    }
                    else
                    {
                        // Áudio presente
                        if (isAlarmTriggered)
                        {
                            isAlarmTriggered = false;
                            LogService.Info($"[DEAD AIR RECUPERADO] Sinal de áudio restaurado após {consecutiveSilentSeconds}s.");
                            AudioRecovered?.Invoke(this, EventArgs.Empty);
                        }
                        consecutiveSilentSeconds = 0;
                    }
                }
                else
                {
                    // Player parado deliberadamente
                    ResetState();
                }
            }
            catch (Exception ex)
            {
                LogService.Error("Erro no monitor de Dead Air", ex);
            }
        }

        private void ResetState()
        {
            consecutiveSilentSeconds = 0;
            isAlarmTriggered = false;
        }

        public void Dispose()
        {
            if (!isDisposed)
            {
                isDisposed = true;
                monitorTimer.Dispose();
            }
        }
    }

    public class DeadAirEventArgs : EventArgs
    {
        public int SilentSeconds { get; }
        public DateTime Timestamp { get; } = DateTime.Now;

        public DeadAirEventArgs(int seconds)
        {
            SilentSeconds = seconds;
        }
    }
}
