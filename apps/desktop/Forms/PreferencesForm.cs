using System;
using System.Drawing;
using System.Windows.Forms;
using Eldoradio.Helpers;

namespace Eldoradio.Forms
{
    /// <summary>
    /// Formulário de preferências do aplicativo com abas organizadas.
    /// </summary>
    public class PreferencesForm : Form
    {
        private TabControl tabControl = null!;
        private TextBox mediaDirectoryTextBox = null!;
        private TrackBar crossfadeTrackBar = null!;
        private Label crossfadeValueLabel = null!;
        private CheckBox autoReconnectCheckBox = null!;
        private NumericUpDown reconnectTimeoutNumeric = null!;
        private CheckBox startMaximizedCheckBox = null!;

        /// <summary>Disparado quando configurações são salvas.</summary>
        public event EventHandler? SettingsSaved;

        public PreferencesForm()
        {
            InitializeComponent();
        }

        private void InitializeComponent()
        {
            this.Text = "Preferências";
            this.Size = new Size(500, 400);
            this.StartPosition = FormStartPosition.CenterParent;
            this.FormBorderStyle = FormBorderStyle.FixedDialog;
            this.MaximizeBox = false;
            this.MinimizeBox = false;
            this.BackColor = ThemeHelper.SurfaceLight;
            this.ForeColor = ThemeHelper.TextPrimary;
            this.Font = ThemeHelper.FontNormal;

            // TabControl
            tabControl = new TabControl
            {
                Location = new Point(10, 10),
                Size = new Size(470, 305)
            };
            ThemeHelper.StyleTabControl(tabControl);

            // === Aba Geral ===
            var generalTab = new TabPage("Geral")
            {
                BackColor = ThemeHelper.Surface,
                ForeColor = ThemeHelper.TextPrimary,
                Padding = new Padding(15)
            };

            int y = 20;
            AddLabel(generalTab, "Diretório de mídia:", 15, y);
            mediaDirectoryTextBox = new TextBox
            {
                Location = new Point(15, y + 22),
                Width = 340
            };
            ThemeHelper.StyleTextBox(mediaDirectoryTextBox);
            generalTab.Controls.Add(mediaDirectoryTextBox);

            var browseButton = new Button
            {
                Text = "...",
                Location = new Point(360, y + 20),
                Size = new Size(40, 27)
            };
            ThemeHelper.StyleButton(browseButton);
            browseButton.Click += (s, e) =>
            {
                using var fbd = new FolderBrowserDialog();
                if (fbd.ShowDialog() == DialogResult.OK)
                    mediaDirectoryTextBox.Text = fbd.SelectedPath;
            };
            generalTab.Controls.Add(browseButton);
            y += 60;

            startMaximizedCheckBox = new CheckBox
            {
                Text = "Iniciar maximizado",
                Location = new Point(15, y),
                AutoSize = true,
                Checked = true,
                ForeColor = ThemeHelper.TextPrimary
            };
            generalTab.Controls.Add(startMaximizedCheckBox);

            tabControl.TabPages.Add(generalTab);

            // === Aba Áudio ===
            var audioTab = new TabPage("Áudio")
            {
                BackColor = ThemeHelper.Surface,
                ForeColor = ThemeHelper.TextPrimary,
                Padding = new Padding(15)
            };

            y = 20;
            AddLabel(audioTab, "Duração do crossfade (segundos):", 15, y);
            y += 22;

            crossfadeTrackBar = new TrackBar
            {
                Location = new Point(15, y),
                Width = 300,
                Minimum = 0,
                Maximum = 10,
                Value = 3,
                TickFrequency = 1,
                BackColor = ThemeHelper.Surface
            };
            crossfadeTrackBar.ValueChanged += (s, e) =>
            {
                crossfadeValueLabel.Text = $"{crossfadeTrackBar.Value}s";
            };
            audioTab.Controls.Add(crossfadeTrackBar);

            crossfadeValueLabel = new Label
            {
                Text = "3s",
                Location = new Point(320, y + 5),
                AutoSize = true,
                ForeColor = ThemeHelper.AccentGreen,
                Font = ThemeHelper.FontBold
            };
            audioTab.Controls.Add(crossfadeValueLabel);

            tabControl.TabPages.Add(audioTab);

            // === Aba Streaming ===
            var streamingTab = new TabPage("Streaming")
            {
                BackColor = ThemeHelper.Surface,
                ForeColor = ThemeHelper.TextPrimary,
                Padding = new Padding(15)
            };

            y = 20;
            autoReconnectCheckBox = new CheckBox
            {
                Text = "Reconexão automática em caso de queda",
                Location = new Point(15, y),
                AutoSize = true,
                Checked = true,
                ForeColor = ThemeHelper.TextPrimary
            };
            streamingTab.Controls.Add(autoReconnectCheckBox);
            y += 30;

            AddLabel(streamingTab, "Timeout de reconexão (segundos):", 15, y);
            reconnectTimeoutNumeric = new NumericUpDown
            {
                Location = new Point(250, y),
                Width = 80,
                Minimum = 5,
                Maximum = 300,
                Value = 30,
                BackColor = ThemeHelper.SurfaceHover,
                ForeColor = ThemeHelper.TextPrimary
            };
            streamingTab.Controls.Add(reconnectTimeoutNumeric);

            tabControl.TabPages.Add(streamingTab);

            this.Controls.Add(tabControl);

            // Botões
            var saveButton = new Button
            {
                Text = "Salvar",
                Location = new Point(290, 325),
                Size = new Size(90, 32)
            };
            ThemeHelper.StyleButton(saveButton, true);
            saveButton.BackColor = ThemeHelper.AccentGreen;
            saveButton.Click += SaveButton_Click;
            this.Controls.Add(saveButton);
            this.AcceptButton = saveButton;

            var cancelButton = new Button
            {
                Text = "Cancelar",
                Location = new Point(390, 325),
                Size = new Size(90, 32)
            };
            ThemeHelper.StyleButton(cancelButton);
            cancelButton.Click += (s, e) => this.DialogResult = DialogResult.Cancel;
            this.Controls.Add(cancelButton);
            this.CancelButton = cancelButton;
        }

        /// <summary>
        /// Carrega as configurações atuais nos controles.
        /// </summary>
        public void LoadSettings(string mediaDir, int crossfade, bool autoReconnect, 
                                  int reconnectTimeout, bool startMaximized)
        {
            mediaDirectoryTextBox.Text = mediaDir;
            crossfadeTrackBar.Value = Math.Clamp(crossfade, 0, 10);
            crossfadeValueLabel.Text = $"{crossfadeTrackBar.Value}s";
            autoReconnectCheckBox.Checked = autoReconnect;
            reconnectTimeoutNumeric.Value = Math.Clamp(reconnectTimeout, 5, 300);
            startMaximizedCheckBox.Checked = startMaximized;
        }

        // Getters para valores
        public string MediaDirectory => mediaDirectoryTextBox.Text;
        public int CrossfadeDuration => crossfadeTrackBar.Value;
        public bool AutoReconnect => autoReconnectCheckBox.Checked;
        public int ReconnectTimeout => (int)reconnectTimeoutNumeric.Value;
        public bool StartMaximized => startMaximizedCheckBox.Checked;

        private void SaveButton_Click(object? sender, EventArgs e)
        {
            SettingsSaved?.Invoke(this, EventArgs.Empty);
            this.DialogResult = DialogResult.OK;
        }

        private Label AddLabel(Control parent, string text, int x, int y)
        {
            var lbl = new Label
            {
                Text = text,
                Location = new Point(x, y),
                AutoSize = true,
                ForeColor = ThemeHelper.TextSecondary
            };
            parent.Controls.Add(lbl);
            return lbl;
        }
    }
}
