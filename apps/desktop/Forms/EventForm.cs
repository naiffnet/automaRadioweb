using System;
using System.Drawing;
using System.Windows.Forms;
using Eldoradio.Helpers;
using Eldoradio.Models;
using Eldoradio.Models.Enums;

namespace Eldoradio.Forms
{
    /// <summary>
    /// Formulário para criar ou editar um evento agendado.
    /// </summary>
    public class EventForm : Form
    {
        private TextBox nameTextBox = null!;
        private ComboBox typeComboBox = null!;
        private DateTimePicker timePicker = null!;
        private CheckedListBox daysCheckedList = null!;
        private TextBox textContentBox = null!;
        private Button mediaSelectButton = null!;
        private Label mediaPathLabel = null!;
        private RadioButton enqueuePriority = null!;
        private RadioButton interruptPriority = null!;
        private CheckBox recurringCheckBox = null!;
        private CheckBox enabledCheckBox = null!;

        private string? selectedMediaPath = null;

        /// <summary>O evento resultante (preenchido após OK).</summary>
        public ScheduledEvent? ResultEvent { get; private set; }

        private readonly ScheduledEvent? existingEvent;

        public EventForm(ScheduledEvent? eventToEdit = null)
        {
            this.existingEvent = eventToEdit;
            InitializeComponent();
            if (eventToEdit != null) LoadEvent(eventToEdit);
        }

        private void InitializeComponent()
        {
            bool isEdit = existingEvent != null;
            this.Text = isEdit ? "Editar Evento" : "Novo Evento";
            this.Size = new Size(450, 460);
            this.StartPosition = FormStartPosition.CenterParent;
            this.FormBorderStyle = FormBorderStyle.FixedDialog;
            this.MaximizeBox = false;
            this.MinimizeBox = false;
            this.BackColor = ThemeHelper.SurfaceLight;
            this.ForeColor = ThemeHelper.TextPrimary;
            this.Font = ThemeHelper.FontNormal;

            int labelX = 15, controlX = 130, controlWidth = 280, y = 15, rowHeight = 35;

            // Nome
            AddLabel("Nome:", labelX, y);
            nameTextBox = AddTextBox(controlX, y, controlWidth);
            y += rowHeight;

            // Tipo
            AddLabel("Tipo:", labelX, y);
            typeComboBox = new ComboBox
            {
                Location = new Point(controlX, y),
                Width = controlWidth,
                DropDownStyle = ComboBoxStyle.DropDownList
            };
            ThemeHelper.StyleComboBox(typeComboBox);
            typeComboBox.Items.AddRange(new string[] { "Reproduzir Mídia", "Exibir Texto", "Executar Comando" });
            typeComboBox.SelectedIndex = 0;
            typeComboBox.SelectedIndexChanged += TypeComboBox_Changed;
            this.Controls.Add(typeComboBox);
            y += rowHeight;

            // Horário
            AddLabel("Horário:", labelX, y);
            timePicker = new DateTimePicker
            {
                Location = new Point(controlX, y),
                Width = controlWidth,
                Format = DateTimePickerFormat.Time,
                ShowUpDown = true,
                BackColor = ThemeHelper.SurfaceHover,
                ForeColor = ThemeHelper.TextPrimary
            };
            this.Controls.Add(timePicker);
            y += rowHeight;

            // Arquivo de mídia
            AddLabel("Arquivo:", labelX, y);
            mediaPathLabel = new Label
            {
                Text = "(nenhum selecionado)",
                Location = new Point(controlX, y + 3),
                Size = new Size(190, 20),
                ForeColor = ThemeHelper.TextMuted
            };
            this.Controls.Add(mediaPathLabel);

            mediaSelectButton = new Button
            {
                Text = "Selecionar...",
                Location = new Point(controlX + 195, y),
                Size = new Size(85, 25)
            };
            ThemeHelper.StyleButton(mediaSelectButton);
            mediaSelectButton.Click += (s, e) =>
            {
                using var ofd = new OpenFileDialog { Filter = FileHelper.MediaFilter };
                if (ofd.ShowDialog() == DialogResult.OK)
                {
                    selectedMediaPath = ofd.FileName;
                    mediaPathLabel.Text = System.IO.Path.GetFileName(ofd.FileName);
                    mediaPathLabel.ForeColor = ThemeHelper.TextPrimary;
                }
            };
            this.Controls.Add(mediaSelectButton);
            y += rowHeight;

            // Texto (para ShowText)
            AddLabel("Texto:", labelX, y);
            textContentBox = AddTextBox(controlX, y, controlWidth);
            textContentBox.Height = 50;
            textContentBox.Multiline = true;
            textContentBox.Visible = false;
            y += 55;

            // Dias da semana
            AddLabel("Dias:", labelX, y);
            daysCheckedList = new CheckedListBox
            {
                Location = new Point(controlX, y),
                Size = new Size(controlWidth, 55),
                BackColor = ThemeHelper.SurfaceHover,
                ForeColor = ThemeHelper.TextPrimary,
                BorderStyle = BorderStyle.FixedSingle,
                CheckOnClick = true,
                MultiColumn = true,
                ColumnWidth = 70
            };
            daysCheckedList.Items.AddRange(new string[] { "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom" });
            // Marcar todos por padrão
            for (int i = 0; i < 7; i++) daysCheckedList.SetItemChecked(i, true);
            this.Controls.Add(daysCheckedList);
            y += 60;

            // Prioridade
            AddLabel("Prioridade:", labelX, y);
            enqueuePriority = new RadioButton
            {
                Text = "Enfileirar",
                Location = new Point(controlX, y),
                AutoSize = true,
                Checked = true,
                ForeColor = ThemeHelper.TextPrimary
            };
            interruptPriority = new RadioButton
            {
                Text = "Interromper",
                Location = new Point(controlX + 120, y),
                AutoSize = true,
                ForeColor = ThemeHelper.TextPrimary
            };
            this.Controls.Add(enqueuePriority);
            this.Controls.Add(interruptPriority);
            y += 30;

            // Checkboxes
            recurringCheckBox = new CheckBox
            {
                Text = "Recorrente",
                Location = new Point(controlX, y),
                AutoSize = true,
                ForeColor = ThemeHelper.TextPrimary
            };
            enabledCheckBox = new CheckBox
            {
                Text = "Ativo",
                Location = new Point(controlX + 120, y),
                AutoSize = true,
                Checked = true,
                ForeColor = ThemeHelper.TextPrimary
            };
            this.Controls.Add(recurringCheckBox);
            this.Controls.Add(enabledCheckBox);
            y += 40;

            // Botões
            var okButton = new Button
            {
                Text = "Salvar",
                Location = new Point(controlX, y),
                Size = new Size(100, 32)
            };
            ThemeHelper.StyleButton(okButton, true);
            okButton.BackColor = ThemeHelper.AccentGreen;
            okButton.Click += OkButton_Click;
            this.Controls.Add(okButton);
            this.AcceptButton = okButton;

            var cancelButton = new Button
            {
                Text = "Cancelar",
                Location = new Point(controlX + 110, y),
                Size = new Size(100, 32)
            };
            ThemeHelper.StyleButton(cancelButton);
            cancelButton.Click += (s, e) => this.DialogResult = DialogResult.Cancel;
            this.Controls.Add(cancelButton);
            this.CancelButton = cancelButton;
        }

        private void TypeComboBox_Changed(object? sender, EventArgs e)
        {
            bool isMedia = typeComboBox.SelectedIndex == 0;
            bool isText = typeComboBox.SelectedIndex == 1;

            mediaSelectButton.Visible = isMedia;
            mediaPathLabel.Visible = isMedia;
            textContentBox.Visible = isText;
        }

        private void LoadEvent(ScheduledEvent evt)
        {
            nameTextBox.Text = evt.Name;
            typeComboBox.SelectedIndex = (int)evt.Type;
            if (TimeSpan.TryParse(evt.TriggerTime, out var ts))
                timePicker.Value = DateTime.Today.Add(ts);
            textContentBox.Text = evt.TextContent ?? "";
            enqueuePriority.Checked = evt.Priority == 0;
            interruptPriority.Checked = evt.Priority == 1;
            recurringCheckBox.Checked = evt.IsRecurring;
            enabledCheckBox.Checked = evt.IsEnabled;
        }

        private void OkButton_Click(object? sender, EventArgs e)
        {
            if (string.IsNullOrWhiteSpace(nameTextBox.Text))
            {
                MessageBox.Show("Digite um nome para o evento.", "Aviso",
                    MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }

            ResultEvent = existingEvent ?? new ScheduledEvent();
            ResultEvent.Name = nameTextBox.Text.Trim();
            ResultEvent.Type = (EventType)typeComboBox.SelectedIndex;
            ResultEvent.TriggerTime = timePicker.Value.ToString("HH:mm:ss");
            ResultEvent.TextContent = textContentBox.Text;
            ResultEvent.Priority = interruptPriority.Checked ? 1 : 0;
            ResultEvent.IsRecurring = recurringCheckBox.Checked;
            ResultEvent.IsEnabled = enabledCheckBox.Checked;

            // Dias selecionados
            var days = new System.Collections.Generic.List<string>();
            string[] dayKeys = { "mon", "tue", "wed", "thu", "fri", "sat", "sun" };
            for (int i = 0; i < daysCheckedList.Items.Count; i++)
            {
                if (daysCheckedList.GetItemChecked(i))
                    days.Add(dayKeys[i]);
            }
            ResultEvent.TriggerDays = $"[{string.Join(",", days.Select(d => $"\"{d}\""))}]";

            this.DialogResult = DialogResult.OK;
        }

        // Helpers
        private Label AddLabel(string text, int x, int y)
        {
            var lbl = new Label
            {
                Text = text,
                Location = new Point(x, y + 3),
                AutoSize = true,
                ForeColor = ThemeHelper.TextSecondary
            };
            this.Controls.Add(lbl);
            return lbl;
        }

        private TextBox AddTextBox(int x, int y, int width)
        {
            var txt = new TextBox
            {
                Location = new Point(x, y),
                Width = width
            };
            ThemeHelper.StyleTextBox(txt);
            this.Controls.Add(txt);
            return txt;
        }
    }
}
