using System;
using System.Threading;
using System.Threading.Tasks;
using Eldoradio.Models;
using NAudio.Wave;
using NAudio.Wave.SampleProviders;

namespace Eldoradio.Services
{
    /// <summary>
    /// Gerencia a transição suave entre duas faixas de áudio (crossfade).
    /// Usa dois AudioFileReaders simultâneos com fade in/out gradual.
    /// </summary>
    public class CrossfadeManager : IDisposable
    {
        private int crossfadeDurationMs = 3000;
        private bool isEnabled = true;
        private bool isDisposed = false;

        /// <summary>Duração do crossfade em milissegundos.</summary>
        public int DurationMs
        {
            get => crossfadeDurationMs;
            set => crossfadeDurationMs = Math.Clamp(value, 0, 10000);
        }

        /// <summary>Duração do crossfade em segundos.</summary>
        public int DurationSeconds
        {
            get => crossfadeDurationMs / 1000;
            set => crossfadeDurationMs = Math.Clamp(value * 1000, 0, 10000);
        }

        /// <summary>Se o crossfade está habilitado.</summary>
        public bool IsEnabled
        {
            get => isEnabled;
            set => isEnabled = value;
        }

        /// <summary>
        /// Verifica se a posição atual está no ponto de iniciar o crossfade.
        /// </summary>
        /// <param name="currentPositionMs">Posição atual em milissegundos.</param>
        /// <param name="totalDurationMs">Duração total em milissegundos.</param>
        /// <returns>True se deve iniciar o crossfade.</returns>
        public bool ShouldStartCrossfade(long currentPositionMs, long totalDurationMs)
        {
            if (!isEnabled || crossfadeDurationMs <= 0) return false;
            if (totalDurationMs <= 0) return false;

            long remainingMs = totalDurationMs - currentPositionMs;
            return remainingMs > 0 && remainingMs <= crossfadeDurationMs;
        }

        /// <summary>
        /// Calcula o volume de fade out para a faixa atual.
        /// Retorna um valor entre 1.0 (volume total) e 0.0 (silêncio).
        /// </summary>
        public float CalculateFadeOutVolume(long currentPositionMs, long totalDurationMs)
        {
            if (!isEnabled || crossfadeDurationMs <= 0) return 1.0f;

            long remainingMs = totalDurationMs - currentPositionMs;
            if (remainingMs >= crossfadeDurationMs) return 1.0f;
            if (remainingMs <= 0) return 0.0f;

            return (float)remainingMs / crossfadeDurationMs;
        }

        /// <summary>
        /// Calcula o volume de fade in para a próxima faixa.
        /// Retorna um valor entre 0.0 (silêncio) e 1.0 (volume total).
        /// </summary>
        public float CalculateFadeInVolume(long elapsedMs)
        {
            if (!isEnabled || crossfadeDurationMs <= 0) return 1.0f;
            if (elapsedMs >= crossfadeDurationMs) return 1.0f;
            if (elapsedMs <= 0) return 0.0f;

            return (float)elapsedMs / crossfadeDurationMs;
        }

        /// <summary>
        /// Aplica fade out gradual a um WaveOut (reduz volume linearmente).
        /// Bloqueia até o fade completar.
        /// </summary>
        public async Task ApplyFadeOutAsync(WaveOutEvent waveOut, CancellationToken ct = default)
        {
            if (!isEnabled || crossfadeDurationMs <= 0) return;

            float startVolume = waveOut.Volume;
            int steps = 20; // 20 passos para suavidade
            int stepDelayMs = crossfadeDurationMs / steps;
            float volumeStep = startVolume / steps;

            for (int i = 0; i < steps && !ct.IsCancellationRequested; i++)
            {
                waveOut.Volume = Math.Max(0, startVolume - (volumeStep * (i + 1)));
                await Task.Delay(stepDelayMs, ct);
            }

            waveOut.Volume = 0;
        }

        /// <summary>
        /// Aplica fade in gradual a um WaveOut (aumenta volume linearmente).
        /// </summary>
        public async Task ApplyFadeInAsync(WaveOutEvent waveOut, float targetVolume = 1.0f, CancellationToken ct = default)
        {
            if (!isEnabled || crossfadeDurationMs <= 0)
            {
                waveOut.Volume = targetVolume;
                return;
            }

            waveOut.Volume = 0;
            int steps = 20;
            int stepDelayMs = crossfadeDurationMs / steps;
            float volumeStep = targetVolume / steps;

            for (int i = 0; i < steps && !ct.IsCancellationRequested; i++)
            {
                waveOut.Volume = Math.Min(targetVolume, volumeStep * (i + 1));
                await Task.Delay(stepDelayMs, ct);
            }

            waveOut.Volume = targetVolume;
        }

        public void Dispose()
        {
            if (!isDisposed)
            {
                isDisposed = true;
                GC.SuppressFinalize(this);
            }
        }
    }
}
