using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Windows.Forms;
using Eldoradio.Helpers;
using Eldoradio.Models;

namespace Eldoradio.Controls
{
    /// <summary>
    /// Controle de Eventos Agendados com design de Studio Broadcast.
    /// Exibe a grade horária e contagem regressiva em cards visuais.
    /// </summary>
    public class EventListControl : UserControl
    {
        private ListView listView = null!;
        private Label headerLabel = null!;
        private Label badgeCountLabel = null!;
        private Panel headerPanel = null!;
        private Button addButton = null!;
        private ImageList rowSizerImageList = null!;
        private System.Windows.Forms.Timer countdownTimer = null!;
        private List<ScheduledEvent> events = new();

        public event EventHandler? AddEventRequested;
        public event EventHandler<ScheduledEvent>? EditEventRequested;
        public event EventHandler<int>? RemoveEventRequested;

        public EventListControl()
        {
            InitializeComponent();
            StartCountdown();
        }

        private void InitializeComponent()
        {
            this.BackColor = Color.FromArgb(16, 18, 26);
            this.Dock = DockStyle.Fill;

            // Cabeçalho com Estilo Glass Card
            headerPanel = new Panel
            {
                Dock = DockStyle.Top,
                Height = 44,
                BackColor = ThemeHelper.SurfaceCard,
                Padding = new Padding(12, 6, 10, 6)
            };
            headerPanel.Paint += (s, e) =>
            {
                var r = new Rectangle(0, 0, headerPanel.Width - 1, headerPanel.Height - 1);
                ThemeHelper.DrawGlassCard(e.Graphics, r, 6, ThemeHelper.SurfaceLight, ThemeHelper.SurfaceCard, ThemeHelper.BorderLight, 1f);
            };

            var titleFlow = new FlowLayoutPanel
            {
                Dock = DockStyle.Left,
                AutoSize = true,
                FlowDirection = FlowDirection.LeftToRight,
                WrapContents = false,
                BackColor = Color.Transparent
            };

            headerLabel = new Label
            {
                Text = "GRADE DE EVENTOS",
                ForeColor = ThemeHelper.TextPrimary,
                Font = new Font("Segoe UI", 9f, FontStyle.Bold),
                TextAlign = ContentAlignment.MiddleLeft,
                AutoSize = true,
                Margin = new Padding(0, 7, 6, 0)
            };

            badgeCountLabel = new Label
            {
                Text = "0",
                ForeColor = ThemeHelper.StudioAmber,
                BackColor = Color.FromArgb(48, 34, 10),
                Font = new Font("Segoe UI", 7.5f, FontStyle.Bold),
                TextAlign = ContentAlignment.MiddleCenter,
                Padding = new Padding(8, 2, 8, 2),
                AutoSize = true,
                Margin = new Padding(0, 6, 4, 0)
            };

            titleFlow.Controls.AddRange(new Control[] { headerLabel, badgeCountLabel });

            addButton = new Button
            {
                Text = "+ Agendar",
                Height = 28,
                Dock = DockStyle.Right,
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(16, 44, 28),
                ForeColor = ThemeHelper.NeonGreen,
                Font = new Font("Segoe UI", 8f, FontStyle.Bold),
                Cursor = Cursors.Hand,
                Padding = new Padding(10, 0, 10, 0),
                AutoSize = true
            };
            addButton.FlatAppearance.BorderColor = ThemeHelper.NeonGreen;
            addButton.Click += (s, e) => AddEventRequested?.Invoke(this, EventArgs.Empty);

            headerPanel.Controls.Add(titleFlow);
            headerPanel.Controls.Add(addButton);

            rowSizerImageList = new ImageList { ImageSize = new Size(1, 36) };

            // ListView
            listView = new ListView
            {
                Dock = DockStyle.Fill,
                View = View.Details,
                FullRowSelect = true,
                GridLines = false,
                HeaderStyle = ColumnHeaderStyle.Nonclickable,
                BackColor = Color.FromArgb(16, 18, 26),
                ForeColor = Color.White,
                BorderStyle = BorderStyle.None,
                Font = new Font("Segoe UI", 9f),
                OwnerDraw = true,
                SmallImageList = rowSizerImageList
            };

            listView.Columns.AddRange(new ColumnHeader[]
            {
                new ColumnHeader { Text = "HORÁRIO", Width = 75 },
                new ColumnHeader { Text = "EVENTO", Width = 160 },
                new ColumnHeader { Text = "CONTAGEM", Width = 85 }
            });

            listView.Resize += (s, e) => AutoFitColumns();
            this.Resize += (s, e) => AutoFitColumns();

            listView.DoubleClick += (s, e) =>
            {
                if (listView.SelectedIndices.Count > 0)
                {
                    int idx = listView.SelectedIndices[0];
                    if (idx < events.Count)
                        EditEventRequested?.Invoke(this, events[idx]);
                }
            };

            listView.DrawColumnHeader += (s, e) =>
            {
                var g = e.Graphics;
                g.SmoothingMode = SmoothingMode.AntiAlias;
                g.TextRenderingHint = System.Drawing.Text.TextRenderingHint.ClearTypeGridFit;

                using var bgBrush = new SolidBrush(Color.FromArgb(20, 24, 34));
                using var borderPen = new Pen(Color.FromArgb(38, 46, 68), 1);
                using var textBrush = new SolidBrush(Color.FromArgb(140, 160, 195));
                using var font = new Font("Segoe UI", 8f, FontStyle.Bold);

                e.Graphics.FillRectangle(bgBrush, e.Bounds);
                e.Graphics.DrawLine(borderPen, e.Bounds.Left, e.Bounds.Bottom - 1, e.Bounds.Right, e.Bounds.Bottom - 1);

                if (e.ColumnIndex > 0)
                {
                    using var divPen = new Pen(Color.FromArgb(32, 38, 54), 1);
                    g.DrawLine(divPen, e.Bounds.Left, e.Bounds.Top + 4, e.Bounds.Left, e.Bounds.Bottom - 5);
                }

                var sf = new StringFormat
                {
                    Alignment = (e.ColumnIndex == 1) ? StringAlignment.Near : StringAlignment.Center,
                    LineAlignment = StringAlignment.Center,
                    FormatFlags = StringFormatFlags.NoWrap,
                    Trimming = StringTrimming.EllipsisCharacter
                };

                int padLeft = (e.ColumnIndex == 1) ? 8 : 4;
                var rect = new Rectangle(e.Bounds.X + padLeft, e.Bounds.Y, e.Bounds.Width - (padLeft + 4), e.Bounds.Height);
                e.Graphics.DrawString(e.Header?.Text ?? "", font, textBrush, rect, sf);
            };

            listView.DrawItem += (s, e) => { };

            listView.DrawSubItem += (s, e) =>
            {
                if (e.Item == null) return;
                var g = e.Graphics;

                Color bgColor = (e.Item.Index % 2 == 0)
                    ? Color.FromArgb(18, 21, 30)
                    : Color.FromArgb(22, 25, 36);

                if (e.Item.Selected) bgColor = Color.FromArgb(30, 48, 75);

                using (var bgBrush = new SolidBrush(bgColor))
                {
                    g.FillRectangle(bgBrush, e.Bounds);
                }

                using (var linePen = new Pen(Color.FromArgb(28, 33, 46), 1))
                {
                    g.DrawLine(linePen, e.Bounds.Left, e.Bounds.Bottom - 1, e.Bounds.Right, e.Bounds.Bottom - 1);
                }

                if (e.ColumnIndex == 0) // Horário
                {
                    using var timeFont = new Font("Segoe UI", 8.5f, FontStyle.Bold);
                    using var timeBrush = new SolidBrush(Color.FromArgb(255, 179, 0));
                    g.DrawString(e.SubItem?.Text ?? "", timeFont, timeBrush, e.Bounds.X + 6, e.Bounds.Y + (e.Bounds.Height - 14) / 2);
                }
                else if (e.ColumnIndex == 1) // Nome do evento
                {
                    using var nameFont = new Font("Segoe UI", 8.5f, FontStyle.Regular);
                    using var nameBrush = new SolidBrush(Color.White);
                    g.DrawString(e.SubItem?.Text ?? "", nameFont, nameBrush, e.Bounds.X + 4, e.Bounds.Y + (e.Bounds.Height - 14) / 2);
                }
                else if (e.ColumnIndex == 2) // Contagem
                {
                    string cnt = e.SubItem?.Text ?? "";
                    int pillW = 68;
                    int pillH = 18;
                    int pillX = e.Bounds.X + 2;
                    int pillY = e.Bounds.Y + (e.Bounds.Height - pillH) / 2;

                    var badgeRect = new Rectangle(pillX, pillY, pillW, pillH);
                    using var path = ThemeHelper.CreateRoundedPath(badgeRect, 6);
                    using var badgeBgBrush = new SolidBrush(Color.FromArgb(48, 34, 10));
                    using var badgeBorderPen = new Pen(ThemeHelper.StudioAmber, 1);
                    using var badgeFont = new Font("Segoe UI", 7f, FontStyle.Bold);
                    using var badgeTextBrush = new SolidBrush(ThemeHelper.StudioAmber);

                    g.FillPath(badgeBgBrush, path);
                    g.DrawPath(badgeBorderPen, path);

                    var sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center };
                    g.DrawString(cnt, badgeFont, badgeTextBrush, badgeRect, sf);
                }
            };

            // Menu de contexto
            var contextMenu = new ContextMenuStrip();
            contextMenu.BackColor = Color.FromArgb(28, 34, 48);
            contextMenu.ForeColor = Color.White;

            var editItem = new ToolStripMenuItem("✏ Editar Evento");
            editItem.Click += (s, e) =>
            {
                if (listView.SelectedIndices.Count > 0)
                {
                    int idx = listView.SelectedIndices[0];
                    if (idx < events.Count)
                        EditEventRequested?.Invoke(this, events[idx]);
                }
            };

            var removeItem = new ToolStripMenuItem("✕ Remover Evento");
            removeItem.Click += (s, e) =>
            {
                if (listView.SelectedIndices.Count > 0)
                {
                    int idx = listView.SelectedIndices[0];
                    if (idx < events.Count)
                        RemoveEventRequested?.Invoke(this, events[idx].Id);
                }
            };

            contextMenu.Items.AddRange(new ToolStripItem[] { editItem, removeItem });
            listView.ContextMenuStrip = contextMenu;

            this.Controls.Add(listView);
            this.Controls.Add(headerPanel);
        }

        protected override void OnHandleCreated(EventArgs e)
        {
            base.OnHandleCreated(e);
            AutoFitColumns();
        }

        private bool isAutoFitting = false;
        private void AutoFitColumns()
        {
            if (isAutoFitting || listView == null || listView.Columns.Count < 3) return;
            try
            {
                isAutoFitting = true;
                int col0 = 75; // HORÁRIO
                int col2 = 85; // CONTAGEM
                int fixedWidth = col0 + col2;

                listView.Columns[0].Width = col0;
                listView.Columns[2].Width = col2;

                int availableWidth = listView.ClientSize.Width - fixedWidth;
                listView.Columns[1].Width = Math.Max(100, availableWidth);
            }
            finally
            {
                isAutoFitting = false;
            }
        }

        public void LoadEvents(List<ScheduledEvent> eventList)
        {
            events = eventList ?? new List<ScheduledEvent>();
            badgeCountLabel.Text = events.Count.ToString();
            RefreshList();
            AutoFitColumns();
        }

        private void StartCountdown()
        {
            countdownTimer = new System.Windows.Forms.Timer { Interval = 1000 };
            countdownTimer.Tick += (s, e) => UpdateCountdowns();
            countdownTimer.Start();
        }

        private void RefreshList()
        {
            listView.BeginUpdate();
            listView.Items.Clear();

            var now = DateTime.Now.TimeOfDay;

            foreach (var ev in events)
            {
                string timeStr = ev.TriggerTimeSpan.ToString(@"hh\:mm");
                string countdownStr = CalculateCountdown(ev.TriggerTimeSpan, now);

                var item = new ListViewItem(new string[] { timeStr, ev.Name, countdownStr });
                item.Tag = ev;
                listView.Items.Add(item);
            }

            listView.EndUpdate();
        }

        private void UpdateCountdowns()
        {
            var now = DateTime.Now.TimeOfDay;

            for (int i = 0; i < listView.Items.Count && i < events.Count; i++)
            {
                string countdown = CalculateCountdown(events[i].TriggerTimeSpan, now);
                if (listView.Items[i].SubItems.Count > 2)
                    listView.Items[i].SubItems[2].Text = countdown;
            }
        }

        private static string CalculateCountdown(TimeSpan eventTime, TimeSpan now)
        {
            var diff = eventTime - now;
            if (diff < TimeSpan.Zero)
                diff += TimeSpan.FromDays(1);

            if (diff.TotalHours >= 1)
                return $"{(int)diff.TotalHours}h {diff.Minutes:D2}m";
            if (diff.TotalMinutes >= 1)
                return $"{diff.Minutes}m {diff.Seconds:D2}s";
            return $"{diff.Seconds}s";
        }

        protected override void Dispose(bool disposing)
        {
            if (disposing)
            {
                countdownTimer?.Stop();
                countdownTimer?.Dispose();
            }
            base.Dispose(disposing);
        }
    }
}
