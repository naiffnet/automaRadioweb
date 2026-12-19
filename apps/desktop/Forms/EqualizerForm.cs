using System;
using System.Drawing;
using System.Windows.Forms;
using Eldoradio.Helpers;
using Eldoradio.Services;

namespace Eldoradio.Forms
{
    /// <summary>
    /// Formulário do equalizador de 10 bandas com presets.
    /// Extraído da MainForm para separação de responsabilidades.
    /// </summary>
    public class EqualizerForm : Form
    {
        private readonly AudioManager audioManager;
        private readonly TrackBar[] bandTrackBars;
        private readonly Label[] bandLabels;
        private readonly Label[] gainLabels;
        private CheckBox enableCheckBox = null!;

        public EqualizerForm(AudioManager audioManager)
        {
            this.audioManager = audioManager;

            var bands = audioManager.GetEqualizerBands();
            int bandCount = bands?.Length ?? 10;
            bandTrackBars = new TrackBar[bandCount];
            bandLabels = new Label[bandCount];
            gainLabels = new Label[bandCount];

            InitializeComponent();
            LoadCurrentValues();
        }

        private void InitializeComponent()
        {
            // Configuração do formulário
            this.Text = "Equalizador";
            this.Size = new Size(560, 380);
            this.StartPosition = FormStartPosition.CenterParent;
            this.FormBorderStyle = FormBorderStyle.FixedDialog;
            this.MaximizeBox = false;
            this.MinimizeBox = false;
            this.BackColor = ThemeHelper.SurfaceLight;
            this.ForeColor = ThemeHelper.TextPrimary;
            this.Font = ThemeHelper.FontNormal;

            // Título
            var titleLabel = new Label
            {
                Text = "🎛️ Equalizador",
                Font = ThemeHelper.FontXLarge,
                ForeColor = ThemeHelper.AccentGreen,
                Location = new Point(15, 10),
                AutoSize = true
            };
            this.Controls.Add(titleLabel);

            // Checkbox para ativar/desativar
            enableCheckBox = new CheckBox
            {
                Text = "Ativar Equalizador",
                Checked = true,
                Location = new Point(200, 15),
                AutoSize = true,
                ForeColor = ThemeHelper.TextPrimary,
                Font = ThemeHelper.FontNormal
            };
            enableCheckBox.CheckedChanged += EnableCheckBox_CheckedChanged;
            this.Controls.Add(enableCheckBox);

            // Painel das bandas
            var bandsPanel = new Panel
            {
                Location = new Point(10, 45),
                Size = new Size(535, 230),
                BackColor = ThemeHelper.Surface,
                BorderStyle = BorderStyle.FixedSingle
            };
            this.Controls.Add(bandsPanel);

            // Cria controles para cada banda
            var bands = audioManager.GetEqualizerBands();
            if (bands != null)
            {
                int x = 15;
                int spacing = 50;

                // Labels de referência de gain
                var plusLabel = new Label
                {
                    Text = "+10 dB",
                    Location = new Point(x - 10, 5),
                    AutoSize = true,
                    ForeColor = ThemeHelper.TextMuted,
                    Font = ThemeHelper.FontSmall
                };
                bandsPanel.Controls.Add(plusLabel);

                var zeroLabel = new Label
                {
                    Text = "  0 dB",
                    Location = new Point(x - 10, 90),
                    AutoSize = true,
                    ForeColor = ThemeHelper.TextMuted,
                    Font = ThemeHelper.FontSmall
                };
                bandsPanel.Controls.Add(zeroLabel);

                var minusLabel = new Label
                {
                    Text = "-10 dB",
                    Location = new Point(x - 10, 175),
                    AutoSize = true,
                    ForeColor = ThemeHelper.TextMuted,
                    Font = ThemeHelper.FontSmall
                };
                bandsPanel.Controls.Add(minusLabel);

                x = 60; // Offset após labels de referência

                for (int i = 0; i < bands.Length; i++)
                {
                    var band = bands[i];

                    // Gain label (valor atual)
                    gainLabels[i] = new Label
                    {
                        Text = "0",
                        Location = new Point(x + 5, 5),
                        Size = new Size(30, 15),
                        ForeColor = ThemeHelper.AccentGreen,
                        Font = ThemeHelper.FontSmall,
                        TextAlign = ContentAlignment.MiddleCenter
                    };
                    bandsPanel.Controls.Add(gainLabels[i]);

                    // TrackBar vertical para cada banda
                    bandTrackBars[i] = new TrackBar
                    {
                        Location = new Point(x, 20),
                        Size = new Size(40, 160),
                        Orientation = Orientation.Vertical,
                        Minimum = -10,
                        Maximum = 10,
                        Value = (int)band.Gain,
                        TickStyle = TickStyle.Both,
                        TickFrequency = 2,
                        Tag = i,
                        BackColor = ThemeHelper.Surface
                    };

                    int bandIndex = i; // Captura para closure
                    bandTrackBars[i].ValueChanged += (s, e) =>
                    {
                        if (s is TrackBar tb && tb.Tag is int idx)
                        {
                            audioManager.SetEqualizerBandGain(idx, tb.Value);
                            gainLabels[idx].Text = tb.Value.ToString("+0;-0;0");
                            gainLabels[idx].ForeColor = tb.Value > 0 
                                ? ThemeHelper.AccentGreen 
                                : tb.Value < 0 
                                    ? ThemeHelper.AccentRed 
                                    : ThemeHelper.TextSecondary;
                        }
                    };
                    bandsPanel.Controls.Add(bandTrackBars[i]);

                    // Label de frequência
                    string freqText = band.Frequency >= 1000
                        ? $"{band.Frequency / 1000}k"
                        : $"{(int)band.Frequency}";

                    bandLabels[i] = new Label
                    {
                        Text = freqText,
                        Location = new Point(x, 185),
                        Size = new Size(40, 20),
                        ForeColor = ThemeHelper.TextSecondary,
                        Font = ThemeHelper.FontSmall,
                        TextAlign = ContentAlignment.MiddleCenter
                    };
                    bandsPanel.Controls.Add(bandLabels[i]);

                    x += spacing;
                }

                // Label "Hz" 
                var hzLabel = new Label
                {
                    Text = "Hz",
                    Location = new Point(x + 5, 190),
                    AutoSize = true,
                    ForeColor = ThemeHelper.TextMuted,
                    Font = ThemeHelper.FontSmall
                };
                bandsPanel.Controls.Add(hzLabel);
            }

            // Painel de presets
            var presetsPanel = new Panel
            {
                Location = new Point(10, 285),
                Size = new Size(535, 45),
                BackColor = ThemeHelper.Surface,
                BorderStyle = BorderStyle.FixedSingle
            };
            this.Controls.Add(presetsPanel);

            var presetTitleLabel = new Label
            {
                Text = "Presets:",
                Location = new Point(10, 12),
                AutoSize = true,
                ForeColor = ThemeHelper.TextSecondary,
                Font = ThemeHelper.FontBold
            };
            presetsPanel.Controls.Add(presetTitleLabel);

            string[] presetNames = Enum.GetNames(typeof(EqualizerManager.EqualizerPreset));
            int presetX = 75;
            foreach (var preset in presetNames)
            {
                var button = new Button
                {
                    Text = preset,
                    Location = new Point(presetX, 8),
                    Size = new Size(62, 28),
                    FlatStyle = FlatStyle.Flat,
                    BackColor = ThemeHelper.SurfaceHover,
                    ForeColor = ThemeHelper.TextPrimary,
                    Font = ThemeHelper.FontSmall,
                    Cursor = Cursors.Hand
                };
                button.FlatAppearance.BorderColor = ThemeHelper.Border;
                button.FlatAppearance.BorderSize = 1;

                button.Click += (s, e) =>
                {
                    var presetEnum = (EqualizerManager.EqualizerPreset)Enum.Parse(
                        typeof(EqualizerManager.EqualizerPreset), button.Text);
                    audioManager.ApplyEqualizerPreset(presetEnum);
                    LoadCurrentValues();
                };

                presetsPanel.Controls.Add(button);
                presetX += 66;
            }
        }

        private void LoadCurrentValues()
        {
            var bands = audioManager.GetEqualizerBands();
            if (bands == null) return;

            for (int i = 0; i < bands.Length && i < bandTrackBars.Length; i++)
            {
                int value = (int)bands[i].Gain;
                bandTrackBars[i].Value = Math.Clamp(value, -10, 10);
                gainLabels[i].Text = value.ToString("+0;-0;0");
                gainLabels[i].ForeColor = value > 0
                    ? ThemeHelper.AccentGreen
                    : value < 0
                        ? ThemeHelper.AccentRed
                        : ThemeHelper.TextSecondary;
            }
        }

        private void EnableCheckBox_CheckedChanged(object? sender, EventArgs e)
        {
            audioManager.EnableEqualizer(enableCheckBox.Checked);

            foreach (var tb in bandTrackBars)
            {
                tb.Enabled = enableCheckBox.Checked;
            }
        }
    }
}
