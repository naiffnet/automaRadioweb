using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.Windows.Forms;
using Eldoradio.Helpers;

namespace Eldoradio.Controls
{
    public enum VuMeterOrientation
    {
        Vertical,
        Horizontal
    }

    /// <summary>
    /// Medidor de VU Estéreo profissional para emissoras de rádio (L/R) com medições de decibéis (dB).
    /// Suporta orientação Vertical (padrão de console broadcast) e Horizontal.
    /// Renderiza barras de LED segmentadas (Verde -> Amarelo -> Vermelho) com escala de dB e Peak Hold.
    /// </summary>
    public class VuMeterControl : UserControl
    {
        private float levelLeft = 0f;
        private float levelRight = 0f;
        private float peakLeft = 0f;
        private float peakRight = 0f;

        private readonly System.Windows.Forms.Timer decayTimer;
        private VuMeterOrientation orientation = VuMeterOrientation.Vertical;

        public VuMeterOrientation Orientation
        {
            get => orientation;
            set
            {
                orientation = value;
                Invalidate();
            }
        }

        public VuMeterControl()
        {
            SetStyle(
                ControlStyles.AllPaintingInWmPaint |
                ControlStyles.UserPaint |
                ControlStyles.DoubleBuffer |
                ControlStyles.OptimizedDoubleBuffer |
                ControlStyles.ResizeRedraw,
                true);

            BackColor = Color.FromArgb(16, 18, 26);
            Width = 58;
            Height = 70;

            decayTimer = new System.Windows.Forms.Timer { Interval = 25 };
            decayTimer.Tick += (s, e) =>
            {
                bool needRepaint = false;

                // Decaimento suave dos níveis
                if (levelLeft > 0.005f) { levelLeft *= 0.86f; needRepaint = true; } else levelLeft = 0f;
                if (levelRight > 0.005f) { levelRight *= 0.86f; needRepaint = true; } else levelRight = 0f;

                // Decaimento gradual dos picos (Peak Hold)
                if (peakLeft > levelLeft) { peakLeft -= 0.012f; needRepaint = true; } else peakLeft = levelLeft;
                if (peakRight > levelRight) { peakRight -= 0.012f; needRepaint = true; } else peakRight = levelRight;

                if (needRepaint) Invalidate();
            };
            decayTimer.Start();
        }

        /// <summary>
        /// Atualiza os níveis instantâneos do VU (0.0 a 1.0).
        /// </summary>
        public void SetLevels(float left, float right)
        {
            levelLeft = Math.Clamp(left, 0f, 1f);
            levelRight = Math.Clamp(right, 0f, 1f);

            if (levelLeft > peakLeft) peakLeft = levelLeft;
            if (levelRight > peakRight) peakRight = levelRight;

            Invalidate();
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            base.OnPaint(e);
            var g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.TextRenderingHint = TextRenderingHint.ClearTypeGridFit;

            if (orientation == VuMeterOrientation.Vertical)
            {
                DrawVerticalMeter(g);
            }
            else
            {
                DrawHorizontalMeter(g);
            }
        }

        private void DrawVerticalMeter(Graphics g)
        {
            int w = Width;
            int h = Height;

            // Caixa externa metálica escura com cantos arredondados e glassmorphism
            var boxRect = new Rectangle(0, 0, w - 5, h - 2);
            ThemeHelper.DrawGlassCard(g, boxRect, 6, Color.FromArgb(20, 24, 36), Color.FromArgb(12, 15, 22), Color.FromArgb(40, 52, 76), 1f);

            // Título "dB" no topo da escala
            using (var dbFont = new Font("Segoe UI", 6f, FontStyle.Bold))
            using (var dbBrush = new SolidBrush(Color.FromArgb(130, 155, 185)))
            {
                g.DrawString("dB", dbFont, dbBrush, 32, 2);
            }

            int meterTop = 13;
            int meterBottom = h - 18;
            int meterHeight = meterBottom - meterTop;
            if (meterHeight < 10) return;

            int segStep = 3; // 2px altura do LED + 1px espaçamento
            int segmentCount = Math.Max(8, meterHeight / segStep);

            // Mapeamento perceptual de áudio para escala VU broadcast
            float vuL = MathF.Pow(levelLeft, 0.55f);
            float vuR = MathF.Pow(levelRight, 0.55f);
            float vuPeakL = MathF.Pow(peakLeft, 0.55f);
            float vuPeakR = MathF.Pow(peakRight, 0.55f);

            int activeL = (int)(vuL * segmentCount);
            int activeR = (int)(vuR * segmentCount);
            int peakSegL = (int)(vuPeakL * segmentCount);
            int peakSegR = (int)(vuPeakR * segmentCount);

            int barWidth = 10;
            int leftBarX = 5;
            int rightBarX = 18;

            // Desenhar segmentos dos canais L e R de baixo para cima
            for (int i = 0; i < segmentCount; i++)
            {
                int segY = meterBottom - (i + 1) * segStep;

                Color litColor;
                Color unlitColor;

                // Segmentação por zonas de decibéis:
                // Topo (10% a 15%): Clip / +3dB a 0dB (Vermelho)
                // Meio-alto (20% a 25%): -12dB a -3dB (Amarelo)
                // Base (60% a 65%): -40dB a -12dB (Verde)
                if (i >= segmentCount - 2)
                {
                    litColor = Color.FromArgb(255, 45, 65);
                    unlitColor = Color.FromArgb(48, 16, 22);
                }
                else if (i >= segmentCount - 6)
                {
                    litColor = Color.FromArgb(255, 185, 0);
                    unlitColor = Color.FromArgb(48, 36, 12);
                }
                else
                {
                    litColor = Color.FromArgb(0, 230, 118);
                    unlitColor = Color.FromArgb(14, 40, 24);
                }

                // Canal Esquerdo (L)
                bool isPeakL = (i == peakSegL && vuPeakL > 0.05f);
                bool isLitL = i < activeL;
                Color colL = isPeakL ? Color.White : (isLitL ? litColor : unlitColor);

                using (var brushL = new SolidBrush(colL))
                {
                    g.FillRectangle(brushL, leftBarX, segY, barWidth, 2);
                }

                // Canal Direito (R)
                bool isPeakR = (i == peakSegR && vuPeakR > 0.05f);
                bool isLitR = i < activeR;
                Color colR = isPeakR ? Color.White : (isLitR ? litColor : unlitColor);

                using (var brushR = new SolidBrush(colR))
                {
                    g.FillRectangle(brushR, rightBarX, segY, barWidth, 2);
                }
            }

            // Escala e marcações de Decibéis (dB) ao lado direito das barras
            using (var scaleFont = new Font("Segoe UI", 5.5f, FontStyle.Bold))
            using (var tickPen = new Pen(Color.FromArgb(60, 75, 105), 1))
            {
                // Marcador 0dB (Topo da zona amarela / entrada no vermelho)
                int idx0 = Math.Clamp(segmentCount - 3, 0, segmentCount - 1);
                int y0 = meterBottom - (idx0 + 1) * segStep;
                g.DrawLine(tickPen, 29, y0 + 1, 31, y0 + 1);
                using (var b0 = new SolidBrush(Color.FromArgb(255, 110, 95)))
                {
                    g.DrawString(" 0", scaleFont, b0, 32, y0 - 3);
                }

                // Marcador -6dB
                int idx6 = Math.Clamp((int)(segmentCount * 0.68f), 0, segmentCount - 1);
                int y6 = meterBottom - (idx6 + 1) * segStep;
                g.DrawLine(tickPen, 29, y6 + 1, 31, y6 + 1);
                using (var b6 = new SolidBrush(Color.FromArgb(255, 190, 80)))
                {
                    g.DrawString("-6", scaleFont, b6, 32, y6 - 3);
                }

                // Marcador -12dB (Transição Verde/Amarelo)
                int idx12 = Math.Clamp((int)(segmentCount * 0.48f), 0, segmentCount - 1);
                int y12 = meterBottom - (idx12 + 1) * segStep;
                g.DrawLine(tickPen, 29, y12 + 1, 31, y12 + 1);
                using (var b12 = new SolidBrush(Color.FromArgb(130, 160, 195)))
                {
                    g.DrawString("-12", scaleFont, b12, 31, y12 - 3);
                }

                // Marcador -24dB
                int idx24 = Math.Clamp((int)(segmentCount * 0.25f), 0, segmentCount - 1);
                int y24 = meterBottom - (idx24 + 1) * segStep;
                g.DrawLine(tickPen, 29, y24 + 1, 31, y24 + 1);
                using (var b24 = new SolidBrush(Color.FromArgb(85, 110, 140)))
                {
                    g.DrawString("-24", scaleFont, b24, 31, y24 - 3);
                }
            }

            // Rótulos dos Canais "L" e "R" na base
            using (var chanFont = new Font("Segoe UI", 7f, FontStyle.Bold))
            using (var chanBrush = new SolidBrush(Color.FromArgb(0, 212, 255)))
            {
                g.DrawString("L", chanFont, chanBrush, leftBarX + 1, h - 17);
                g.DrawString("R", chanFont, chanBrush, rightBarX + 1, h - 17);
            }
        }

        private void DrawHorizontalMeter(Graphics g)
        {
            int w = Width - 8;
            int h = Height - 8;
            int startX = 4;
            int startY = 4;

            var rect = new Rectangle(startX, startY, w, h);
            ThemeHelper.DrawGlassCard(g, rect, 6, Color.FromArgb(20, 24, 36), Color.FromArgb(12, 15, 22), Color.FromArgb(40, 52, 76), 1f);

            int channelHeight = (h - 8) / 2;
            DrawHorizontalChannel(g, "L", startX + 26, startY + 3, w - 32, channelHeight, levelLeft, peakLeft);
            DrawHorizontalChannel(g, "R", startX + 26, startY + 3 + channelHeight + 2, w - 32, channelHeight, levelRight, peakRight);
        }

        private void DrawHorizontalChannel(Graphics g, string label, int x, int y, int width, int height, float level, float peak)
        {
            using (var font = new Font("Segoe UI", 7.5f, FontStyle.Bold))
            using (var textBrush = new SolidBrush(Color.FromArgb(140, 160, 190)))
            {
                g.DrawString(label, font, textBrush, x - 22, y + (height - 12) / 2);
            }

            const int segCount = 20;
            int gap = 2;
            int totalGaps = (segCount - 1) * gap;
            int segmentWidth = Math.Max(2, (width - totalGaps) / segCount);

            int activeSegments = (int)(level * segCount);
            int peakSegment = (int)(peak * segCount);

            for (int i = 0; i < segCount; i++)
            {
                int segX = x + i * (segmentWidth + gap);
                var segRect = new Rectangle(segX, y, segmentWidth, height);

                Color litColor;
                Color unlitColor;

                if (i >= segCount - 3)
                {
                    litColor = Color.FromArgb(255, 45, 65);
                    unlitColor = Color.FromArgb(50, 20, 25);
                }
                else if (i >= segCount - 7)
                {
                    litColor = Color.FromArgb(255, 185, 0);
                    unlitColor = Color.FromArgb(50, 40, 15);
                }
                else
                {
                    litColor = Color.FromArgb(0, 230, 118);
                    unlitColor = Color.FromArgb(15, 45, 30);
                }

                bool isLit = i < activeSegments;
                bool isPeak = i == peakSegment && peak > 0.05f;

                Color drawColor = isPeak ? Color.White : (isLit ? litColor : unlitColor);

                using (var brush = new SolidBrush(drawColor))
                {
                    g.FillRectangle(brush, segRect);
                }
            }
        }

        protected override void Dispose(bool disposing)
        {
            if (disposing)
            {
                decayTimer?.Stop();
                decayTimer?.Dispose();
            }
            base.Dispose(disposing);
        }
    }
}
