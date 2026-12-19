using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Windows.Forms;

namespace Eldoradio.Helpers
{
    /// <summary>
    /// Design System moderno para o EldoRadio — Broadcast Studio Premium.
    /// Paleta "Obsidian Glass" com glassmorphism, gradientes suaves e micro-radiâncias neon.
    /// </summary>
    public static class ThemeHelper
    {
        // ===== SUPERFÍCIES OBSIDIAN GLASS =====
        public static readonly Color Background = Color.FromArgb(12, 14, 22);
        public static readonly Color Surface = Color.FromArgb(18, 21, 33);
        public static readonly Color SurfaceLight = Color.FromArgb(24, 28, 42);
        public static readonly Color SurfaceHover = Color.FromArgb(32, 38, 56);
        public static readonly Color SurfacePanel = Color.FromArgb(20, 24, 36);
        public static readonly Color SurfaceDark = Color.FromArgb(8, 10, 16);
        public static readonly Color SurfaceCard = Color.FromArgb(16, 19, 30);
        public static readonly Color SurfaceElevated = Color.FromArgb(26, 30, 46);

        // Superfícies Studio Broadcast
        public static readonly Color StudioDark = Color.FromArgb(10, 12, 20);
        public static readonly Color StudioSurface = Color.FromArgb(16, 20, 32);
        public static readonly Color StudioSurfaceLight = Color.FromArgb(24, 30, 48);
        public static readonly Color StudioSurfaceElevated = Color.FromArgb(30, 38, 58);
        public static readonly Color StudioBorder = Color.FromArgb(36, 42, 64);
        public static readonly Color StudioBorderLuminous = Color.FromArgb(55, 65, 100);

        // ===== ACENTOS VIBRANTES & ESTADOS =====
        public static readonly Color Accent = Color.FromArgb(59, 130, 246);                // Blue 500
        public static readonly Color AccentSoft = Color.FromArgb(37, 99, 235);             // Blue 600
        public static readonly Color AccentGreen = Color.FromArgb(16, 185, 129);            // Emerald 500
        public static readonly Color AccentOrange = Color.FromArgb(245, 158, 11);           // Amber 500
        public static readonly Color AccentRed = Color.FromArgb(239, 68, 68);               // Red 500
        public static readonly Color ElectricCyan = Color.FromArgb(34, 211, 238);           // Cyan 400
        public static readonly Color NeonGreen = Color.FromArgb(52, 211, 153);              // Emerald 400
        public static readonly Color StudioAmber = Color.FromArgb(251, 191, 36);            // Amber 400
        public static readonly Color StudioRed = Color.FromArgb(248, 113, 113);             // Red 400
        public static readonly Color StudioPurple = Color.FromArgb(167, 139, 250);          // Violet 400

        // ===== TIPOGRAFIA & TEXTO =====
        public static readonly Color TextPrimary = Color.FromArgb(241, 245, 249);           // Slate 100
        public static readonly Color TextSecondary = Color.FromArgb(148, 163, 184);         // Slate 400
        public static readonly Color TextMuted = Color.FromArgb(100, 116, 139);             // Slate 500
        public static readonly Color TextHighlight = Color.FromArgb(224, 242, 254);         // Sky 100

        // Bordas e separadores
        public static readonly Color Border = Color.FromArgb(30, 36, 56);
        public static readonly Color BorderLight = Color.FromArgb(44, 52, 78);
        public static readonly Color BorderGlass = Color.FromArgb(50, 255, 255, 255);       // Borda translúcida glass

        // ===== GRADIENTES PREDEFINIDOS =====
        public static readonly Color GradientStart = Color.FromArgb(20, 24, 38);
        public static readonly Color GradientEnd = Color.FromArgb(12, 14, 22);
        public static readonly Color GradientAccentStart = Color.FromArgb(25, 48, 90);
        public static readonly Color GradientAccentEnd = Color.FromArgb(14, 18, 30);

        // ===== FONTES =====
        public static readonly Font FontNormal = new("Segoe UI", 9f);
        public static readonly Font FontBold = new("Segoe UI", 9f, FontStyle.Bold);
        public static readonly Font FontSmall = new("Segoe UI", 8f);
        public static readonly Font FontSmallBold = new("Segoe UI", 8f, FontStyle.Bold);
        public static readonly Font FontLarge = new("Segoe UI", 12f, FontStyle.Bold);
        public static readonly Font FontXLarge = new("Segoe UI", 14f, FontStyle.Bold);
        public static readonly Font FontMono = new("Cascadia Code", 9f);
        public static readonly Font FontMonoSmall = new("Cascadia Code", 8f);
        public static readonly Font FontTime = new("Segoe UI", 10f);
        public static readonly Font FontDigitalClock = new("Cascadia Code", 16f, FontStyle.Bold);
        public static readonly Font FontDigitalCountdown = new("Cascadia Code", 22f, FontStyle.Bold);
        public static readonly Font FontStudioBadge = new("Segoe UI", 7.5f, FontStyle.Bold);

        // ===== CONSTANTES DE LAYOUT =====
        public const int CornerRadius = 10;
        public const int CardRadius = 8;
        public const int BadgeRadius = 12;
        public const int ButtonRadius = 6;

        // ===== RENDERIZADORES MODERNOS =====
        private static ModernDarkMenuRenderer? cachedMenuRenderer;
        public static ModernDarkMenuRenderer ModernMenuRenderer => cachedMenuRenderer ??= new ModernDarkMenuRenderer();

        // ===== MÉTODOS DE APLICAÇÃO DE TEMA =====

        public static void ApplyTheme(Form form)
        {
            form.BackColor = Background;
            form.ForeColor = TextPrimary;
            form.Font = FontNormal;
            ApplyThemeToControls(form.Controls);
        }

        public static void ApplyThemeToControls(Control.ControlCollection controls)
        {
            foreach (Control control in controls)
            {
                control.ForeColor = TextPrimary;

                switch (control)
                {
                    case Button btn:
                        StyleButton(btn);
                        break;
                    case Label lbl:
                        lbl.Font = FontNormal;
                        break;
                    case TextBox txt:
                        StyleTextBox(txt);
                        break;
                    case ComboBox cmb:
                        StyleComboBox(cmb);
                        break;
                    case TrackBar:
                        control.BackColor = Surface;
                        break;
                    case Panel pnl:
                        pnl.BackColor = Surface;
                        break;
                    case TabControl tab:
                        StyleTabControl(tab);
                        break;
                    case ListView lv:
                        StyleListView(lv);
                        break;
                    case MenuStrip ms:
                        StyleMenuStrip(ms);
                        break;
                    case StatusStrip ss:
                        StyleStatusStrip(ss);
                        break;
                }

                if (control.ContextMenuStrip != null)
                {
                    StyleContextMenu(control.ContextMenuStrip);
                }

                if (control.Controls.Count > 0)
                {
                    ApplyThemeToControls(control.Controls);
                }
            }
        }

        // ===== ESTILOS DE CONTROLES =====

        public static void StyleButton(Button btn, bool isPrimary = false)
        {
            btn.FlatStyle = FlatStyle.Flat;
            btn.FlatAppearance.BorderSize = 1;
            btn.FlatAppearance.BorderColor = isPrimary ? Accent : Border;
            btn.BackColor = isPrimary ? Accent : SurfaceLight;
            btn.ForeColor = TextPrimary;
            btn.Font = FontNormal;
            btn.Cursor = Cursors.Hand;
        }

        public static void StylePlaybackButton(Button btn, bool isActive = false)
        {
            btn.FlatStyle = FlatStyle.Flat;
            btn.FlatAppearance.BorderSize = 1;
            btn.FlatAppearance.BorderColor = isActive ? NeonGreen : Border;
            btn.BackColor = isActive ? Color.FromArgb(20, 50, 35) : SurfaceLight;
            btn.ForeColor = isActive ? NeonGreen : TextPrimary;
            btn.Font = FontLarge;
            btn.Cursor = Cursors.Hand;
        }

        public static void StyleTextBox(TextBox txt)
        {
            txt.BackColor = SurfaceLight;
            txt.ForeColor = TextPrimary;
            txt.BorderStyle = BorderStyle.FixedSingle;
            txt.Font = FontNormal;
        }

        public static void StyleComboBox(ComboBox cmb)
        {
            cmb.BackColor = SurfaceLight;
            cmb.ForeColor = TextPrimary;
            cmb.FlatStyle = FlatStyle.Flat;
            cmb.Font = FontNormal;
        }

        public static void StyleTabControl(TabControl tab)
        {
            tab.Appearance = TabAppearance.FlatButtons;
            tab.BackColor = Surface;
            tab.ForeColor = TextPrimary;

            foreach (TabPage page in tab.TabPages)
            {
                page.BackColor = Surface;
                page.ForeColor = TextPrimary;
            }
        }

        public static void StyleListView(ListView lv)
        {
            lv.BackColor = Surface;
            lv.ForeColor = TextPrimary;
            lv.FullRowSelect = true;
            lv.GridLines = false;
            lv.BorderStyle = BorderStyle.None;
            lv.Font = FontNormal;
        }

        public static void StyleMenuStrip(MenuStrip menu)
        {
            menu.BackColor = Surface;
            menu.ForeColor = TextPrimary;
            menu.Renderer = ModernMenuRenderer;

            foreach (ToolStripMenuItem item in menu.Items)
            {
                item.ForeColor = TextPrimary;
            }
        }

        public static void StyleContextMenu(ContextMenuStrip menu)
        {
            menu.BackColor = Surface;
            menu.ForeColor = TextPrimary;
            menu.Renderer = ModernMenuRenderer;
            menu.ShowImageMargin = false;
        }

        public static void StyleStatusStrip(StatusStrip strip)
        {
            strip.BackColor = SurfaceDark;
            strip.ForeColor = TextSecondary;
            strip.SizingGrip = false;
            strip.Renderer = ModernMenuRenderer;

            foreach (ToolStripItem item in strip.Items)
            {
                item.ForeColor = TextSecondary;
            }
        }

        // ===== PRIMITIVOS GRÁFICOS MODERNOS =====

        /// <summary>
        /// Cria um GraphicsPath com cantos arredondados.
        /// </summary>
        public static GraphicsPath CreateRoundedPath(Rectangle rect, int radius)
        {
            var path = new GraphicsPath();
            if (radius <= 0)
            {
                path.AddRectangle(rect);
                return path;
            }

            int diameter = radius * 2;
            var arc = new Rectangle(rect.Location, new Size(diameter, diameter));

            path.AddArc(arc, 180, 90);
            arc.X = rect.Right - diameter;
            path.AddArc(arc, 270, 90);
            arc.Y = rect.Bottom - diameter;
            path.AddArc(arc, 0, 90);
            arc.X = rect.Left;
            path.AddArc(arc, 90, 90);
            path.CloseFigure();
            return path;
        }

        /// <summary>
        /// Desenha um painel com cantos arredondados e fundo/borda.
        /// </summary>
        public static void DrawRoundedPanel(Graphics g, Rectangle rect, int radius, Color bg, Color border, int borderWidth = 1)
        {
            g.SmoothingMode = SmoothingMode.AntiAlias;
            using var path = CreateRoundedPath(rect, radius);
            using var bgBrush = new SolidBrush(bg);
            using var borderPen = new Pen(border, borderWidth);
            g.FillPath(bgBrush, path);
            g.DrawPath(borderPen, path);
        }

        /// <summary>
        /// Desenha um card estilo Glass/Glassmorphism com gradiente sutil e borda translúcida.
        /// </summary>
        public static void DrawGlassCard(Graphics g, Rectangle rect, int radius, Color bgStart, Color bgEnd, Color borderColor, float borderWidth = 1f)
        {
            g.SmoothingMode = SmoothingMode.AntiAlias;
            using var path = CreateRoundedPath(rect, radius);

            // Fundo gradiente vertical
            using var gradBrush = new LinearGradientBrush(
                new Point(rect.X, rect.Y),
                new Point(rect.X, rect.Bottom),
                bgStart, bgEnd);
            g.FillPath(gradBrush, path);

            // Brilho no topo (highlight line)
            var highlightRect = new Rectangle(rect.X + 1, rect.Y + 1, rect.Width - 2, Math.Min(rect.Height / 3, 30));
            using var highlightPath = CreateRoundedPath(highlightRect, radius - 1);
            using var highlightBrush = new LinearGradientBrush(
                new Point(highlightRect.X, highlightRect.Y),
                new Point(highlightRect.X, highlightRect.Bottom),
                Color.FromArgb(12, 255, 255, 255),
                Color.FromArgb(0, 255, 255, 255));
            try { g.FillPath(highlightBrush, highlightPath); } catch { }

            // Borda
            using var borderPen = new Pen(borderColor, borderWidth);
            g.DrawPath(borderPen, path);
        }

        /// <summary>
        /// Desenha um card com glow accent colorido na borda superior.
        /// </summary>
        public static void DrawAccentGlowCard(Graphics g, Rectangle rect, int radius, Color bg, Color accentColor, float glowIntensity = 0.15f)
        {
            g.SmoothingMode = SmoothingMode.AntiAlias;
            using var path = CreateRoundedPath(rect, radius);

            // Fundo base
            using var bgBrush = new SolidBrush(bg);
            g.FillPath(bgBrush, path);

            // Glow no topo
            var glowRect = new Rectangle(rect.X, rect.Y, rect.Width, Math.Min(40, rect.Height / 2));
            using var glowPath = CreateRoundedPath(new Rectangle(rect.X, rect.Y, rect.Width, rect.Height), radius);
            g.SetClip(glowPath);
            using var glowBrush = new LinearGradientBrush(
                new Point(glowRect.X, glowRect.Y),
                new Point(glowRect.X, glowRect.Bottom),
                Color.FromArgb((int)(255 * glowIntensity), accentColor),
                Color.FromArgb(0, accentColor));
            g.FillRectangle(glowBrush, glowRect);
            g.ResetClip();

            // Borda
            using var borderPen = new Pen(Color.FromArgb(40, accentColor), 1f);
            g.DrawPath(borderPen, path);
        }

        /// <summary>
        /// Desenha uma badge tipo cápsula (Pill Badge) moderna.
        /// </summary>
        public static void DrawPillBadge(Graphics g, Rectangle rect, string text, Font font, Color textCol, Color bgCol, Color borderCol)
        {
            g.SmoothingMode = SmoothingMode.AntiAlias;
            int radius = rect.Height / 2;
            using var path = CreateRoundedPath(rect, radius);
            using var bgBrush = new SolidBrush(bgCol);
            using var borderPen = new Pen(borderCol, 1);
            using var textBrush = new SolidBrush(textCol);
            using var sf = new StringFormat
            {
                Alignment = StringAlignment.Center,
                LineAlignment = StringAlignment.Center,
                FormatFlags = StringFormatFlags.NoWrap
            };

            g.FillPath(bgBrush, path);
            g.DrawPath(borderPen, path);
            g.DrawString(text, font, textBrush, rect, sf);
        }

        /// <summary>
        /// Desenha um botão moderno com cantos arredondados (para owner-draw).
        /// </summary>
        public static void DrawModernButton(Graphics g, Rectangle rect, string text, Font font, Color bgColor, Color textColor, Color borderColor, bool isHovered = false, bool isPressed = false)
        {
            g.SmoothingMode = SmoothingMode.AntiAlias;
            var r = new Rectangle(rect.X, rect.Y, rect.Width - 1, rect.Height - 1);

            Color actualBg = isPressed
                ? Color.FromArgb(Math.Min(255, bgColor.R + 30), Math.Min(255, bgColor.G + 30), Math.Min(255, bgColor.B + 30))
                : isHovered
                    ? Color.FromArgb(Math.Min(255, bgColor.R + 15), Math.Min(255, bgColor.G + 15), Math.Min(255, bgColor.B + 15))
                    : bgColor;

            using var path = CreateRoundedPath(r, ButtonRadius);
            using var bgBrush = new SolidBrush(actualBg);
            using var borderPen = new Pen(borderColor, 1f);
            using var textBrush = new SolidBrush(textColor);
            using var sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center };

            g.FillPath(bgBrush, path);
            g.DrawPath(borderPen, path);
            g.DrawString(text, font, textBrush, r, sf);
        }

        /// <summary>
        /// Desenha o fundo de um header bar com gradiente sutil.
        /// </summary>
        public static void DrawHeaderGradient(Graphics g, Rectangle rect, Color startColor, Color endColor)
        {
            using var brush = new LinearGradientBrush(
                new Point(rect.X, rect.Y),
                new Point(rect.X, rect.Bottom),
                startColor, endColor);
            g.FillRectangle(brush, rect);

            // Linha de separação inferior luminosa
            using var linePen = new Pen(Color.FromArgb(20, 100, 140, 200), 1);
            g.DrawLine(linePen, rect.X, rect.Bottom - 1, rect.Right, rect.Bottom - 1);
        }

        // ===== UTILITÁRIOS =====

        public static Panel CreateHeaderPanel(string text, int height = 30)
        {
            var panel = new Panel
            {
                Dock = DockStyle.Top,
                Height = height,
                BackColor = SurfaceLight
            };

            var label = new Label
            {
                Text = text,
                ForeColor = TextPrimary,
                Font = FontBold,
                TextAlign = ContentAlignment.MiddleCenter,
                Dock = DockStyle.Fill
            };

            panel.Controls.Add(label);
            return panel;
        }

        public static Form CreateDialogForm(string title, Size size)
        {
            var form = new Form
            {
                Text = title,
                Size = size,
                StartPosition = FormStartPosition.CenterParent,
                FormBorderStyle = FormBorderStyle.FixedDialog,
                MaximizeBox = false,
                MinimizeBox = false,
                BackColor = Surface,
                ForeColor = TextPrimary,
                Font = FontNormal
            };

            return form;
        }

        /// <summary>
        /// Cria um Label estilizado como badge/tag moderna.
        /// </summary>
        public static Label CreateBadgeLabel(string text, Color fg, Color bg, float fontSize = 7.5f)
        {
            return new Label
            {
                Text = text,
                Font = new Font("Segoe UI", fontSize, FontStyle.Bold),
                ForeColor = fg,
                BackColor = bg,
                Padding = new Padding(8, 3, 8, 3),
                AutoSize = true,
                TextAlign = ContentAlignment.MiddleCenter
            };
        }
    }

    // ===== PAINEL COM CANTOS ARREDONDADOS =====

    /// <summary>
    /// Painel customizado com cantos arredondados e suporte a glassmorphism.
    /// </summary>
    public class RoundedPanel : Panel
    {
        public int Radius { get; set; } = ThemeHelper.CardRadius;
        public Color BorderColor { get; set; } = ThemeHelper.Border;
        public float BorderWidth { get; set; } = 1f;
        public bool UseGradient { get; set; } = false;
        public Color GradientEndColor { get; set; } = ThemeHelper.GradientEnd;
        public Color AccentGlow { get; set; } = Color.Empty;
        public float GlowIntensity { get; set; } = 0.12f;

        public RoundedPanel()
        {
            SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer, true);
            BackColor = ThemeHelper.SurfaceCard;
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            var rect = new Rectangle(0, 0, Width - 1, Height - 1);

            if (AccentGlow != Color.Empty)
            {
                ThemeHelper.DrawAccentGlowCard(g, rect, Radius, BackColor, AccentGlow, GlowIntensity);
            }
            else if (UseGradient)
            {
                ThemeHelper.DrawGlassCard(g, rect, Radius, BackColor, GradientEndColor, BorderColor, BorderWidth);
            }
            else
            {
                ThemeHelper.DrawRoundedPanel(g, rect, Radius, BackColor, BorderColor, (int)BorderWidth);
            }
        }

        protected override void OnPaintBackground(PaintEventArgs e)
        {
            // Não desenhar fundo padrão — OnPaint cuida de tudo
        }
    }

    // ===== RENDERIZADOR DE MENUS MODERNOS =====

    /// <summary>
    /// Renderizador de menus escuros com cantos suaves e realces neon.
    /// </summary>
    public class ModernDarkMenuRenderer : ToolStripProfessionalRenderer
    {
        public ModernDarkMenuRenderer() : base(new ModernDarkColorTable())
        {
            this.RoundedEdges = true;
        }

        protected override void OnRenderMenuItemBackground(ToolStripItemRenderEventArgs e)
        {
            if (e.Item.Selected || e.Item.Pressed)
            {
                var rect = new Rectangle(2, 1, e.Item.Width - 4, e.Item.Height - 2);
                e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
                using var path = ThemeHelper.CreateRoundedPath(rect, 6);
                using var brush = new SolidBrush(Color.FromArgb(40, 120, 160, 220));
                e.Graphics.FillPath(brush, path);

                // Borda sutil
                using var borderPen = new Pen(Color.FromArgb(30, 140, 180, 240), 1f);
                e.Graphics.DrawPath(borderPen, path);
            }
            else
            {
                base.OnRenderMenuItemBackground(e);
            }
        }

        protected override void OnRenderSeparator(ToolStripSeparatorRenderEventArgs e)
        {
            int midY = e.Item.Height / 2;
            using var pen = new Pen(ThemeHelper.Border, 1);
            e.Graphics.DrawLine(pen, 8, midY, e.Item.Width - 8, midY);
        }

        protected override void OnRenderToolStripBorder(ToolStripRenderEventArgs e)
        {
            if (e.ToolStrip is ToolStripDropDownMenu)
            {
                var rect = new Rectangle(0, 0, e.ToolStrip.Width - 1, e.ToolStrip.Height - 1);
                e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
                using var pen = new Pen(ThemeHelper.BorderLight, 1);
                e.Graphics.DrawRectangle(pen, rect);
            }
            else
            {
                using var pen = new Pen(ThemeHelper.Border, 1);
                e.Graphics.DrawLine(pen, 0, e.ToolStrip.Height - 1, e.ToolStrip.Width, e.ToolStrip.Height - 1);
            }
        }
    }

    /// <summary>
    /// Tabela de cores do tema escuro moderno para menus.
    /// </summary>
    public class ModernDarkColorTable : ProfessionalColorTable
    {
        public override Color MenuStripGradientBegin => ThemeHelper.SurfaceDark;
        public override Color MenuStripGradientEnd => ThemeHelper.SurfaceDark;
        public override Color ToolStripDropDownBackground => ThemeHelper.Surface;
        public override Color ImageMarginGradientBegin => ThemeHelper.Surface;
        public override Color ImageMarginGradientMiddle => ThemeHelper.Surface;
        public override Color ImageMarginGradientEnd => ThemeHelper.Surface;
        public override Color MenuBorder => ThemeHelper.BorderLight;
        public override Color MenuItemBorder => Color.Transparent;
        public override Color MenuItemSelected => ThemeHelper.SurfaceHover;
        public override Color MenuItemSelectedGradientBegin => ThemeHelper.SurfaceHover;
        public override Color MenuItemSelectedGradientEnd => ThemeHelper.SurfaceHover;
        public override Color MenuItemPressedGradientBegin => ThemeHelper.SurfaceLight;
        public override Color MenuItemPressedGradientEnd => ThemeHelper.SurfaceLight;
        public override Color StatusStripGradientBegin => ThemeHelper.SurfaceDark;
        public override Color StatusStripGradientEnd => ThemeHelper.SurfaceDark;
        public override Color CheckBackground => ThemeHelper.Accent;
        public override Color CheckSelectedBackground => ThemeHelper.Accent;
        public override Color ButtonSelectedHighlight => ThemeHelper.SurfaceHover;
        public override Color ButtonPressedHighlight => ThemeHelper.SurfaceLight;
        public override Color SeparatorDark => ThemeHelper.Border;
        public override Color SeparatorLight => Color.Transparent;
    }
}
