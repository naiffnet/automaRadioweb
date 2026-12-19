using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Windows.Forms;
using Eldoradio.Helpers;

namespace Eldoradio.Controls
{
    /// <summary>
    /// Botoeira de Efeitos e Vinhetas Instantâneas (Cart Machine / Jingle Wall) estilo Hardware Broadcast.
    /// Design de pads MPC / Launchpad moderno com top stripes de LED, badges de teclas F1-F8 e estado ativo iluminado.
    /// </summary>
    public class CartMachineControl : UserControl
    {
        public class CartPad
        {
            public int Index { get; set; }
            public string Title { get; set; } = "Vazio";
            public string Subtitle { get; set; } = "[F" + 1 + "]";
            public string? FilePath { get; set; }
            public Color BaseColor { get; set; }
            public bool IsPlaying { get; set; }
        }

        private readonly CartPad[] pads;
        private int hoveredPadIndex = -1;

        public event EventHandler<CartPad>? PadTriggered;
        public event EventHandler<CartPad>? PadConfigRequested;

        public CartMachineControl()
        {
            SetStyle(
                ControlStyles.AllPaintingInWmPaint |
                ControlStyles.UserPaint |
                ControlStyles.DoubleBuffer |
                ControlStyles.OptimizedDoubleBuffer |
                ControlStyles.ResizeRedraw,
                true);

            BackColor = ThemeHelper.Background;
            Height = 110;
            Dock = DockStyle.Fill;
            Cursor = Cursors.Hand;

            pads = new CartPad[8]
            {
                new CartPad { Index = 0, Title = "VINHETA 1", Subtitle = "F1", BaseColor = Color.FromArgb(0, 229, 255) },
                new CartPad { Index = 1, Title = "VINHETA 2", Subtitle = "F2", BaseColor = Color.FromArgb(168, 85, 247) },
                new CartPad { Index = 2, Title = "HORA CERTA", Subtitle = "F3", BaseColor = Color.FromArgb(255, 176, 32) },
                new CartPad { Index = 3, Title = "COMERCIAL", Subtitle = "F4", BaseColor = Color.FromArgb(0, 245, 155) },
                new CartPad { Index = 4, Title = "APLAUSOS", Subtitle = "F5", BaseColor = Color.FromArgb(239, 68, 68) },
                new CartPad { Index = 5, Title = "PLANTÃO", Subtitle = "F6", BaseColor = Color.FromArgb(255, 51, 75) },
                new CartPad { Index = 6, Title = "TRILHA BG", Subtitle = "F7", BaseColor = Color.FromArgb(56, 189, 248) },
                new CartPad { Index = 7, Title = "PREFIXO FM", Subtitle = "F8", BaseColor = Color.FromArgb(250, 204, 21) }
            };

            MouseMove += (s, e) =>
            {
                int newIndex = GetPadIndexAt(e.X, e.Y);
                if (newIndex != hoveredPadIndex)
                {
                    hoveredPadIndex = newIndex;
                    Invalidate();
                }
            };

            MouseLeave += (s, e) =>
            {
                hoveredPadIndex = -1;
                Invalidate();
            };

            MouseClick += (s, e) =>
            {
                int idx = GetPadIndexAt(e.X, e.Y);
                if (idx >= 0 && idx < pads.Length)
                {
                    if (e.Button == MouseButtons.Right)
                    {
                        PadConfigRequested?.Invoke(this, pads[idx]);
                    }
                    else
                    {
                        pads[idx].IsPlaying = !pads[idx].IsPlaying;
                        Invalidate();
                        PadTriggered?.Invoke(this, pads[idx]);
                    }
                }
            };
        }

        public void TriggerPadByIndex(int index)
        {
            if (index >= 0 && index < pads.Length)
            {
                pads[index].IsPlaying = !pads[index].IsPlaying;
                Invalidate();
                PadTriggered?.Invoke(this, pads[index]);
            }
        }

        private int GetPadIndexAt(int x, int y)
        {
            int cols = 4;
            int rows = 2;
            int padWidth = (Width - 16) / cols;
            int padHeight = Math.Min(120, Math.Max(38, (Height - 12) / rows));

            if (padWidth <= 0 || padHeight <= 0) return -1;

            int col = (x - 8) / padWidth;
            int row = (y - 6) / padHeight;

            if (col >= 0 && col < cols && row >= 0 && row < rows)
            {
                int index = row * cols + col;
                return (index >= 0 && index < pads.Length) ? index : -1;
            }
            return -1;
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            base.OnPaint(e);
            var g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.TextRenderingHint = System.Drawing.Text.TextRenderingHint.ClearTypeGridFit;

            int cols = 4;
            int rows = 2;
            int padWidth = (Width - 16) / cols;
            int padHeight = Math.Min(120, Math.Max(40, (Height - 12) / rows));

            for (int i = 0; i < pads.Length; i++)
            {
                int col = i % cols;
                int row = i / cols;
                int x = 8 + col * padWidth + 2;
                int y = 6 + row * padHeight + 2;
                int w = padWidth - 4;
                int h = padHeight - 4;

                var pad = pads[i];
                bool isHover = i == hoveredPadIndex;
                bool isPlaying = pad.IsPlaying;

                // Fundo do Pad estilo Hardware Launchpad
                Color fill = isPlaying
                    ? Color.FromArgb(Math.Min(255, pad.BaseColor.R / 2 + 15), Math.Min(255, pad.BaseColor.G / 2 + 15), Math.Min(255, pad.BaseColor.B / 2 + 15))
                    : (isHover ? Color.FromArgb(28, 36, 54) : Color.FromArgb(19, 25, 38));

                var padRect = new Rectangle(x, y, w, h);

                using (var path = ThemeHelper.CreateRoundedPath(padRect, ThemeHelper.CardRadius))
                using (var fillBrush = new SolidBrush(fill))
                using (var borderPen = new Pen(isPlaying ? Color.FromArgb(120, pad.BaseColor) : (isHover ? Color.FromArgb(60, pad.BaseColor) : Color.FromArgb(30, 38, 58)), isPlaying ? 1.5f : 1f))
                {
                    g.FillPath(fillBrush, path);
                    g.DrawPath(borderPen, path);
                }

                // Glow superior para pad ativo
                if (isPlaying)
                {
                    var glowRect = new Rectangle(x, y, w, Math.Min(24, h / 3));
                    using var glowClip = ThemeHelper.CreateRoundedPath(padRect, ThemeHelper.CardRadius);
                    g.SetClip(glowClip);
                    using var glowBrush = new LinearGradientBrush(
                        new Point(glowRect.X, glowRect.Y),
                        new Point(glowRect.X, glowRect.Bottom),
                        Color.FromArgb(50, pad.BaseColor),
                        Color.FromArgb(0, pad.BaseColor));
                    g.FillRectangle(glowBrush, glowRect);
                    g.ResetClip();
                }

                // Faixa superior de LED colorido
                var ledRect = new Rectangle(x + 4, y + 2, w - 8, 3);
                using (var ledBrush = new SolidBrush(isPlaying ? pad.BaseColor : Color.FromArgb(80, pad.BaseColor)))
                {
                    g.FillRectangle(ledBrush, ledRect);
                }

                var badgeRect = new Rectangle(x + w - 32, y + 8, 26, 16);
                using (var badgePath = ThemeHelper.CreateRoundedPath(badgeRect, 8))
                using (var badgeBg = new SolidBrush(Color.FromArgb(10, 14, 24)))
                using (var badgeBorder = new Pen(isPlaying ? Color.FromArgb(80, pad.BaseColor) : Color.FromArgb(36, 44, 64), 1))
                using (var badgeTextBrush = new SolidBrush(isPlaying ? pad.BaseColor : Color.FromArgb(140, 160, 190)))
                using (var sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                {
                    g.FillPath(badgeBg, badgePath);
                    g.DrawPath(badgeBorder, badgePath);
                    g.DrawString(pad.Subtitle, ThemeHelper.FontSmallBold, badgeTextBrush, badgeRect, sf);
                }

                // Título do Pad (ex: "VINHETA 1", "HORA CERTA")
                using (var titleBrush = new SolidBrush(isPlaying ? Color.White : Color.FromArgb(240, 245, 255)))
                {
                    var textRect = new Rectangle(x + 10, y + 10, w - 44, h - 16);
                    using var sf = new StringFormat
                    {
                        LineAlignment = StringAlignment.Center,
                        Trimming = StringTrimming.EllipsisCharacter
                    };
                    g.DrawString(pad.Title, ThemeHelper.FontNormal, titleBrush, textRect, sf);
                }

                // Status de reprodução "▶ NO AR" no canto inferior
                if (isPlaying)
                {
                    using var onAirBrush = new SolidBrush(ThemeHelper.NeonGreen);
                    using var onAirFont = new Font("Segoe UI", 7f, FontStyle.Bold);
                    g.DrawString("● TOCANDO", onAirFont, onAirBrush, x + 10, y + h - 16);
                }
            }
        }
    }
}
