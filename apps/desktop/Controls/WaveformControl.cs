using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Threading.Tasks;
using System.Windows.Forms;
using Eldoradio.Helpers;
using NAudio.Wave;

namespace Eldoradio.Controls
{
    /// <summary>
    /// Controle customizado que renderiza a forma de onda (waveform) com estética moderna de estúdio broadcast.
    /// Exibe gradiente ciano-indigo, guias de áudio, reprodução iluminada e agulha playhead neon.
    /// </summary>
    public class WaveformControl : UserControl
    {
        private float[]? audioSamples;
        private Bitmap? waveformCache;
        private double currentPosition = 0;
        private double mediaDuration = 0;
        private bool isLoading = false;
        private string loadingText = "";

        // Cores Modernas de Broadcast
        private readonly Color waveformBgColor = Color.FromArgb(13, 18, 29);
        private readonly Color playheadColor = Color.FromArgb(0, 229, 255);
        private readonly Color playedOverlayColor = Color.FromArgb(30, 0, 229, 255);

        /// <summary>Disparado quando o usuário clica para mudar a posição.</summary>
        public event EventHandler<double>? PositionChanged;

        public WaveformControl()
        {
            this.SetStyle(
                ControlStyles.AllPaintingInWmPaint |
                ControlStyles.UserPaint |
                ControlStyles.DoubleBuffer |
                ControlStyles.ResizeRedraw |
                ControlStyles.OptimizedDoubleBuffer,
                true);

            this.BackColor = waveformBgColor;
            this.Height = 48;
            this.Dock = DockStyle.Fill;
            this.Cursor = Cursors.Hand;

            this.MouseClick += OnMouseClick;
            this.Resize += (s, e) => RegenerateCache();
        }

        // ===== PROPRIEDADES =====

        public double Position
        {
            get => currentPosition;
            set { currentPosition = value; Invalidate(); }
        }

        public double Duration
        {
            get => mediaDuration;
            set { mediaDuration = value; Invalidate(); }
        }

        // ===== CARREGAMENTO =====

        /// <summary>
        /// Carrega e renderiza a waveform de um arquivo de áudio.
        /// Operação assíncrona — não trava a UI.
        /// </summary>
        public async Task LoadFromFileAsync(string audioPath)
        {
            isLoading = true;
            loadingText = "Gerando gráfico de áudio...";
            Invalidate();

            try
            {
                audioSamples = await Task.Run(() => ExtractSamples(audioPath));
                RegenerateCache();
            }
            catch (Exception ex)
            {
                Services.LogService.Warning($"Falha ao carregar waveform: {ex.Message}");
                audioSamples = null;
                waveformCache = null;
            }
            finally
            {
                isLoading = false;
                Invalidate();
            }
        }

        /// <summary>
        /// Limpa a waveform atual.
        /// </summary>
        public void Clear()
        {
            audioSamples = null;
            waveformCache?.Dispose();
            waveformCache = null;
            currentPosition = 0;
            mediaDuration = 0;
            Invalidate();
        }

        // ===== EXTRAÇÃO DE AMOSTRAS =====

        private float[] ExtractSamples(string filePath)
        {
            try
            {
                using var reader = new AudioFileReader(filePath);
                mediaDuration = reader.TotalTime.TotalSeconds;

                // Resolução: máximo de 4000 pontos para performance e precisão visual
                int targetPoints = Math.Min(4000, (int)(mediaDuration * 12));
                if (targetPoints < 100) targetPoints = 100;

                long totalSamples = reader.Length / (reader.WaveFormat.BitsPerSample / 8);
                int channels = reader.WaveFormat.Channels;
                long monoSamples = totalSamples / channels;
                int samplesPerPoint = (int)Math.Max(1, monoSamples / targetPoints);

                float[] result = new float[targetPoints];
                float[] buffer = new float[samplesPerPoint * channels];
                int pointIndex = 0;

                while (pointIndex < targetPoints)
                {
                    int read = reader.Read(buffer, 0, buffer.Length);
                    if (read == 0) break;

                    float maxVal = 0;
                    for (int i = 0; i < read; i++)
                    {
                        float abs = Math.Abs(buffer[i]);
                        if (abs > maxVal) maxVal = abs;
                    }

                    result[pointIndex] = maxVal;
                    pointIndex++;
                }

                return result;
            }
            catch
            {
                return Array.Empty<float>();
            }
        }

        // ===== CACHE DE BITMAP COM GRADIENTE MODERNO =====

        private void RegenerateCache()
        {
            if (audioSamples == null || audioSamples.Length == 0 || this.Width <= 0 || this.Height <= 0)
            {
                waveformCache?.Dispose();
                waveformCache = null;
                return;
            }

            waveformCache?.Dispose();
            waveformCache = new Bitmap(this.Width, this.Height);

            using var g = Graphics.FromImage(waveformCache);
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.Clear(waveformBgColor);

            int width = this.Width;
            int height = this.Height;
            int midY = height / 2;

            // Linhas de grade e referência acústica de fundo
            using (var gridPen = new Pen(Color.FromArgb(22, 30, 48), 1))
            {
                g.DrawLine(gridPen, 0, midY - height / 4, width, midY - height / 4);
                g.DrawLine(gridPen, 0, midY + height / 4, width, midY + height / 4);
            }

            float samplesPerPixel = (float)audioSamples.Length / width;

            // Gradiente moderno de áudio: Ciano Neon (#00E5FF) no topo até Azul Real (#3B82F6) no centro
            Color topColor = Color.FromArgb(0, 229, 255);
            Color midColor = Color.FromArgb(59, 130, 246);
            Color botColor = Color.FromArgb(14, 165, 233);

            for (int x = 0; x < width; x++)
            {
                int sampleIndex = (int)(x * samplesPerPixel);
                if (sampleIndex >= audioSamples.Length) break;

                float amplitude = audioSamples[sampleIndex];
                int waveHeight = (int)(amplitude * midY * 0.92f);

                if (waveHeight <= 0) waveHeight = 1;

                // Barra superior (Ciano -> Azul)
                using (var gradBrush = new LinearGradientBrush(
                    new Point(x, midY - waveHeight),
                    new Point(x, midY + waveHeight),
                    topColor,
                    midColor))
                {
                    using var gradPen = new Pen(gradBrush, 1);
                    g.DrawLine(gradPen, x, midY - waveHeight, x, midY + waveHeight);
                }

                // Brilho nos picos mais altos
                if (waveHeight > midY * 0.7f)
                {
                    using var peakPen = new Pen(Color.FromArgb(180, Color.White), 1);
                    g.DrawLine(peakPen, x, midY - waveHeight, x, midY - waveHeight + 1);
                    g.DrawLine(peakPen, x, midY + waveHeight - 1, x, midY + waveHeight);
                }
            }

            // Linha central de silêncio
            using var centerPen = new Pen(Color.FromArgb(50, 80, 130), 1);
            g.DrawLine(centerPen, 0, midY, width, midY);

            // Borda externa sutil
            using var borderPen = new Pen(Color.FromArgb(28, 38, 60), 1);
            g.DrawRectangle(borderPen, 0, 0, width - 1, height - 1);

            Invalidate();
        }

        // ===== RENDERIZAÇÃO =====

        protected override void OnPaint(PaintEventArgs e)
        {
            base.OnPaint(e);
            Graphics g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;

            if (isLoading)
            {
                using var brush = new SolidBrush(ThemeHelper.ElectricCyan);
                var font = ThemeHelper.FontSmallBold; // fonte compartilhada: não descartar
                var size = g.MeasureString(loadingText, font);
                g.DrawString(loadingText, font, brush,
                    (this.Width - size.Width) / 2, (this.Height - size.Height) / 2);
                return;
            }

            if (waveformCache != null)
            {
                g.DrawImage(waveformCache, 0, 0);
            }
            else
            {
                // Placeholder moderno
                using var brush = new SolidBrush(Color.FromArgb(80, 105, 140));
                var font = ThemeHelper.FontSmall; // fonte compartilhada: não descartar
                string text = "Forma de onda não carregada";
                var size = g.MeasureString(text, font);
                g.DrawString(text, font, brush,
                    (this.Width - size.Width) / 2, (this.Height - size.Height) / 2);

                using var borderPen = new Pen(Color.FromArgb(24, 32, 50), 1);
                g.DrawRectangle(borderPen, 0, 0, Width - 1, Height - 1);
            }

            // Indicador de posição e progresso no ar
            if (mediaDuration > 0)
            {
                float posX = (float)(currentPosition / mediaDuration * this.Width);

                // Área reproduzida (overlay iluminado ciano translúcido)
                using (var playedBrush = new SolidBrush(playedOverlayColor))
                {
                    g.FillRectangle(playedBrush, 0, 0, posX, this.Height);
                }

                // Glow ambiente do Playhead (3px difuso)
                using (var glowPen = new Pen(Color.FromArgb(60, playheadColor), 4))
                {
                    g.DrawLine(glowPen, posX, 0, posX, this.Height);
                }

                // Agulha principal de reprodução (2px Ciano Neon)
                using (var posPen = new Pen(playheadColor, 2))
                {
                    g.DrawLine(posPen, posX, 0, posX, this.Height);
                }

                // Pinos luminosos na parte superior e inferior
                using (var pinBrush = new SolidBrush(Color.White))
                {
                    g.FillRectangle(pinBrush, posX - 2, 0, 4, 3);
                    g.FillRectangle(pinBrush, posX - 2, Height - 3, 4, 3);
                }
            }
        }

        // ===== INTERAÇÃO =====

        private void OnMouseClick(object? sender, MouseEventArgs e)
        {
            if (e.Button == MouseButtons.Left && mediaDuration > 0)
            {
                double newPosition = (e.X / (double)this.Width) * mediaDuration;
                newPosition = Math.Clamp(newPosition, 0, mediaDuration);
                currentPosition = newPosition;
                PositionChanged?.Invoke(this, newPosition);
                Invalidate();
            }
        }

        // ===== CLEANUP =====

        protected override void Dispose(bool disposing)
        {
            if (disposing)
            {
                waveformCache?.Dispose();
            }
            base.Dispose(disposing);
        }
    }
}
