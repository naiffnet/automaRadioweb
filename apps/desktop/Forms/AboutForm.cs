using System;
using System.Drawing;
using System.Reflection;
using System.Windows.Forms;
using Eldoradio.Helpers;

namespace Eldoradio.Forms
{
    /// <summary>
    /// Diálogo "Sobre" com informações do aplicativo e créditos.
    /// </summary>
    public class AboutForm : Form
    {
        public AboutForm()
        {
            InitializeComponent();
        }

        private void InitializeComponent()
        {
            this.Text = "Sobre o EldoRadio";
            this.Size = new Size(400, 320);
            this.StartPosition = FormStartPosition.CenterParent;
            this.FormBorderStyle = FormBorderStyle.FixedDialog;
            this.MaximizeBox = false;
            this.MinimizeBox = false;
            this.BackColor = ThemeHelper.SurfaceLight;
            this.ForeColor = ThemeHelper.TextPrimary;
            this.Font = ThemeHelper.FontNormal;

            int y = 20;

            // Ícone / Título
            var titleLabel = new Label
            {
                Text = "📻 ELDORADIO",
                Font = new Font("Segoe UI", 20, FontStyle.Bold),
                ForeColor = ThemeHelper.AccentGreen,
                Location = new Point(20, y),
                AutoSize = true
            };
            this.Controls.Add(titleLabel);
            y += 45;

            // Subtítulo
            var subtitleLabel = new Label
            {
                Text = "Software de Automação Radiofônica",
                Font = ThemeHelper.FontNormal,
                ForeColor = ThemeHelper.TextSecondary,
                Location = new Point(22, y),
                AutoSize = true
            };
            this.Controls.Add(subtitleLabel);
            y += 30;

            // Versão
            string version = Assembly.GetExecutingAssembly().GetName().Version?.ToString() ?? "1.0.0";
            var versionLabel = new Label
            {
                Text = $"Versão {version}",
                Font = ThemeHelper.FontBold,
                ForeColor = ThemeHelper.TextPrimary,
                Location = new Point(22, y),
                AutoSize = true
            };
            this.Controls.Add(versionLabel);
            y += 30;

            // Separador
            var separator = new Panel
            {
                Location = new Point(20, y),
                Size = new Size(350, 1),
                BackColor = ThemeHelper.Border
            };
            this.Controls.Add(separator);
            y += 15;

            // Créditos de bibliotecas
            var creditsLabel = new Label
            {
                Text = "Bibliotecas utilizadas:",
                Font = ThemeHelper.FontBold,
                ForeColor = ThemeHelper.TextSecondary,
                Location = new Point(22, y),
                AutoSize = true
            };
            this.Controls.Add(creditsLabel);
            y += 22;

            string[] libraries = new string[]
            {
                "• NAudio 2.2.1 — Processamento de áudio",
                "• LibVLCSharp 3.9.2 — Reprodução de vídeo",
                "• FFMpegCore 5.1.0 — Análise de mídia",
                "• SQLite + Dapper — Persistência de dados",
                "• .NET 8 Windows Forms — Interface gráfica"
            };

            foreach (var lib in libraries)
            {
                var libLabel = new Label
                {
                    Text = lib,
                    Font = ThemeHelper.FontSmall,
                    ForeColor = ThemeHelper.TextMuted,
                    Location = new Point(22, y),
                    AutoSize = true
                };
                this.Controls.Add(libLabel);
                y += 18;
            }

            y += 10;

            // Botão fechar
            var closeButton = new Button
            {
                Text = "Fechar",
                Location = new Point(150, y),
                Size = new Size(100, 32)
            };
            ThemeHelper.StyleButton(closeButton);
            closeButton.Click += (s, e) => this.Close();
            this.Controls.Add(closeButton);
            this.CancelButton = closeButton;
        }
    }
}
