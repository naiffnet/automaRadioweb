using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows.Forms;
using Eldoradio.Data;
using Eldoradio.Helpers;
using Eldoradio.Models;
using Eldoradio.Services;

namespace Eldoradio.Controls
{
    /// <summary>
    /// Módulo de Pesquisa e Biblioteca de Músicas no estilo RadioDJ (Search / Track Manager).
    /// Design moderno de console broadcast com busca instantânea, filtros e inserção rápida.
    /// </summary>
    public class LibrarySearchControl : UserControl
    {
        private TextBox searchTextBox = null!;
        private ComboBox categoryCombo = null!;
        private Button searchButton = null!;
        private Button importButton = null!;
        private ListView resultsListView = null!;
        private Button enqueueButton = null!;
        private Button playNowButton = null!;
        private Label statusCountLabel = null!;
        private System.Windows.Forms.Timer debounceTimer = null!;
        private ImageList rowSizerImageList = null!;
        private int hoveredIndex = -1;

        private DatabaseService? database;
        private List<MediaItem> currentResults = new();

        public event EventHandler<MediaItem>? TrackEnqueueRequested;
        public event EventHandler<MediaItem>? TrackPlayNowRequested;
        public event EventHandler? ImportRequested;

        public LibrarySearchControl()
        {
            InitializeComponent();
        }

        public void Initialize(DatabaseService db)
        {
            this.database = db;
            _ = ExecuteSearchAsync(string.Empty);
        }

        private void InitializeComponent()
        {
            this.BackColor = Color.FromArgb(14, 18, 28);
            this.Dock = DockStyle.Fill;
            this.Padding = new Padding(6);

            // 1. Painel Superior de Filtros e Busca (Estilo RadioDJ Search Bar Moderno)
            var topPanel = new Panel
            {
                Dock = DockStyle.Top,
                Height = 74,
                BackColor = ThemeHelper.SurfaceCard,
                Padding = new Padding(10, 8, 10, 8)
            };
            topPanel.Paint += (s, e) =>
            {
                var r = new Rectangle(0, 0, topPanel.Width - 1, topPanel.Height - 1);
                ThemeHelper.DrawGlassCard(e.Graphics, r, 8, ThemeHelper.SurfaceLight, ThemeHelper.SurfaceCard, ThemeHelper.BorderLight, 1f);
            };

            var searchRow = new Panel
            {
                Dock = DockStyle.Top,
                Height = 28,
                BackColor = Color.Transparent
            };

            searchTextBox = new TextBox
            {
                Dock = DockStyle.Fill,
                BackColor = ThemeHelper.SurfaceDark,
                ForeColor = ThemeHelper.TextPrimary,
                Font = new Font("Segoe UI", 9.5f),
                BorderStyle = BorderStyle.FixedSingle,
                PlaceholderText = "🔍 Buscar por título, artista, gênero ou tag..."
            };
            searchTextBox.TextChanged += (s, e) =>
            {
                debounceTimer.Stop();
                debounceTimer.Start();
            };
            searchTextBox.KeyDown += (s, e) =>
            {
                if (e.KeyCode == Keys.Enter)
                {
                    e.SuppressKeyPress = true;
                    _ = ExecuteSearchAsync(searchTextBox.Text);
                }
            };

            searchButton = new Button
            {
                Text = "Buscar",
                Dock = DockStyle.Right,
                Width = 80,
                FlatStyle = FlatStyle.Flat,
                BackColor = ThemeHelper.Accent,
                ForeColor = Color.White,
                Font = new Font("Segoe UI", 8.5f, FontStyle.Bold),
                Cursor = Cursors.Hand,
                Margin = new Padding(6, 0, 0, 0)
            };
            searchButton.FlatAppearance.BorderSize = 0;
            searchButton.Click += (s, e) => _ = ExecuteSearchAsync(searchTextBox.Text);

            searchRow.Controls.Add(searchTextBox);
            searchRow.Controls.Add(searchButton);

            var filterRow = new FlowLayoutPanel
            {
                Dock = DockStyle.Bottom,
                Height = 26,
                FlowDirection = FlowDirection.LeftToRight,
                BackColor = Color.Transparent,
                WrapContents = false,
                Margin = new Padding(0, 4, 0, 0)
            };

            var catLabel = new Label
            {
                Text = "Filtrar:",
                ForeColor = ThemeHelper.TextSecondary,
                Font = new Font("Segoe UI", 8f, FontStyle.Bold),
                AutoSize = true,
                Margin = new Padding(0, 4, 4, 0)
            };

            categoryCombo = new ComboBox
            {
                DropDownStyle = ComboBoxStyle.DropDownList,
                BackColor = ThemeHelper.SurfaceLight,
                ForeColor = ThemeHelper.TextPrimary,
                Font = new Font("Segoe UI", 8.5f),
                Width = 150,
                FlatStyle = FlatStyle.Flat
            };
            categoryCombo.Items.AddRange(new object[] { "Todas", "Músicas", "Vinhetas / Jingles", "Comerciais", "Efeitos Sonoros" });
            categoryCombo.SelectedIndex = 0;
            categoryCombo.SelectedIndexChanged += (s, e) => _ = ExecuteSearchAsync(searchTextBox.Text);

            importButton = new Button
            {
                Text = "📂 Importar Pasta...",
                Width = 145,
                Height = 24,
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(20, 36, 56),
                ForeColor = ThemeHelper.ElectricCyan,
                Font = new Font("Segoe UI", 8f, FontStyle.Bold),
                Cursor = Cursors.Hand,
                Margin = new Padding(8, 0, 0, 0)
            };
            importButton.FlatAppearance.BorderColor = Color.FromArgb(40, 80, 120);
            importButton.Click += (s, e) => ImportRequested?.Invoke(this, EventArgs.Empty);

            filterRow.Controls.AddRange(new Control[] { catLabel, categoryCombo, importButton });

            topPanel.Controls.Add(searchRow);
            topPanel.Controls.Add(filterRow);

            rowSizerImageList = new ImageList { ImageSize = new Size(1, 32) };

            // 2. Tabela de Resultados da Pesquisa com OwnerDraw Moderno
            resultsListView = new ListView
            {
                Dock = DockStyle.Fill,
                View = View.Details,
                FullRowSelect = true,
                MultiSelect = false,
                GridLines = false,
                BackColor = Color.FromArgb(12, 16, 26),
                ForeColor = Color.White,
                Font = new Font("Segoe UI", 9f),
                BorderStyle = BorderStyle.None,
                HideSelection = false,
                OwnerDraw = true,
                SmallImageList = rowSizerImageList
            };

            resultsListView.Columns.Add("Título", 190);
            resultsListView.Columns.Add("Artista", 140);
            resultsListView.Columns.Add("Duração", 75, HorizontalAlignment.Right);
            resultsListView.Columns.Add("Tipo", 85);

            resultsListView.DrawColumnHeader += (s, e) =>
            {
                var g = e.Graphics;
                g.SmoothingMode = SmoothingMode.AntiAlias;
                using var bg = new SolidBrush(Color.FromArgb(18, 24, 38));
                using var borderPen = new Pen(Color.FromArgb(32, 44, 68), 1);
                using var textBrush = new SolidBrush(Color.FromArgb(140, 165, 200));
                using var font = new Font("Segoe UI", 8f, FontStyle.Bold);

                g.FillRectangle(bg, e.Bounds);
                g.DrawLine(borderPen, e.Bounds.Left, e.Bounds.Bottom - 1, e.Bounds.Right, e.Bounds.Bottom - 1);
                var sf = new StringFormat
                {
                    LineAlignment = StringAlignment.Center,
                    Alignment = (e.ColumnIndex == 2) ? StringAlignment.Far : StringAlignment.Near
                };
                int pad = (e.ColumnIndex == 2) ? 10 : 8;
                var rect = new Rectangle(e.Bounds.X + (e.ColumnIndex == 2 ? 0 : pad), e.Bounds.Y, e.Bounds.Width - pad, e.Bounds.Height);
                g.DrawString(e.Header?.Text ?? "", font, textBrush, rect, sf);
            };

            resultsListView.DrawSubItem += (s, e) =>
            {
                if (e.Item == null) return;
                var g = e.Graphics;
                g.SmoothingMode = SmoothingMode.AntiAlias;

                bool isSelected = e.Item.Selected;
                bool isHovered = e.Item.Index == hoveredIndex;

                Color bg = isSelected
                    ? Color.FromArgb(28, 48, 80)
                    : (isHovered ? Color.FromArgb(24, 32, 50) : (e.Item.Index % 2 == 0 ? Color.FromArgb(14, 18, 28) : Color.FromArgb(17, 22, 35)));

                using (var bgBrush = new SolidBrush(bg))
                {
                    g.FillRectangle(bgBrush, e.Bounds);
                }

                using (var linePen = new Pen(Color.FromArgb(22, 28, 44), 1))
                {
                    g.DrawLine(linePen, e.Bounds.Left, e.Bounds.Bottom - 1, e.Bounds.Right, e.Bounds.Bottom - 1);
                }

                if (e.ColumnIndex == 0) // Título
                {
                    using var font = new Font("Segoe UI", 9f, FontStyle.Bold);
                    using var brush = new SolidBrush(Color.White);
                    var rect = new Rectangle(e.Bounds.X + 8, e.Bounds.Y, e.Bounds.Width - 10, e.Bounds.Height);
                    using var sf = new StringFormat { LineAlignment = StringAlignment.Center, Trimming = StringTrimming.EllipsisCharacter, FormatFlags = StringFormatFlags.NoWrap };
                    g.DrawString(e.SubItem?.Text ?? "", font, brush, rect, sf);
                }
                else if (e.ColumnIndex == 1) // Artista
                {
                    using var font = new Font("Segoe UI", 8.5f);
                    using var brush = new SolidBrush(Color.FromArgb(140, 165, 195));
                    var rect = new Rectangle(e.Bounds.X + 6, e.Bounds.Y, e.Bounds.Width - 8, e.Bounds.Height);
                    using var sf = new StringFormat { LineAlignment = StringAlignment.Center, Trimming = StringTrimming.EllipsisCharacter, FormatFlags = StringFormatFlags.NoWrap };
                    g.DrawString(e.SubItem?.Text ?? "", font, brush, rect, sf);
                }
                else if (e.ColumnIndex == 2) // Duração
                {
                    using var font = new Font("Consolas", 8.5f, FontStyle.Bold);
                    using var brush = new SolidBrush(Color.FromArgb(160, 180, 210));
                    var rect = new Rectangle(e.Bounds.X, e.Bounds.Y, e.Bounds.Width - 10, e.Bounds.Height);
                    using var sf = new StringFormat { Alignment = StringAlignment.Far, LineAlignment = StringAlignment.Center };
                    g.DrawString(e.SubItem?.Text ?? "", font, brush, rect, sf);
                }
                else if (e.ColumnIndex == 3) // Tipo Pill
                {
                    string tipo = e.SubItem?.Text ?? "Áudio";
                    var badgeRect = new Rectangle(e.Bounds.X + 6, e.Bounds.Y + (e.Bounds.Height - 18) / 2, Math.Min(68, e.Bounds.Width - 12), 18);
                    using var path = ThemeHelper.CreateRoundedPath(badgeRect, 6);
                    using var bBg = new SolidBrush(Color.FromArgb(16, 36, 52));
                    using var bPen = new Pen(ThemeHelper.ElectricCyan, 1);
                    using var bTxt = new SolidBrush(ThemeHelper.ElectricCyan);
                    using var font = new Font("Segoe UI", 7f, FontStyle.Bold);
                    using var sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center };
                    g.FillPath(bBg, path);
                    g.DrawPath(bPen, path);
                    g.DrawString(tipo.ToUpperInvariant(), font, bTxt, badgeRect, sf);
                }
            };

            resultsListView.MouseMove += (s, e) =>
            {
                var item = resultsListView.GetItemAt(e.X, e.Y);
                int idx = item?.Index ?? -1;
                if (idx != hoveredIndex)
                {
                    hoveredIndex = idx;
                    resultsListView.Invalidate();
                }
            };
            resultsListView.MouseLeave += (s, e) =>
            {
                hoveredIndex = -1;
                resultsListView.Invalidate();
            };

            resultsListView.DoubleClick += (s, e) =>
            {
                var item = GetSelectedMediaItem();
                if (item != null)
                {
                    TrackEnqueueRequested?.Invoke(this, item);
                }
            };

            var contextMenu = new ContextMenuStrip
            {
                BackColor = Color.FromArgb(20, 26, 40),
                ForeColor = Color.White
            };
            var mnuAdd = new ToolStripMenuItem("➕ Adicionar à Fila de Reprodução");
            mnuAdd.Click += (s, e) =>
            {
                var item = GetSelectedMediaItem();
                if (item != null) TrackEnqueueRequested?.Invoke(this, item);
            };
            var mnuPlay = new ToolStripMenuItem("▶ Tocar Agora no Deck A");
            mnuPlay.Click += (s, e) =>
            {
                var item = GetSelectedMediaItem();
                if (item != null) TrackPlayNowRequested?.Invoke(this, item);
            };
            contextMenu.Items.AddRange(new ToolStripItem[] { mnuAdd, mnuPlay });
            resultsListView.ContextMenuStrip = contextMenu;

            // 3. Painel Inferior de Ações com Estilo Glass Card
            var bottomPanel = new Panel
            {
                Dock = DockStyle.Bottom,
                Height = 44,
                BackColor = ThemeHelper.SurfaceCard,
                Padding = new Padding(10, 6, 10, 6)
            };
            bottomPanel.Paint += (s, e) =>
            {
                var r = new Rectangle(0, 0, bottomPanel.Width - 1, bottomPanel.Height - 1);
                ThemeHelper.DrawGlassCard(e.Graphics, r, 8, ThemeHelper.SurfaceLight, ThemeHelper.SurfaceCard, ThemeHelper.BorderLight, 1f);
            };

            statusCountLabel = new Label
            {
                Text = "0 faixas no catálogo",
                Dock = DockStyle.Left,
                ForeColor = ThemeHelper.TextSecondary,
                Font = new Font("Segoe UI", 8.5f),
                TextAlign = ContentAlignment.MiddleLeft,
                AutoSize = true
            };

            enqueueButton = new Button
            {
                Text = "➕ Inserir na Fila",
                Dock = DockStyle.Right,
                Width = 125,
                Height = 30,
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(16, 44, 28),
                ForeColor = ThemeHelper.NeonGreen,
                Font = new Font("Segoe UI", 8.5f, FontStyle.Bold),
                Cursor = Cursors.Hand
            };
            enqueueButton.FlatAppearance.BorderColor = ThemeHelper.NeonGreen;
            enqueueButton.Click += (s, e) =>
            {
                var item = GetSelectedMediaItem();
                if (item != null) TrackEnqueueRequested?.Invoke(this, item);
            };

            playNowButton = new Button
            {
                Text = "▶ Tocar no Deck",
                Dock = DockStyle.Right,
                Width = 120,
                Height = 30,
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(48, 32, 12),
                ForeColor = ThemeHelper.StudioAmber,
                Font = new Font("Segoe UI", 8.5f, FontStyle.Bold),
                Cursor = Cursors.Hand,
                Margin = new Padding(0, 0, 8, 0)
            };
            playNowButton.FlatAppearance.BorderColor = ThemeHelper.StudioAmber;
            playNowButton.Click += (s, e) =>
            {
                var item = GetSelectedMediaItem();
                if (item != null) TrackPlayNowRequested?.Invoke(this, item);
            };

            bottomPanel.Controls.Add(statusCountLabel);
            bottomPanel.Controls.Add(playNowButton);
            bottomPanel.Controls.Add(enqueueButton);

            this.Controls.Add(resultsListView);
            this.Controls.Add(bottomPanel);
            this.Controls.Add(topPanel);

            debounceTimer = new System.Windows.Forms.Timer { Interval = 350 };
            debounceTimer.Tick += (s, e) =>
            {
                debounceTimer.Stop();
                _ = ExecuteSearchAsync(searchTextBox.Text);
            };
        }

        public async Task ExecuteSearchAsync(string query)
        {
            if (database == null) return;

            try
            {
                List<MediaItem> items;
                if (string.IsNullOrWhiteSpace(query))
                {
                    items = await database.MediaItems.GetAllAsync(limit: 200);
                }
                else
                {
                    items = await database.MediaItems.SearchAsync(query.Trim(), limit: 200);
                }

                // Filtro por categoria selecionada
                string cat = categoryCombo.SelectedItem?.ToString() ?? "Todas";
                if (cat != "Todas")
                {
                    items = items.Where(m =>
                        (cat.StartsWith("Músicas") && (string.IsNullOrEmpty(m.MediaType) || m.MediaType.Equals("Audio", StringComparison.OrdinalIgnoreCase))) ||
                        (cat.Contains("Vinhetas") && ((m.Genre != null && m.Genre.Contains("Vinheta", StringComparison.OrdinalIgnoreCase)) || (m.Title != null && m.Title.Contains("Vinheta", StringComparison.OrdinalIgnoreCase)))) ||
                        (cat.Contains("Comerciais") && ((m.Genre != null && m.Genre.Contains("Comercial", StringComparison.OrdinalIgnoreCase)) || (m.Title != null && m.Title.Contains("Comercial", StringComparison.OrdinalIgnoreCase)))) ||
                        (cat.Contains("Efeitos") && ((m.Genre != null && m.Genre.Contains("Efeito", StringComparison.OrdinalIgnoreCase)) || (m.Title != null && m.Title.Contains("Efeito", StringComparison.OrdinalIgnoreCase))))
                    ).ToList();
                }

                currentResults = items;

                resultsListView.BeginUpdate();
                resultsListView.Items.Clear();

                foreach (var item in items)
                {
                    var lvi = new ListViewItem(item.Title ?? "Sem título");
                    lvi.SubItems.Add(string.IsNullOrWhiteSpace(item.Artist) ? "—" : item.Artist);
                    lvi.SubItems.Add(TimeFormatter.Format(item.Duration));
                    lvi.SubItems.Add(item.Format ?? "Áudio");
                    lvi.Tag = item;
                    resultsListView.Items.Add(lvi);
                }

                resultsListView.EndUpdate();
                statusCountLabel.Text = $"{items.Count} faixas encontradas";
            }
            catch (Exception ex)
            {
                LogService.Warning($"Erro na busca da biblioteca: {ex.Message}");
            }
        }

        private MediaItem? GetSelectedMediaItem()
        {
            if (resultsListView.SelectedItems.Count > 0)
            {
                return resultsListView.SelectedItems[0].Tag as MediaItem;
            }
            return null;
        }
    }
}
