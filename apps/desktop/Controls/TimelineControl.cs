using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Windows.Forms;
using Eldoradio.Helpers;
using Eldoradio.Models;
using Eldoradio.Models.Enums;

namespace Eldoradio.Controls
{
    /// <summary>
    /// Controle customizado de timeline com marcadores, indicador de posição,
    /// marcas de tempo e suporte a zoom e interação por mouse.
    /// </summary>
    public class TimelineControl : UserControl
    {
        private List<MediaMarker> markers = new();
        private double mediaDuration = 0;
        private double currentPosition = 0;
        private int zoomLevel = 1;
        private bool isDragging = false;
        private int hoveredMarkerIndex = -1;

        // Pens e brushes (cache para performance)
        private readonly Pen positionPen;
        private readonly Pen timeMarkerPen;
        private readonly Pen centerLinePen;
        private readonly SolidBrush bgBrush;
        private readonly SolidBrush timeBrush;

        /// <summary>Disparado quando o usuário clica/arrasta para mudar a posição.</summary>
        public event EventHandler<double>? PositionChanged;

        /// <summary>Disparado quando o usuário dá double-click em um marcador.</summary>
        public event EventHandler<MediaMarker>? MarkerDoubleClicked;

        /// <summary>Disparado quando um marcador é atingido durante reprodução.</summary>
        public event EventHandler<MediaMarker>? MarkerReached;

        public TimelineControl()
        {
            // Habilita double buffering para evitar flicker
            this.SetStyle(
                ControlStyles.AllPaintingInWmPaint |
                ControlStyles.UserPaint |
                ControlStyles.DoubleBuffer |
                ControlStyles.ResizeRedraw |
                ControlStyles.OptimizedDoubleBuffer,
                true);

            this.BackColor = ThemeHelper.Background;
            this.Height = 80;
            this.Dock = DockStyle.Fill;
            this.Cursor = Cursors.Hand;

            // Inicializa recursos gráficos
            positionPen = new Pen(ThemeHelper.AccentGreen, 2);
            timeMarkerPen = new Pen(ThemeHelper.BorderLight, 1);
            centerLinePen = new Pen(ThemeHelper.Border, 1);
            bgBrush = new SolidBrush(ThemeHelper.Background);
            timeBrush = new SolidBrush(ThemeHelper.TextMuted);

            // Eventos de mouse
            this.MouseDown += OnMouseDown;
            this.MouseMove += OnMouseMove;
            this.MouseUp += OnMouseUp;
            this.MouseDoubleClick += OnMouseDoubleClick;
            this.MouseWheel += OnMouseWheel;
        }

        // ===== PROPRIEDADES PÚBLICAS =====

        /// <summary>Duração total da mídia em segundos.</summary>
        public double Duration
        {
            get => mediaDuration;
            set { mediaDuration = value; Invalidate(); }
        }

        /// <summary>Posição atual de reprodução em segundos.</summary>
        public double Position
        {
            get => currentPosition;
            set
            {
                double oldPosition = currentPosition;
                currentPosition = value;
                CheckMarkers(oldPosition, currentPosition);
                Invalidate();
            }
        }

        /// <summary>Nível de zoom (1x–10x).</summary>
        public int ZoomLevel
        {
            get => zoomLevel;
            set
            {
                zoomLevel = Math.Clamp(value, 1, 10);
                Invalidate();
            }
        }

        // ===== MÉTODOS PÚBLICOS =====

        public void SetMarkers(List<MediaMarker> newMarkers)
        {
            markers = new List<MediaMarker>(newMarkers);
            Invalidate();
        }

        public void AddMarker(MediaMarker marker)
        {
            markers.Add(marker);
            Invalidate();
        }

        public void RemoveMarker(Guid markerId)
        {
            markers.RemoveAll(m => m.Id == markerId);
            Invalidate();
        }

        public List<MediaMarker> GetMarkers() => new(markers);

        // ===== RENDERIZAÇÃO =====

        protected override void OnPaint(PaintEventArgs e)
        {
            base.OnPaint(e);
            Graphics g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;

            int width = this.Width;
            int height = this.Height;

            if (mediaDuration <= 0) return;

            // Fundo
            g.FillRectangle(bgBrush, 0, 0, width, height);

            // Linha central
            int midY = height / 2;
            g.DrawLine(centerLinePen, 0, midY, width, midY);

            // Marcas de tempo
            DrawTimeMarks(g, width, height, midY);

            // Marcadores
            DrawMarkers(g, width, height);

            // Indicador de posição atual
            DrawPositionIndicator(g, width, height);
        }

        private void DrawTimeMarks(Graphics g, int width, int height, int midY)
        {
            int timeStep = Math.Max(1, (int)(10.0 / zoomLevel));
            if (mediaDuration < 60) timeStep = Math.Max(1, timeStep);
            else if (mediaDuration < 600) timeStep = Math.Max(5, timeStep * 5);
            else timeStep = Math.Max(30, timeStep * 30);

            for (double t = 0; t <= mediaDuration; t += timeStep)
            {
                float x = (float)(t / mediaDuration * width);

                // Linha vertical
                g.DrawLine(timeMarkerPen, x, midY - 8, x, midY + 8);

                // Texto de tempo
                string timeText = TimeFormatter.FormatCompact(t);
                g.DrawString(timeText, ThemeHelper.FontSmall, timeBrush, x - 12, midY + 10);
            }
        }

        private void DrawMarkers(Graphics g, int width, int height)
        {
            for (int i = 0; i < markers.Count; i++)
            {
                var marker = markers[i];
                if (!marker.IsEnabled) continue;

                float x = (float)(marker.Position / mediaDuration * width);
                Color markerColor;
                try { markerColor = ColorTranslator.FromHtml(marker.Color); }
                catch { markerColor = Color.Red; }

                bool isHovered = i == hoveredMarkerIndex;
                int markerSize = isHovered ? 8 : 6;

                // Linha vertical do marcador
                using var markerPen = new Pen(markerColor, isHovered ? 2 : 1);
                markerPen.DashStyle = DashStyle.Dash;
                g.DrawLine(markerPen, x, 0, x, height);

                // Triângulo no topo
                Point[] triangle = new Point[]
                {
                    new((int)x, 2),
                    new((int)x - markerSize, 2 + markerSize * 2),
                    new((int)x + markerSize, 2 + markerSize * 2)
                };
                using var markerBrush = new SolidBrush(markerColor);
                g.FillPolygon(markerBrush, triangle);

                // Nome do marcador
                if (!string.IsNullOrEmpty(marker.Name))
                {
                    var nameSize = g.MeasureString(marker.Name, ThemeHelper.FontSmall);
                    float labelX = x + markerSize + 2;
                    // Evita sair da tela
                    if (labelX + nameSize.Width > width)
                        labelX = x - nameSize.Width - markerSize - 2;

                    g.DrawString(marker.Name, ThemeHelper.FontSmall, markerBrush, labelX, 4);
                }
            }
        }

        private void DrawPositionIndicator(Graphics g, int width, int height)
        {
            float posX = (float)(currentPosition / mediaDuration * width);

            // Linha de posição
            g.DrawLine(positionPen, posX, 0, posX, height);

            // Tempo atual com fundo
            string currentTimeText = TimeFormatter.Format(currentPosition);
            var textSize = g.MeasureString(currentTimeText, ThemeHelper.FontBold);
            float textX = posX + 4;
            float textY = height - textSize.Height - 4;

            // Ajusta se sair da tela
            if (textX + textSize.Width > width)
                textX = posX - textSize.Width - 4;

            // Fundo do texto com cantos arredondados
            var badgeRect = new Rectangle((int)textX - 4, (int)textY - 2, (int)textSize.Width + 8, (int)textSize.Height + 4);
            using var badgePath = ThemeHelper.CreateRoundedPath(badgeRect, 4);
            using var textBgBrush = new SolidBrush(Color.FromArgb(220, ThemeHelper.SurfaceDark));
            using var borderPen = new Pen(ThemeHelper.NeonGreen, 1);
            g.FillPath(textBgBrush, badgePath);
            g.DrawPath(borderPen, badgePath);

            // Texto
            using var posBrush = new SolidBrush(ThemeHelper.NeonGreen);
            g.DrawString(currentTimeText, ThemeHelper.FontBold, posBrush, textX, textY);
        }

        // ===== INTERAÇÃO =====

        private void OnMouseDown(object? sender, MouseEventArgs e)
        {
            if (e.Button == MouseButtons.Left && mediaDuration > 0)
            {
                isDragging = true;
                UpdatePositionFromMouse(e.X);
            }
        }

        private void OnMouseMove(object? sender, MouseEventArgs e)
        {
            if (isDragging)
            {
                UpdatePositionFromMouse(e.X);
            }
            else
            {
                // Detecta hover em marcadores
                int newHovered = -1;
                for (int i = 0; i < markers.Count; i++)
                {
                    float markerX = (float)(markers[i].Position / mediaDuration * this.Width);
                    if (Math.Abs(e.X - markerX) < 8)
                    {
                        newHovered = i;
                        break;
                    }
                }

                if (newHovered != hoveredMarkerIndex)
                {
                    hoveredMarkerIndex = newHovered;
                    this.Cursor = newHovered >= 0 ? Cursors.SizeWE : Cursors.Hand;
                    Invalidate();
                }
            }
        }

        private void OnMouseUp(object? sender, MouseEventArgs e)
        {
            isDragging = false;
        }

        private void OnMouseDoubleClick(object? sender, MouseEventArgs e)
        {
            if (hoveredMarkerIndex >= 0 && hoveredMarkerIndex < markers.Count)
            {
                MarkerDoubleClicked?.Invoke(this, markers[hoveredMarkerIndex]);
            }
        }

        private void OnMouseWheel(object? sender, MouseEventArgs e)
        {
            if (e.Delta > 0)
                ZoomLevel = Math.Min(10, zoomLevel + 1);
            else
                ZoomLevel = Math.Max(1, zoomLevel - 1);
        }

        private void UpdatePositionFromMouse(int mouseX)
        {
            if (mediaDuration <= 0) return;

            double newPosition = (mouseX / (double)this.Width) * mediaDuration;
            newPosition = Math.Clamp(newPosition, 0, mediaDuration);
            currentPosition = newPosition;
            PositionChanged?.Invoke(this, newPosition);
            Invalidate();
        }

        private void CheckMarkers(double oldPosition, double newPosition)
        {
            foreach (var marker in markers)
            {
                if (marker.IsEnabled && Math.Abs(newPosition - marker.Position) < 0.15)
                {
                    // Evita disparar repetidamente
                    if (Math.Abs(oldPosition - marker.Position) >= 0.15)
                    {
                        MarkerReached?.Invoke(this, marker);
                    }
                }
            }
        }

        // ===== CLEANUP =====

        protected override void Dispose(bool disposing)
        {
            if (disposing)
            {
                positionPen?.Dispose();
                timeMarkerPen?.Dispose();
                centerLinePen?.Dispose();
                bgBrush?.Dispose();
                timeBrush?.Dispose();
            }
            base.Dispose(disposing);
        }
    }
}
