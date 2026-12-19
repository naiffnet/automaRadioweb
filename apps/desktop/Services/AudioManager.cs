using System;
using System.IO;
using System.Threading.Tasks;
using NAudio.Wave;
using NAudio.Wave.SampleProviders;
using Eldoradio.Services.Audio;
using Eldoradio.Services.Interfaces;

namespace Eldoradio.Services
{
    /// <summary>
    /// Motor de Áudio profissional do EldoRadio baseado no NAudio.
    /// Utiliza WaveOutEvent desacoplado de janelas, com equalizador de 10 bandas
    /// e monitoramento de pico estéreo (L/R) em tempo real.
    /// </summary>
    public class AudioManager : IAudioEngine
    {
        private IWavePlayer? wavePlayer;
        private AudioFileReader? audioFileReader;
        private WaveStream? currentWaveStream;
        private string currentAudioPath = string.Empty;
        private bool isDisposed = false;
        private EqualizerManager? equalizerManager;
        private bool isManualStop = false;
        private float masterVolume = 0.8f;
        private float latestPeakLeft = 0f;
        private float latestPeakRight = 0f;

        /// <summary>Disparado quando a faixa atual termina de tocar naturalmente.</summary>
        public event EventHandler? PlaybackFinished;

        /// <summary>Disparado quando a reprodução para (manual ou ao término).</summary>
        public event EventHandler<StoppedEventArgs>? PlaybackStopped;

        /// <summary>Estado atual da reprodução (Playing, Paused, Stopped).</summary>
        public PlaybackState PlaybackState => wavePlayer?.PlaybackState ?? PlaybackState.Stopped;

        /// <summary>Caminho do arquivo de áudio carregado.</summary>
        public string CurrentAudioPath => currentAudioPath;

        /// <summary>Leitor de áudio atual.</summary>
        public AudioFileReader? AudioFileReader => audioFileReader;

        /// <summary>Pico atual no canal esquerdo (0.0 a 1.0).</summary>
        public float PeakLeft => IsPlaying ? latestPeakLeft : 0f;

        /// <summary>Pico atual no canal direito (0.0 a 1.0).</summary>
        public float PeakRight => IsPlaying ? latestPeakRight : 0f;

        public AudioManager()
        {
            currentAudioPath = string.Empty;
            equalizerManager = new EqualizerManager();
        }

        private void OnWavePlayerPlaybackStopped(object? sender, StoppedEventArgs e)
        {
            PlaybackStopped?.Invoke(this, e);

            if (!isManualStop && currentWaveStream != null)
            {
                // Se a reprodução parou perto do fim da música, dispara PlaybackFinished
                if (currentWaveStream.CurrentTime >= currentWaveStream.TotalTime - TimeSpan.FromMilliseconds(500))
                {
                    LogService.Info($"Mídia concluída naturalmente: {Path.GetFileName(currentAudioPath)}");
                    PlaybackFinished?.Invoke(this, EventArgs.Empty);
                }
            }
            isManualStop = false;
        }

        public void LoadAudio(string filePath)
        {
            Stop();

            CleanupCurrentPlayer();

            if (!File.Exists(filePath))
            {
                throw new FileNotFoundException("O arquivo de áudio não foi encontrado.", filePath);
            }

            try
            {
                currentAudioPath = filePath;
                ISampleProvider sampleProvider;

                try
                {
                    audioFileReader = new AudioFileReader(filePath);
                    currentWaveStream = audioFileReader;
                    sampleProvider = audioFileReader;
                }
                catch (Exception ex)
                {
                    LogService.Warning($"AudioFileReader falhou para {filePath} ({ex.Message}), tentando MediaFoundationReader...");
                    var mfReader = new MediaFoundationReader(filePath);
                    currentWaveStream = mfReader;
                    sampleProvider = mfReader.ToSampleProvider();
                }

                // Configura o equalizador com a taxa de amostragem e canais do arquivo
                if (equalizerManager != null)
                {
                    equalizerManager.SetSampleRate(sampleProvider.WaveFormat.SampleRate);
                    equalizerManager.SetChannels(sampleProvider.WaveFormat.Channels);
                    sampleProvider = new EqualizerSampleProvider(sampleProvider, equalizerManager);
                }

                // MeteringSampleProvider para medição real de VU Stereo L / R
                var metering = new MeteringSampleProvider(sampleProvider, samplesPerNotification: 800);
                metering.StreamVolume += (s, args) =>
                {
                    if (args.MaxSampleValues != null && args.MaxSampleValues.Length > 0)
                    {
                        latestPeakLeft = Math.Clamp(args.MaxSampleValues[0], 0f, 1f);
                        latestPeakRight = args.MaxSampleValues.Length > 1
                            ? Math.Clamp(args.MaxSampleValues[1], 0f, 1f)
                            : latestPeakLeft;
                    }
                };

                // Inicializa o WaveOutEvent com latência baixa e estável (100ms)
                var player = new WaveOutEvent
                {
                    DesiredLatency = 100,
                    NumberOfBuffers = 3
                };
                player.PlaybackStopped += OnWavePlayerPlaybackStopped;
                player.Init(metering);
                wavePlayer = player;

                SetMasterVolume(masterVolume);

                LogService.Info($"Áudio carregado com sucesso: {Path.GetFileName(filePath)} | Duração: {currentWaveStream.TotalTime:mm\\:ss}");
            }
            catch (Exception ex)
            {
                LogService.Error($"Falha crítica ao carregar áudio: {filePath}", ex);
                CleanupCurrentPlayer();
                throw;
            }
        }

        public void Play()
        {
            if (wavePlayer != null && currentWaveStream != null)
            {
                isManualStop = false;
                wavePlayer.Play();
                LogService.Info($"Reprodução iniciada: {Path.GetFileName(currentAudioPath)}");
            }
            else
            {
                LogService.Warning("Tentativa de iniciar reprodução sem mídia carregada.");
            }
        }

        public void Pause()
        {
            if (wavePlayer != null)
            {
                try
                {
                    wavePlayer.Pause();
                    latestPeakLeft = 0f;
                    latestPeakRight = 0f;
                    LogService.Info($"Reprodução pausada: {Path.GetFileName(currentAudioPath)}");
                }
                catch (Exception ex)
                {
                    LogService.Warning($"Erro ao pausar: {ex.Message}");
                }
            }
        }

        public void Stop()
        {
            isManualStop = true;
            try
            {
                wavePlayer?.Stop();
            }
            catch { }

            if (currentWaveStream != null)
            {
                try
                {
                    currentWaveStream.Position = 0;
                }
                catch { }
            }

            latestPeakLeft = 0f;
            latestPeakRight = 0f;
        }

        /// <summary>Indica se o áudio está tocando ativamente.</summary>
        public bool IsPlaying => wavePlayer?.PlaybackState == PlaybackState.Playing;

        /// <summary>
        /// Retorna o nível de amplitude/pico atual do áudio (0.0 a 1.0) para uso pelo DeadAirDetector e VU Meter.
        /// </summary>
        public float GetPeakLevel()
        {
            if (!IsPlaying) return 0f;
            return Math.Max(latestPeakLeft, latestPeakRight);
        }

        /// <summary>
        /// Retorna os níveis estéreo medidos em tempo real para os canais Esquerdo e Direito.
        /// </summary>
        public void GetStereoPeakLevels(out float left, out float right)
        {
            if (!IsPlaying)
            {
                left = 0f;
                right = 0f;
            }
            else
            {
                left = latestPeakLeft;
                right = latestPeakRight;
            }
        }

        public void SetMasterVolume(float volume)
        {
            masterVolume = Math.Clamp(volume, 0f, 1f);
            if (audioFileReader != null)
            {
                audioFileReader.Volume = masterVolume;
            }
            if (wavePlayer is WaveOutEvent waveOut)
            {
                waveOut.Volume = masterVolume;
            }
        }

        public double GetPosition()
        {
            if (currentWaveStream != null)
            {
                return currentWaveStream.CurrentTime.TotalSeconds;
            }
            return 0;
        }

        public void SetPosition(double positionPercent)
        {
            if (currentWaveStream != null)
            {
                double totalSeconds = currentWaveStream.TotalTime.TotalSeconds;
                double newPosition = totalSeconds * Math.Clamp(positionPercent, 0, 1);
                currentWaveStream.CurrentTime = TimeSpan.FromSeconds(newPosition);
            }
        }

        public double GetDuration()
        {
            if (currentWaveStream != null)
            {
                return currentWaveStream.TotalTime.TotalSeconds;
            }
            return 0;
        }

        public EqualizerBand[]? GetEqualizerBands()
        {
            return equalizerManager?.Bands;
        }

        public void SetBandGain(int bandIndex, float gain)
        {
            equalizerManager?.SetBandGain(bandIndex, gain);
        }

        public void SetEqualizerBandGain(int bandIndex, float gain)
        {
            SetBandGain(bandIndex, gain);
        }

        public void ApplyEqualizerPreset(EqualizerManager.EqualizerPreset preset)
        {
            equalizerManager?.ApplyPreset(preset);
        }

        public void EnableEqualizer(bool enable)
        {
            if (equalizerManager != null)
            {
                equalizerManager.IsEnabled = enable;
            }
        }

        private void CleanupCurrentPlayer()
        {
            try
            {
                if (wavePlayer != null)
                {
                    wavePlayer.PlaybackStopped -= OnWavePlayerPlaybackStopped;
                    wavePlayer.Stop();
                    wavePlayer.Dispose();
                    wavePlayer = null;
                }
            }
            catch (Exception ex)
            {
                LogService.Warning($"Erro ao liberar wavePlayer: {ex.Message}");
            }

            try
            {
                audioFileReader?.Dispose();
                audioFileReader = null;
            }
            catch (Exception ex)
            {
                LogService.Warning($"Erro ao liberar audioFileReader: {ex.Message}");
            }

            try
            {
                currentWaveStream?.Dispose();
                currentWaveStream = null;
            }
            catch (Exception ex)
            {
                LogService.Warning($"Erro ao liberar currentWaveStream: {ex.Message}");
            }
        }

        public void Dispose()
        {
            Dispose(true);
            GC.SuppressFinalize(this);
        }

        protected virtual void Dispose(bool disposing)
        {
            if (!isDisposed)
            {
                if (disposing)
                {
                    CleanupCurrentPlayer();
                }

                isDisposed = true;
            }
        }

        ~AudioManager()
        {
            Dispose(false);
        }
    }
}