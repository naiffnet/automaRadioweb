using System;
using System.Collections.Generic;
using System.Drawing;
using System.Windows.Forms;
using Eldoradio.Models;

namespace Eldoradio.Services
{
    public class TimelineManager
    {
        private List<MediaMarker> markers = new List<MediaMarker>();
        private double mediaDuration = 0;
        private double currentPosition = 0;
        private Panel timelinePanel;
        private bool showWaveform = true;
        private Bitmap? waveformImage = null;
        private int zoomLevel = 1; // 1x zoom por padrão
        private bool isDragging = false;
        
        public event EventHandler<double>? PositionChanged;
        public event EventHandler<MediaMarker>? MarkerReached;
        
        public TimelineManager(Panel timelinePanel)
        {
            this.timelinePanel = timelinePanel;
            InitializeTimeline();
        }
        
        private void InitializeTimeline()
        {
            // Configura o painel da timeline
            timelinePanel.Paint += TimelinePanel_Paint;
            timelinePanel.MouseDown += TimelinePanel_MouseDown;
            timelinePanel.MouseMove += TimelinePanel_MouseMove;
            timelinePanel.MouseUp += TimelinePanel_MouseUp;
        }
        
        public void SetMediaDuration(double duration)
        {
            mediaDuration = duration;
            timelinePanel.Invalidate();
        }
        
        public void UpdatePosition(double position)
        {
            currentPosition = position;
            CheckMarkers(position);
            timelinePanel.Invalidate();
        }
        
        public void AddMarker(MediaMarker marker)
        {
            markers.Add(marker);
            timelinePanel.Invalidate();
        }
        
        public void RemoveMarker(Guid markerId)
        {
            markers.RemoveAll(m => m.Id == markerId);
            timelinePanel.Invalidate();
        }
        
        public List<MediaMarker> GetMarkers()
        {
            return new List<MediaMarker>(markers);
        }
        
        public void SetWaveform(Bitmap waveformImage)
        {
            this.waveformImage = waveformImage;
            timelinePanel.Invalidate();
        }
        
        public void SetZoomLevel(int level)
        {
            if (level >= 1 && level <= 10) // Limita o zoom entre 1x e 10x
            {
                zoomLevel = level;
                timelinePanel.Invalidate();
            }
        }
        
        public void ToggleWaveform(bool show)
        {
            showWaveform = show;
            timelinePanel.Invalidate();
        }
        
        private void CheckMarkers(double position)
        {
            // Verifica se algum marcador foi atingido (com tolerância de 0.1 segundo)
            foreach (var marker in markers)
            {
                if (marker.IsEnabled && Math.Abs(position - marker.Position) < 0.1)
                {
                    MarkerReached?.Invoke(this, marker);
                }
            }
        }
        
        private void TimelinePanel_Paint(object? sender, PaintEventArgs e)
        {
            Graphics g = e.Graphics;
            int width = timelinePanel.Width;
            int height = timelinePanel.Height;
            
            // Desenha o fundo da timeline
            g.FillRectangle(new SolidBrush(Color.FromArgb(18, 18, 18)), 0, 0, width, height);
            
            // Desenha a forma de onda se disponível e habilitada
            if (showWaveform && waveformImage != null)
            {
                // Calcula a largura da forma de onda com base no zoom
                int waveformWidth = (int)(width * zoomLevel);
                int offsetX = (int)(-(currentPosition / mediaDuration) * (waveformWidth - width));
                offsetX = Math.Min(0, Math.Max(-(waveformWidth - width), offsetX));
                
                g.DrawImage(waveformImage, offsetX, 0, waveformWidth, height);
            }
            
            // Desenha a linha de tempo
            g.DrawLine(new Pen(Color.FromArgb(40, 40, 40), 2), 0, height / 2, width, height / 2);
            
            // Desenha marcadores de tempo (a cada segundo ou conforme o zoom)
            int timeStep = Math.Max(1, 10 / zoomLevel); // Ajusta a densidade dos marcadores conforme o zoom
            Pen timeMarkerPen = new Pen(Color.FromArgb(60, 60, 60), 1);
            Font timeFont = new Font("Segoe UI", 7);
            Brush timeBrush = new SolidBrush(Color.FromArgb(150, 150, 150));
            
            for (int i = 0; i <= mediaDuration; i += timeStep)
            {
                float x = (float)(i / mediaDuration * width);
                g.DrawLine(timeMarkerPen, x, height / 2 - 5, x, height / 2 + 5);
                
                // Formata o tempo (MM:SS)
                TimeSpan time = TimeSpan.FromSeconds(i);
                string timeText = time.Minutes.ToString("00") + ":" + time.Seconds.ToString("00");
                g.DrawString(timeText, timeFont, timeBrush, x - 10, height / 2 + 7);
            }
            
            // Desenha os marcadores
            foreach (var marker in markers)
            {
                if (!marker.IsEnabled) continue;
                
                float x = (float)(marker.Position / mediaDuration * width);
                Color markerColor = ColorTranslator.FromHtml(marker.Color);
                
                // Desenha o triângulo do marcador
                Point[] trianglePoints = new Point[]
                {
                    new Point((int)x, 0),
                    new Point((int)x - 5, 10),
                    new Point((int)x + 5, 10)
                };
                
                g.FillPolygon(new SolidBrush(markerColor), trianglePoints);
                
                // Desenha o nome do marcador se houver espaço
                if (!string.IsNullOrEmpty(marker.Name))
                {
                    g.DrawString(marker.Name, new Font("Segoe UI", 8), new SolidBrush(markerColor), x + 7, 2);
                }
            }
            
            // Desenha o indicador de posição atual
            float posX = (float)(currentPosition / mediaDuration * width);
            g.DrawLine(new Pen(Color.FromArgb(29, 185, 84), 2), posX, 0, posX, height);
            
            // Desenha o tempo atual
            TimeSpan currentTime = TimeSpan.FromSeconds(currentPosition);
            string currentTimeText = currentTime.Minutes.ToString("00") + ":" + currentTime.Seconds.ToString("00");
            g.DrawString(currentTimeText, new Font("Segoe UI", 9, FontStyle.Bold), 
                new SolidBrush(Color.FromArgb(29, 185, 84)), posX + 5, height - 20);
        }
        
        private void TimelinePanel_MouseDown(object? sender, MouseEventArgs e)
        {
            isDragging = true;
            UpdatePositionFromMouse(e.X);
        }
        
        private void TimelinePanel_MouseMove(object? sender, MouseEventArgs e)
        {
            if (isDragging)
            {
                UpdatePositionFromMouse(e.X);
            }
        }
        
        private void TimelinePanel_MouseUp(object? sender, MouseEventArgs e)
        {
            isDragging = false;
        }
        
        private void UpdatePositionFromMouse(int x)
        {
            double newPosition = (x / (double)timelinePanel.Width) * mediaDuration;
            newPosition = Math.Max(0, Math.Min(mediaDuration, newPosition));
            currentPosition = newPosition;
            PositionChanged?.Invoke(this, newPosition);
        }
        
        // Método para gerar uma imagem de forma de onda a partir de dados de áudio
        public Bitmap GenerateWaveformImage(float[] audioData, int width, int height)
        {
            Bitmap bmp = new Bitmap(width, height);
            using (Graphics g = Graphics.FromImage(bmp))
            {
                g.Clear(Color.FromArgb(24, 24, 24));
                
                if (audioData.Length == 0) return bmp;
                
                // Calcula quantos samples por pixel
                int samplesPerPixel = audioData.Length / width;
                if (samplesPerPixel < 1) samplesPerPixel = 1;
                
                // Desenha a forma de onda
                Pen waveformPen = new Pen(Color.FromArgb(29, 185, 84), 1);
                int midHeight = height / 2;
                
                for (int x = 0; x < width; x++)
                {
                    int startSample = x * samplesPerPixel;
                    int endSample = startSample + samplesPerPixel;
                    if (endSample > audioData.Length) endSample = audioData.Length;
                    
                    float max = 0;
                    for (int i = startSample; i < endSample; i++)
                    {
                        float abs = Math.Abs(audioData[i]);
                        if (abs > max) max = abs;
                    }
                    
                    // Escala a amplitude para a altura do controle
                    int waveHeight = (int)(max * midHeight);
                    g.DrawLine(waveformPen, x, midHeight - waveHeight, x, midHeight + waveHeight);
                }
            }
            
            return bmp;
        }
    }
}