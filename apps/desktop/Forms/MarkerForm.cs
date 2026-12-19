using System;
using System.Drawing;
using System.Windows.Forms;
using Eldoradio.Helpers;
using Eldoradio.Models;
using Eldoradio.Models.Enums;

namespace Eldoradio.Forms
{
    /// <summary>
    /// Formulário para criar ou editar um marcador na timeline.
    /// Extraído da MainForm para separação de responsabilidades.
    /// </summary>
    public class MarkerForm : Form
    {
        private TextBox nameTextBox = null!;
        private TextBox descriptionTextBox = null!;
        private ComboBox typeComboBox = null!;
        private Button colorButton = null!;
        private Label positionLabel = null!;
        private Color selectedColor = Color.Red;

        /// <summary>
        /// O marcador resultante (preenchido após OK).
        /// </summary>
        public MediaMarker? ResultMarker { get; private set; }

        private readonly double currentPosition;
        private readonly MediaMarker? existingMarker;

        /// <summary>
        /// Cria o formulário para um novo marcador na posição especificada.
        /// </summary>
        public MarkerForm(double position)
        {
            this.currentPosition = position;
            this.existingMarker = null;
            InitializeComponent();
            UpdatePositionDisplay();
        }

        /// <summary>
        /// Cria o formulário para editar um marcador existente.
        /// </summary>
        public MarkerForm(MediaMarker marker)
        {
            this.currentPosition = marker.Position;
            this.existingMarker = marker;
            InitializeComponent();
            LoadMarker(marker);
        }

        private void InitializeComponent()
        {
            // Configuração do formulário
            bool isEdit = existingMarker != null;
            this.Text = isEdit ? "Editar Marcador" : "Adicionar Marcador";
            this.Size = new Size(380, 310);
            this.StartPosition = FormStartPosition.CenterParent;
            this.FormBorderStyle = FormBorderStyle.FixedDialog;
            this.MaximizeBox = false;
            this.MinimizeBox = false;
            this.BackColor = ThemeHelper.SurfaceLight;
            this.ForeColor = ThemeHelper.TextPrimary;
            this.Font = ThemeHelper.FontNormal;
            this.AcceptButton = null; // Será definido depois

            int labelX = 15;
            int controlX = 120;
            int controlWidth = 230;
            int y = 15;
            int rowHeight = 35;

            // Posição (somente leitura)
            var posLabel = new Label
            {
                Text = "Posição:",
                Location = new Point(labelX, y + 3),
                AutoSize = true,
                ForeColor = ThemeHelper.TextSecondary
            };
            this.Controls.Add(posLabel);

            positionLabel = new Label
            {
                Text = "",
                Location = new Point(controlX, y + 3),
                AutoSize = true,
                ForeColor = ThemeHelper.AccentGreen,
                Font = ThemeHelper.FontBold
            };
            this.Controls.Add(positionLabel);
            y += rowHeight;

            // Nome
            var nameLabel = new Label
            {
                Text = "Nome:",
                Location = new Point(labelX, y + 3),
                AutoSize = true,
                ForeColor = ThemeHelper.TextSecondary
            };
            this.Controls.Add(nameLabel);

            nameTextBox = new TextBox
            {
                Location = new Point(controlX, y),
                Width = controlWidth,
                BackColor = ThemeHelper.SurfaceHover,
                ForeColor = ThemeHelper.TextPrimary,
                BorderStyle = BorderStyle.FixedSingle,
                Font = ThemeHelper.FontNormal
            };
            this.Controls.Add(nameTextBox);
            y += rowHeight;

            // Descrição
            var descLabel = new Label
            {
                Text = "Descrição:",
                Location = new Point(labelX, y + 3),
                AutoSize = true,
                ForeColor = ThemeHelper.TextSecondary
            };
            this.Controls.Add(descLabel);

            descriptionTextBox = new TextBox
            {
                Location = new Point(controlX, y),
                Width = controlWidth,
                Height = 50,
                Multiline = true,
                BackColor = ThemeHelper.SurfaceHover,
                ForeColor = ThemeHelper.TextPrimary,
                BorderStyle = BorderStyle.FixedSingle,
                Font = ThemeHelper.FontNormal
            };
            this.Controls.Add(descriptionTextBox);
            y += 55;

            // Tipo
            var typeLabel = new Label
            {
                Text = "Tipo:",
                Location = new Point(labelX, y + 3),
                AutoSize = true,
                ForeColor = ThemeHelper.TextSecondary
            };
            this.Controls.Add(typeLabel);

            typeComboBox = new ComboBox
            {
                Location = new Point(controlX, y),
                Width = controlWidth,
                DropDownStyle = ComboBoxStyle.DropDownList,
                BackColor = ThemeHelper.SurfaceHover,
                ForeColor = ThemeHelper.TextPrimary,
                FlatStyle = FlatStyle.Flat,
                Font = ThemeHelper.FontNormal
            };
            typeComboBox.Items.AddRange(Enum.GetNames(typeof(MarkerType)));
            typeComboBox.SelectedIndex = 0;
            this.Controls.Add(typeComboBox);
            y += rowHeight;

            // Cor
            var colorLabel = new Label
            {
                Text = "Cor:",
                Location = new Point(labelX, y + 3),
                AutoSize = true,
                ForeColor = ThemeHelper.TextSecondary
            };
            this.Controls.Add(colorLabel);

            colorButton = new Button
            {
                Location = new Point(controlX, y),
                Size = new Size(controlWidth, 28),
                FlatStyle = FlatStyle.Flat,
                BackColor = selectedColor,
                Text = "Clique para alterar",
                ForeColor = Color.White,
                Font = ThemeHelper.FontSmall,
                Cursor = Cursors.Hand
            };
            colorButton.FlatAppearance.BorderColor = ThemeHelper.Border;
            colorButton.Click += (s, e) =>
            {
                using var colorDialog = new ColorDialog();
                colorDialog.Color = selectedColor;
                colorDialog.FullOpen = true;
                if (colorDialog.ShowDialog() == DialogResult.OK)
                {
                    selectedColor = colorDialog.Color;
                    colorButton.BackColor = selectedColor;
                }
            };
            this.Controls.Add(colorButton);
            y += rowHeight + 10;

            // Botões OK / Cancelar
            var okButton = new Button
            {
                Text = "OK",
                Location = new Point(controlX, y),
                Size = new Size(100, 32),
                FlatStyle = FlatStyle.Flat,
                BackColor = ThemeHelper.AccentGreen,
                ForeColor = Color.White,
                Font = ThemeHelper.FontBold,
                Cursor = Cursors.Hand
            };
            okButton.FlatAppearance.BorderSize = 0;
            okButton.Click += OkButton_Click;
            this.Controls.Add(okButton);
            this.AcceptButton = okButton;

            var cancelButton = new Button
            {
                Text = "Cancelar",
                Location = new Point(controlX + 110, y),
                Size = new Size(100, 32),
                FlatStyle = FlatStyle.Flat,
                BackColor = ThemeHelper.SurfaceHover,
                ForeColor = ThemeHelper.TextPrimary,
                Font = ThemeHelper.FontNormal,
                Cursor = Cursors.Hand
            };
            cancelButton.FlatAppearance.BorderSize = 0;
            cancelButton.Click += (s, e) => this.DialogResult = DialogResult.Cancel;
            this.Controls.Add(cancelButton);
            this.CancelButton = cancelButton;
        }

        private void UpdatePositionDisplay()
        {
            positionLabel.Text = TimeFormatter.Format(currentPosition);
        }

        private void LoadMarker(MediaMarker marker)
        {
            nameTextBox.Text = marker.Name;
            descriptionTextBox.Text = marker.Description;
            selectedColor = ColorTranslator.FromHtml(marker.Color);
            colorButton.BackColor = selectedColor;
            positionLabel.Text = TimeFormatter.Format(marker.Position);

            // Seleciona o tipo correto no ComboBox
            for (int i = 0; i < typeComboBox.Items.Count; i++)
            {
                if (typeComboBox.Items[i]?.ToString() == marker.Type.ToString())
                {
                    typeComboBox.SelectedIndex = i;
                    break;
                }
            }
        }

        private void OkButton_Click(object? sender, EventArgs e)
        {
            if (string.IsNullOrWhiteSpace(nameTextBox.Text))
            {
                MessageBox.Show("Digite um nome para o marcador.", "Aviso",
                    MessageBoxButtons.OK, MessageBoxIcon.Warning);
                nameTextBox.Focus();
                return;
            }

            ResultMarker = existingMarker ?? new MediaMarker();
            ResultMarker.Name = nameTextBox.Text.Trim();
            ResultMarker.Description = descriptionTextBox.Text.Trim();
            ResultMarker.Position = currentPosition;
            ResultMarker.Type = (MarkerType)Enum.Parse(typeof(MarkerType),
                typeComboBox.SelectedItem?.ToString() ?? "CuePoint");
            ResultMarker.Color = ColorTranslator.ToHtml(selectedColor);

            this.DialogResult = DialogResult.OK;
        }
    }
}
