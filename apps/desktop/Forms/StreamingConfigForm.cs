using System;
using System.Collections.Generic;
using System.Drawing;
using System.Windows.Forms;
using Eldoradio.Helpers;
using Eldoradio.Models;

namespace Eldoradio.Forms
{
    /// <summary>
    /// Formulário para configuração de serviços de streaming (Icecast/Shoutcast).
    /// Permite adicionar, editar, remover e testar conexões.
    /// </summary>
    public class StreamingConfigForm : Form
    {
        private ListView serviceListView = null!;
        private Button addButton = null!;
        private Button editButton = null!;
        private Button removeButton = null!;
        private Button testButton = null!;

        /// <summary>Lista de serviços após as alterações do usuário.</summary>
        public List<StreamingService> Services { get; private set; } = new();

        public StreamingConfigForm(List<StreamingService> existingServices)
        {
            Services = new List<StreamingService>(existingServices);
            InitializeComponent();
            RefreshList();
        }

        private void InitializeComponent()
        {
            this.Text = "Configuração de Streaming";
            this.Size = new Size(600, 400);
            this.StartPosition = FormStartPosition.CenterParent;
            this.FormBorderStyle = FormBorderStyle.FixedDialog;
            this.MaximizeBox = false;
            this.MinimizeBox = false;
            this.BackColor = ThemeHelper.SurfaceLight;
            this.ForeColor = ThemeHelper.TextPrimary;
            this.Font = ThemeHelper.FontNormal;

            // Lista de serviços
            serviceListView = new ListView
            {
                Location = new Point(10, 10),
                Size = new Size(460, 300),
                View = View.Details,
                FullRowSelect = true,
                GridLines = true
            };
            ThemeHelper.StyleListView(serviceListView);

            serviceListView.Columns.AddRange(new ColumnHeader[]
            {
                new ColumnHeader { Text = "Nome", Width = 120 },
                new ColumnHeader { Text = "Tipo", Width = 80 },
                new ColumnHeader { Text = "URL", Width = 140 },
                new ColumnHeader { Text = "Porta", Width = 50 },
                new ColumnHeader { Text = "Status", Width = 80 }
            });
            this.Controls.Add(serviceListView);

            // Botões
            int btnX = 480, btnY = 10;

            addButton = CreateButton("Adicionar", btnX, btnY);
            addButton.Click += AddButton_Click;
            btnY += 38;

            editButton = CreateButton("Editar", btnX, btnY);
            editButton.Click += EditButton_Click;
            btnY += 38;

            removeButton = CreateButton("Remover", btnX, btnY);
            removeButton.Click += RemoveButton_Click;
            btnY += 50;

            testButton = CreateButton("Testar", btnX, btnY);
            testButton.BackColor = ThemeHelper.AccentGreen;
            testButton.Click += TestButton_Click;

            // Botão fechar
            var closeButton = new Button
            {
                Text = "Fechar",
                Location = new Point(480, 325),
                Size = new Size(100, 32)
            };
            ThemeHelper.StyleButton(closeButton);
            closeButton.Click += (s, e) => this.DialogResult = DialogResult.OK;
            this.Controls.Add(closeButton);
        }

        private Button CreateButton(string text, int x, int y)
        {
            var btn = new Button
            {
                Text = text,
                Location = new Point(x, y),
                Size = new Size(100, 30)
            };
            ThemeHelper.StyleButton(btn);
            this.Controls.Add(btn);
            return btn;
        }

        private void RefreshList()
        {
            serviceListView.Items.Clear();
            foreach (var svc in Services)
            {
                var item = new ListViewItem(new string[]
                {
                    svc.Name ?? "",
                    svc.ServerType ?? "",
                    svc.ServerUrl ?? "",
                    svc.Port.ToString(),
                    svc.Status ?? "Disconnected"
                });
                item.Tag = svc;
                serviceListView.Items.Add(item);
            }
        }

        private void AddButton_Click(object? sender, EventArgs e)
        {
            using var form = CreateServiceEditForm(null);
            if (form.ShowDialog(this) == DialogResult.OK && form.Tag is StreamingService svc)
            {
                Services.Add(svc);
                RefreshList();
            }
        }

        private void EditButton_Click(object? sender, EventArgs e)
        {
            if (serviceListView.SelectedIndices.Count == 0) return;
            int idx = serviceListView.SelectedIndices[0];

            using var form = CreateServiceEditForm(Services[idx]);
            if (form.ShowDialog(this) == DialogResult.OK && form.Tag is StreamingService svc)
            {
                Services[idx] = svc;
                RefreshList();
            }
        }

        private void RemoveButton_Click(object? sender, EventArgs e)
        {
            if (serviceListView.SelectedIndices.Count == 0) return;
            int idx = serviceListView.SelectedIndices[0];

            if (MessageBox.Show($"Remover '{Services[idx].Name}'?", "Confirmar",
                MessageBoxButtons.YesNo, MessageBoxIcon.Question) == DialogResult.Yes)
            {
                Services.RemoveAt(idx);
                RefreshList();
            }
        }

        private void TestButton_Click(object? sender, EventArgs e)
        {
            MessageBox.Show("Teste de conexão será implementado com o StreamingManager.",
                "Teste", MessageBoxButtons.OK, MessageBoxIcon.Information);
        }

        /// <summary>
        /// Cria um formulário inline para editar um serviço de streaming.
        /// </summary>
        private Form CreateServiceEditForm(StreamingService? existing)
        {
            var form = ThemeHelper.CreateDialogForm(
                existing != null ? "Editar Serviço" : "Novo Serviço",
                new Size(400, 360));

            int y = 15, labelX = 15, controlX = 120, controlWidth = 245;

            var nameBox = AddField(form, "Nome:", labelX, controlX, ref y, controlWidth);
            var typeBox = new ComboBox
            {
                Location = new Point(controlX, y),
                Width = controlWidth,
                DropDownStyle = ComboBoxStyle.DropDownList
            };
            ThemeHelper.StyleComboBox(typeBox);
            typeBox.Items.AddRange(new string[] { "Icecast", "Shoutcast", "RTMP" });
            typeBox.SelectedIndex = 0;
            AddLabel(form, "Tipo:", labelX, y);
            form.Controls.Add(typeBox);
            y += 32;

            var urlBox = AddField(form, "URL:", labelX, controlX, ref y, controlWidth);
            var portBox = AddField(form, "Porta:", labelX, controlX, ref y, controlWidth);
            var mountBox = AddField(form, "Mount Point:", labelX, controlX, ref y, controlWidth);
            var userBox = AddField(form, "Usuário:", labelX, controlX, ref y, controlWidth);
            var passBox = AddField(form, "Senha:", labelX, controlX, ref y, controlWidth);
            passBox.UseSystemPasswordChar = true;
            var bitrateBox = AddField(form, "Bitrate:", labelX, controlX, ref y, controlWidth);

            // Carregar dados existentes
            if (existing != null)
            {
                nameBox.Text = existing.Name;
                typeBox.SelectedItem = existing.ServerType;
                urlBox.Text = existing.ServerUrl;
                portBox.Text = existing.Port.ToString();
                mountBox.Text = existing.MountPoint;
                userBox.Text = existing.Username;
                passBox.Text = existing.Password;
                bitrateBox.Text = existing.Bitrate.ToString();
            }
            else
            {
                portBox.Text = "8000";
                bitrateBox.Text = "128";
            }

            var okBtn = new Button { Text = "OK", Location = new Point(controlX, y + 5), Size = new Size(90, 30) };
            ThemeHelper.StyleButton(okBtn, true);
            okBtn.BackColor = ThemeHelper.AccentGreen;
            okBtn.Click += (s, e) =>
            {
                var svc = existing ?? new StreamingService();
                svc.Name = nameBox.Text;
                svc.ServerType = typeBox.SelectedItem?.ToString() ?? "Icecast";
                svc.ServerUrl = urlBox.Text;
                int.TryParse(portBox.Text, out int port);
                svc.Port = port > 0 ? port : 8000;
                svc.MountPoint = mountBox.Text;
                svc.Username = userBox.Text;
                svc.Password = passBox.Text;
                int.TryParse(bitrateBox.Text, out int bitrate);
                svc.Bitrate = bitrate > 0 ? bitrate : 128;
                form.Tag = svc;
                form.DialogResult = DialogResult.OK;
            };
            form.Controls.Add(okBtn);

            var cancelBtn = new Button { Text = "Cancelar", Location = new Point(controlX + 100, y + 5), Size = new Size(90, 30) };
            ThemeHelper.StyleButton(cancelBtn);
            cancelBtn.Click += (s, e) => form.DialogResult = DialogResult.Cancel;
            form.Controls.Add(cancelBtn);

            return form;
        }

        private TextBox AddField(Form form, string label, int labelX, int controlX, ref int y, int width)
        {
            AddLabel(form, label, labelX, y);
            var txt = new TextBox { Location = new Point(controlX, y), Width = width };
            ThemeHelper.StyleTextBox(txt);
            form.Controls.Add(txt);
            y += 32;
            return txt;
        }

        private void AddLabel(Form form, string text, int x, int y)
        {
            var lbl = new Label
            {
                Text = text,
                Location = new Point(x, y + 3),
                AutoSize = true,
                ForeColor = ThemeHelper.TextSecondary
            };
            form.Controls.Add(lbl);
        }
    }
}
