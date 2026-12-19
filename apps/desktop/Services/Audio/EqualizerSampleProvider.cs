using System;
using NAudio.Wave;
using Eldoradio.Services;

namespace Eldoradio.Services.Audio
{
    /// <summary>
    /// Fornecedor de amostras (ISampleProvider) que processa áudio através do equalizador gráfico de 10 bandas.
    /// </summary>
    public class EqualizerSampleProvider : ISampleProvider
    {
        private readonly ISampleProvider source;
        private readonly EqualizerManager equalizerManager;

        public EqualizerSampleProvider(ISampleProvider source, EqualizerManager equalizerManager)
        {
            this.source = source ?? throw new ArgumentNullException(nameof(source));
            this.equalizerManager = equalizerManager ?? throw new ArgumentNullException(nameof(equalizerManager));
        }

        public WaveFormat WaveFormat => source.WaveFormat;

        public int Read(float[] buffer, int offset, int count)
        {
            int samplesRead = source.Read(buffer, offset, count);
            if (samplesRead > 0 && equalizerManager.IsEnabled)
            {
                equalizerManager.ProcessSamples(buffer, offset, samplesRead);
            }
            return samplesRead;
        }
    }
}
