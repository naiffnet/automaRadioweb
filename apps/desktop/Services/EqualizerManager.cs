using System;
using System.Collections.Generic;
using NAudio.Dsp;
using NAudio.Wave;

namespace Eldoradio.Services
{
    public class EqualizerManager
    {
        private readonly EqualizerBand[] bands;
        private BiQuadFilter[,] filters;
        private float sampleRate;
        private int channels;
        private bool isEnabled = true;
        
        // Preset padrão de equalização
        public enum EqualizerPreset
        {
            Flat,
            Classical,
            Dance,
            Jazz,
            Pop,
            Rock,
            Voice
        }
        
        public EqualizerManager(float sampleRate = 44100, int channels = 2)
        {
            this.sampleRate = sampleRate;
            this.channels = channels;
            
            // Define as bandas de frequência padrão do equalizador
            bands = new EqualizerBand[]
            {
                new EqualizerBand { Frequency = 31, Gain = 0, Bandwidth = 1.0f },
                new EqualizerBand { Frequency = 62, Gain = 0, Bandwidth = 1.0f },
                new EqualizerBand { Frequency = 125, Gain = 0, Bandwidth = 1.0f },
                new EqualizerBand { Frequency = 250, Gain = 0, Bandwidth = 1.0f },
                new EqualizerBand { Frequency = 500, Gain = 0, Bandwidth = 1.0f },
                new EqualizerBand { Frequency = 1000, Gain = 0, Bandwidth = 1.0f },
                new EqualizerBand { Frequency = 2000, Gain = 0, Bandwidth = 1.0f },
                new EqualizerBand { Frequency = 4000, Gain = 0, Bandwidth = 1.0f },
                new EqualizerBand { Frequency = 8000, Gain = 0, Bandwidth = 1.0f },
                new EqualizerBand { Frequency = 16000, Gain = 0, Bandwidth = 1.0f }
            };
            
            // Inicializa os filtros para cada banda e canal
            filters = new BiQuadFilter[bands.Length, channels];
            UpdateFilters();
        }
        
        public bool IsEnabled
        {
            get { return isEnabled; }
            set { isEnabled = value; }
        }
        
        public void SetSampleRate(float sampleRate)
        {
            this.sampleRate = sampleRate;
            UpdateFilters();
        }
        
        public void SetChannels(int channels)
        {
            this.channels = channels;
            filters = new BiQuadFilter[bands.Length, channels];
            UpdateFilters();
        }
        
        public EqualizerBand[] Bands
        {
            get { return bands; }
        }
        
        public void SetBandGain(int bandIndex, float gain)
        {
            if (bandIndex < 0 || bandIndex >= bands.Length)
                throw new ArgumentOutOfRangeException(nameof(bandIndex));
                
            bands[bandIndex].Gain = gain;
            UpdateFilters(bandIndex);
        }
        
        public void ApplyPreset(EqualizerPreset preset)
        {
            switch (preset)
            {
                case EqualizerPreset.Flat:
                    foreach (var band in bands)
                        band.Gain = 0.0f;
                    break;
                case EqualizerPreset.Classical:
                    SetPresetValues(new float[] { 0, 0, 0, 0, 0, 0, -3, -3, -3, -4 });
                    break;
                case EqualizerPreset.Dance:
                    SetPresetValues(new float[] { 4, 0, 2, 3, 3, 2, 0, 0, 0, 0 });
                    break;
                case EqualizerPreset.Jazz:
                    SetPresetValues(new float[] { 0, 0, 0, 2, 4, 3, 2, 1, 1, 0 });
                    break;
                case EqualizerPreset.Pop:
                    SetPresetValues(new float[] { -2, -1, 0, 2, 4, 4, 2, 0, -1, -2 });
                    break;
                case EqualizerPreset.Rock:
                    SetPresetValues(new float[] { 4, 3, 1, -1, -2, 0, 2, 3, 4, 3 });
                    break;
                case EqualizerPreset.Voice:
                    SetPresetValues(new float[] { -4, -2, 0, 2, 4, 3, 1, 0, 0, -2 });
                    break;
            }
            
            UpdateFilters();
        }
        
        private void SetPresetValues(float[] values)
        {
            if (values.Length != bands.Length)
                throw new ArgumentException("O número de valores deve corresponder ao número de bandas");
                
            for (int i = 0; i < bands.Length; i++)
            {
                bands[i].Gain = values[i];
            }
        }
        
        private void UpdateFilters(int? singleBand = null)
        {
            int start = singleBand ?? 0;
            int end = singleBand ?? bands.Length - 1;
            
            for (int bandIndex = start; bandIndex <= end; bandIndex++)
            {
                for (int channel = 0; channel < channels; channel++)
                {
                    filters[bandIndex, channel] = BiQuadFilter.PeakingEQ(sampleRate, bands[bandIndex].Frequency, bands[bandIndex].Bandwidth, bands[bandIndex].Gain);
                }
            }
        }
        
        public void ProcessSamples(float[] samples, int offset, int count)
        {
            if (!isEnabled)
                return;
                
            for (int n = 0; n < count; n++)
            {
                int sampleIndex = n + offset;
                int channelIndex = n % channels;
                
                float sample = samples[sampleIndex];
                
                // Aplica cada filtro de banda ao sample
                for (int band = 0; band < bands.Length; band++)
                {
                    if (Math.Abs(bands[band].Gain) > 0.01f)
                    {
                        sample = filters[band, channelIndex].Transform(sample);
                    }
                }
                
                samples[sampleIndex] = sample;
            }
        }
    }
    
    public class EqualizerBand
    {
        public float Frequency { get; set; }
        public float Gain { get; set; }
        public float Bandwidth { get; set; }
    }
}