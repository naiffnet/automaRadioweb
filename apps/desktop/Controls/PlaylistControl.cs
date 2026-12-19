using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Windows.Forms;
using Eldoradio.Helpers;
using Eldoradio.Models;

namespace Eldoradio.Controls
{
    /// <summary>
    /// Controle de Playlist com design de Console de Radiodifusão Profissional (Broadcast Playout Deck).
    /// Sem linhas de grade de planilha (zero aspecto Excel), com cards modernos, badges de tipo e destaque visual.
    /// </summary>
    public class PlaylistControl : UserControl
    {
        private ListView listView = null!;
        private Label headerTitleLabel = null!;
        private Label headerCountBadge = null!;
        private Label headerDurationBadge = null!;
        private Panel headerPanel = null!;
        private FlowLayoutPanel headerToolbar = null!;
        private ImageList rowSizerImageList = null!;
        private int currentPlayingIndex = -1;
        private int hoveredIndex = -1;

        /// <summary>Disparado quando o usuário dá double-click em um item.</summary>
        public event EventHandler<int>? ItemDoubleClicked;

        /// <summary>Disparado quando o usuário solicita remover itens.</summary>
        public event EventHandler<int[]>? ItemsRemoveRequested;

        /// <summary>Disparado quando arquivos são dropados no controle.</summary>
        public event EventHandler<string[]>? FilesDropped;

        /// <summary>Disparado quando o usuário clica em adicionar arquivos no topo da playlist.</summary>
        public event EventHandler? AddFilesRequested;

        /// <summary>Disparado quando o usuário clica em adicionar pasta.</summary>
        public event EventHandler? AddFolderRequested;

        /// <summary>Disparado quando o usuário clica em limpar playlist.</summary>
        public event EventHandler? ClearRequested;

        /// <summary>Disparado quando o usuário clica em embaralhar.</summary>
        public event EventHandler? ShuffleRequested;

        public PlaylistControl()
        {
            InitializeComponent();
        }

        private void InitializeComponent()
        {
            this.BackColor = Color.FromArgb(16, 18, 26);
            this.Dock = DockStyle.Fill;

            // Painel Superior de Cabeçalho e Ferramentas do Playout Deck
            headerPanel = new Panel
            {
                Dock = DockStyle.Top,
                Height = 44,
                BackColor = ThemeHelper.SurfaceCard,
                Padding = new Padding(12, 6, 8, 6)
            };
            headerPanel.Paint += (s, e) =>
            {
                var r = new Rectangle(0, 0, headerPanel.Width - 1, headerPanel.Height - 1);
                ThemeHelper.DrawGlassCard(e.Graphics, r, 6, ThemeHelper.SurfaceLight, ThemeHelper.SurfaceCard, ThemeHelper.BorderLight, 1f);
            };

            var titleContainer = new FlowLayoutPanel
            {
                Dock = DockStyle.Left,
                AutoSize = true,
                FlowDirection = FlowDirection.LeftToRight,
                WrapContents = false,
                BackColor = Color.Transparent,
                Margin = new Padding(0)
            };

            headerTitleLabel = new Label
            {
                Text = "FILA DE REPRODUÇÃO",
                ForeColor = Color.White,
                Font = new Font("Segoe UI", 9.5f, FontStyle.Bold),
                TextAlign = ContentAlignment.MiddleLeft,
                AutoSize = true,
                Margin = new Padding(0, 6, 8, 0)
            };

            headerCountBadge = new Label
            {
                Text = "0 FAIXAS",
                ForeColor = Color.FromArgb(0, 230, 118),
                BackColor = Color.FromArgb(15, 45, 30),
                Font = new Font("Segoe UI", 7.5f, FontStyle.Bold),
                TextAlign = ContentAlignment.MiddleCenter,
                Padding = new Padding(6, 2, 6, 2),
                AutoSize = true,
                Margin = new Padding(0, 6, 6, 0)
            };

            headerDurationBadge = new Label
            {
                Text = "00:00",
                ForeColor = Color.FromArgb(0, 212, 255),
                BackColor = Color.FromArgb(15, 35, 55),
                Font = new Font("Segoe UI", 7.5f, FontStyle.Bold),
                TextAlign = ContentAlignment.MiddleCenter,
                Padding = new Padding(6, 2, 6, 2),
                AutoSize = true,
                Margin = new Padding(0, 6, 8, 0)
            };

            titleContainer.Controls.AddRange(new Control[] { headerTitleLabel, headerCountBadge, headerDurationBadge });

            // Barra de ferramentas rápida da playlist
            headerToolbar = new FlowLayoutPanel
            {
                Dock = DockStyle.Right,
                AutoSize = true,
                FlowDirection = FlowDirection.LeftToRight,
                WrapContents = false,
                BackColor = Color.Transparent
            };

            var btnAddFiles = CreateHeaderButton("+ Faixas", "Adicionar Músicas...", Color.FromArgb(0, 230, 118), Color.FromArgb(16, 38, 26), (s, e) => AddFilesRequested?.Invoke(this, EventArgs.Empty));
            var btnAddFolder = CreateHeaderButton("+ Pasta", "Adicionar Pasta de Áudio...", Color.FromArgb(0, 212, 255), Color.FromArgb(16, 34, 48), (s, e) => AddFolderRequested?.Invoke(this, EventArgs.Empty));
            var btnShuffle = CreateHeaderButton("🔀 Embaralhar", "Modo Aleatório", Color.FromArgb(255, 179, 0), Color.FromArgb(38, 30, 14), (s, e) => ShuffleRequested?.Invoke(this, EventArgs.Empty));
            var btnClear = CreateHeaderButton("🗑️ Limpar", "Limpar toda a fila", Color.FromArgb(245, 90, 90), Color.FromArgb(40, 18, 22), (s, e) => ClearRequested?.Invoke(this, EventArgs.Empty));

            headerToolbar.Controls.AddRange(new Control[] { btnAddFiles, btnAddFolder, btnShuffle, btnClear });

            headerPanel.Controls.Add(titleContainer);
            headerPanel.Controls.Add(headerToolbar);

            // Ajuste de altura das linhas do ListView via SmallImageList
            rowSizerImageList = new ImageList { ImageSize = new Size(1, 38) };

            // ListView Customizada estilo Studio Card
            listView = new ListView
            {
                Dock = DockStyle.Fill,
                View = View.Details,
                FullRowSelect = true,
                GridLines = false,
                MultiSelect = true,
                HeaderStyle = ColumnHeaderStyle.Nonclickable,
                BackColor = Color.FromArgb(16, 18, 26),
                ForeColor = Color.White,
                BorderStyle = BorderStyle.None,
                Font = new Font("Segoe UI", 9.5f),
                AllowDrop = true,
                OwnerDraw = true,
                SmallImageList = rowSizerImageList
            };

            // Colunas Modernas com Auto-fit
            listView.Columns.AddRange(new ColumnHeader[]
            {
                new ColumnHeader { Text = "# ESTADO", Width = 65 },
                new ColumnHeader { Text = "FAIXA / ARTISTA", Width = 230 },
                new ColumnHeader { Text = "TIPO", Width = 85 },
                new ColumnHeader { Text = "DURAÇÃO", Width = 75 }
            });

            // Auto-dimensionamento para cobrir 100% da largura sem espaço branco
            listView.Resize += (s, e) => AutoFitColumns();
            this.Resize += (s, e) => AutoFitColumns();
            listView.ColumnWidthChanged += (s, e) =>
            {
                if (!isAutoFitting && e.ColumnIndex != 1)
                    AutoFitColumns();
            };

            // Eventos
            listView.DoubleClick += ListView_DoubleClick;
            listView.KeyDown += ListView_KeyDown;
            listView.DragEnter += ListView_DragEnter;
            listView.DragDrop += ListView_DragDrop;
            listView.DrawItem += (s, e) => { };
            listView.DrawSubItem += ListView_DrawSubItem;
            listView.DrawColumnHeader += ListView_DrawColumnHeader;

            listView.MouseMove += (s, e) =>
            {
                var item = listView.GetItemAt(e.X, e.Y);
                int idx = item?.Index ?? -1;
                if (idx != hoveredIndex)
                {
                    hoveredIndex = idx;
                    listView.Invalidate();
                }
            };
            listView.MouseLeave += (s, e) =>
            {
                hoveredIndex = -1;
                listView.Invalidate();
            };

            // Menu de contexto
            var contextMenu = new ContextMenuStrip();
            contextMenu.BackColor = Color.FromArgb(28, 34, 48);
            contextMenu.ForeColor = Color.White;

            var playItem = new ToolStripMenuItem("▶ Reproduzir Agora");
            playItem.Click += (s, e) =>
            {
                if (listView.SelectedIndices.Count > 0)
                    ItemDoubleClicked?.Invoke(this, listView.SelectedIndices[0]);
            };

            var removeItem = new ToolStripMenuItem("✕ Remover da Fila");
            removeItem.Click += (s, e) =>
            {
                if (listView.SelectedIndices.Count > 0)
                {
                    int[] indices = new int[listView.SelectedIndices.Count];
                    listView.SelectedIndices.CopyTo(indices, 0);
                    ItemsRemoveRequested?.Invoke(this, indices);
                }
            };

            var selectAllItem = new ToolStripMenuItem("Selecionar Tudo");
            selectAllItem.ShortcutKeys = Keys.Control | Keys.A;
            selectAllItem.Click += (s, e) =>
            {
                foreach (ListViewItem item in listView.Items)
                    item.Selected = true;
            };

            contextMenu.Items.AddRange(new ToolStripItem[]
            {
                playItem,
                new ToolStripSeparator(),
                removeItem,
                new ToolStripSeparator(),
                selectAllItem
            });
            listView.ContextMenuStrip = contextMenu;

            this.Controls.Add(listView);
            this.Controls.Add(headerPanel);
        }

        private Button CreateHeaderButton(string text, string tooltip, Color fgColor, Color bgColor, EventHandler onClick)
        {
            var btn = new Button
            {
                Text = text,
                Height = 28,
                AutoSize = true,
                FlatStyle = FlatStyle.Flat,
                BackColor = bgColor,
                ForeColor = fgColor,
                Font = new Font("Segoe UI", 8f, FontStyle.Bold),
                Cursor = Cursors.Hand,
                Margin = new Padding(3, 2, 3, 2),
                Padding = new Padding(8, 0, 8, 0)
            };
            btn.FlatAppearance.BorderColor = Color.FromArgb(
                Math.Min(255, fgColor.R / 3 + 40),
                Math.Min(255, fgColor.G / 3 + 40),
                Math.Min(255, fgColor.B / 3 + 40));
            btn.FlatAppearance.BorderSize = 1;
            btn.Click += onClick;

            var tt = new ToolTip();
            tt.SetToolTip(btn, tooltip);
            return btn;
        }

        // ===== MÉTODOS PÚBLICOS =====

        public void LoadItems(List<MediaItem> items)
        {
            listView.BeginUpdate();
            listView.Items.Clear();

            for (int i = 0; i < items.Count; i++)
            {
                var item = items[i];
                string typeCategory = DetermineCategory(item);

                var lvItem = new ListViewItem(new string[]
                {
                    (i + 1).ToString("D2"),
                    item.Title ?? Path.GetFileNameWithoutExtension(item.FilePath ?? "Faixa"),
                    typeCategory,
                    TimeFormatter.FormatCompact(item.Duration)
                });
                lvItem.Tag = item;
                listView.Items.Add(lvItem);
            }

            listView.EndUpdate();
            UpdateHeader(listView.Items.Count);
            AutoFitColumns();
        }

        public void AddItem(MediaItem item)
        {
            int index = listView.Items.Count + 1;
            string typeCategory = DetermineCategory(item);

            var lvItem = new ListViewItem(new string[]
            {
                index.ToString("D2"),
                item.Title ?? Path.GetFileNameWithoutExtension(item.FilePath ?? "Faixa"),
                typeCategory,
                TimeFormatter.FormatCompact(item.Duration)
            });
            lvItem.Tag = item;
            listView.Items.Add(lvItem);
            UpdateHeader(listView.Items.Count);
            AutoFitColumns();
        }

        private static string DetermineCategory(MediaItem item)
        {
            string name = (item.Title + " " + item.FilePath).ToLowerInvariant();
            if (name.Contains("vinh") || name.Contains("jingle") || name.Contains("sweep")) return "VINHETA";
            if (name.Contains("comercial") || name.Contains("spot") || name.Contains("propaganda")) return "COMERCIAL";
            if (name.Contains("hora") || name.Contains("tempo") || name.Contains("notic")) return "HORA CERTA";
            return "MÚSICA";
        }

        public void RemoveItems(int[] indices)
        {
            Array.Sort(indices);
            Array.Reverse(indices);
            listView.BeginUpdate();
            foreach (int i in indices)
            {
                if (i >= 0 && i < listView.Items.Count)
                    listView.Items.RemoveAt(i);
            }
            RenumberItems();
            listView.EndUpdate();
            UpdateHeader(listView.Items.Count);
            AutoFitColumns();
        }

        public void SetCurrentPlaying(int index)
        {
            currentPlayingIndex = index;
            listView.Invalidate();

            if (index >= 0 && index < listView.Items.Count)
            {
                listView.EnsureVisible(index);
            }
        }

        public void SetPlayingIndex(int index) => SetCurrentPlaying(index);

        public void UpdateHeaderDuration(double totalSeconds)
        {
            headerDurationBadge.Text = TimeFormatter.FormatPlaylistDuration(totalSeconds);
        }

        public int ItemCount => listView.Items.Count;

        // ===== EVENTOS INTERNOS =====

        private void ListView_DoubleClick(object? sender, EventArgs e)
        {
            if (listView.SelectedIndices.Count > 0)
            {
                ItemDoubleClicked?.Invoke(this, listView.SelectedIndices[0]);
            }
        }

        private void ListView_KeyDown(object? sender, KeyEventArgs e)
        {
            if (e.KeyCode == Keys.Delete)
            {
                if (listView.SelectedIndices.Count > 0)
                {
                    int[] indices = new int[listView.SelectedIndices.Count];
                    listView.SelectedIndices.CopyTo(indices, 0);
                    ItemsRemoveRequested?.Invoke(this, indices);
                }
                e.Handled = true;
            }
        }

        private void ListView_DragEnter(object? sender, DragEventArgs e)
        {
            if (e.Data?.GetDataPresent(DataFormats.FileDrop) == true)
            {
                e.Effect = DragDropEffects.Copy;
            }
        }

        private void ListView_DragDrop(object? sender, DragEventArgs e)
        {
            if (e.Data?.GetData(DataFormats.FileDrop) is string[] files)
            {
                var mediaFiles = FileHelper.FilterMediaFiles(files);
                if (mediaFiles.Length > 0)
                {
                    FilesDropped?.Invoke(this, mediaFiles);
                }
            }
        }

        protected override void OnHandleCreated(EventArgs e)
        {
            base.OnHandleCreated(e);
            AutoFitColumns();
        }

        // ===== OWNER-DRAW ESTILO BROADCAST CONSOLE (ZERO EXCEL) =====

        private bool isAutoFitting = false;

        private void AutoFitColumns()
        {
            if (isAutoFitting || listView == null || listView.Columns.Count < 4) return;
            try
            {
                isAutoFitting = true;
                int col0 = 65; // # ESTADO
                int col2 = 85; // TIPO
                int col3 = 75; // DURAÇÃO
                int fixedWidth = col0 + col2 + col3;

                listView.Columns[0].Width = col0;
                listView.Columns[2].Width = col2;
                listView.Columns[3].Width = col3;

                // ClientSize.Width desconta automaticamente a barra de rolagem se estiver visível
                int availableWidth = listView.ClientSize.Width - fixedWidth;
                listView.Columns[1].Width = Math.Max(120, availableWidth);
            }
            finally
            {
                isAutoFitting = false;
            }
        }

        private void ListView_DrawColumnHeader(object? sender, DrawListViewColumnHeaderEventArgs e)
        {
            var g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.TextRenderingHint = System.Drawing.Text.TextRenderingHint.ClearTypeGridFit;

            // Fundo da coluna de cabeçalho uniforme de estúdio
            using var bgBrush = new SolidBrush(Color.FromArgb(20, 24, 34));
            using var borderPen = new Pen(Color.FromArgb(38, 46, 68), 1);
            using var textBrush = new SolidBrush(Color.FromArgb(140, 160, 195));
            using var font = new Font("Segoe UI", 8f, FontStyle.Bold);

            // Preenche o retângulo completo da coluna
            g.FillRectangle(bgBrush, e.Bounds);

            // Linha inferior de separação
            g.DrawLine(borderPen, e.Bounds.Left, e.Bounds.Bottom - 1, e.Bounds.Right, e.Bounds.Bottom - 1);

            // Divisor vertical sutil entre colunas
            if (e.ColumnIndex > 0)
            {
                using var divPen = new Pen(Color.FromArgb(32, 38, 54), 1);
                g.DrawLine(divPen, e.Bounds.Left, e.Bounds.Top + 4, e.Bounds.Left, e.Bounds.Bottom - 5);
            }

            var sf = new StringFormat
            {
                LineAlignment = StringAlignment.Center,
                FormatFlags = StringFormatFlags.NoWrap,
                Trimming = StringTrimming.EllipsisCharacter
            };

            if (e.ColumnIndex == 0 || e.ColumnIndex == 2)
            {
                sf.Alignment = StringAlignment.Center;
            }
            else if (e.ColumnIndex == 3)
            {
                sf.Alignment = StringAlignment.Far;
            }
            else
            {
                sf.Alignment = StringAlignment.Near;
            }

            int padRight = (e.ColumnIndex == 3) ? 14 : 6;
            int padLeft = (e.ColumnIndex == 1) ? 8 : 4;
            var textRect = new Rectangle(e.Bounds.X + padLeft, e.Bounds.Y, e.Bounds.Width - (padLeft + padRight), e.Bounds.Height);
            g.DrawString(e.Header?.Text ?? "", font, textBrush, textRect, sf);
        }

        private void ListView_DrawSubItem(object? sender, DrawListViewSubItemEventArgs e)
        {
            if (e.Item == null) return;

            var g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.TextRenderingHint = System.Drawing.Text.TextRenderingHint.ClearTypeGridFit;

            bool isPlaying = e.Item.Index == currentPlayingIndex;
            bool isNext = (currentPlayingIndex >= 0 && e.Item.Index == currentPlayingIndex + 1) || (currentPlayingIndex == -1 && e.Item.Index == 0);
            bool isSelected = e.Item.Selected;
            bool isHovered = e.Item.Index == hoveredIndex;

            // Fundo da linha inteira (estilo card moderno de estúdio)
            Color bgColor;
            if (isPlaying)
            {
                bgColor = Color.FromArgb(14, 38, 26); // Verde Esmeralda escuro
            }
            else if (isSelected)
            {
                bgColor = Color.FromArgb(28, 48, 80); // Azul Royal estúdio
            }
            else if (isHovered)
            {
                bgColor = Color.FromArgb(26, 34, 52); // Hover sutil
            }
            else
            {
                bgColor = (e.Item.Index % 2 == 0)
                    ? Color.FromArgb(15, 20, 32)
                    : Color.FromArgb(19, 25, 40);
            }

            using (var bgBrush = new SolidBrush(bgColor))
            {
                g.FillRectangle(bgBrush, e.Bounds);
            }

            // Barra lateral esquerda iluminada se estiver no ar (ON AIR)
            if (isPlaying && e.ColumnIndex == 0)
            {
                using var barBrush = new SolidBrush(ThemeHelper.NeonGreen);
                g.FillRectangle(barBrush, e.Bounds.X, e.Bounds.Y, 4, e.Bounds.Height);
            }
            else if (isNext && e.ColumnIndex == 0)
            {
                using var barBrush = new SolidBrush(ThemeHelper.StudioAmber);
                g.FillRectangle(barBrush, e.Bounds.X, e.Bounds.Y, 3, e.Bounds.Height);
            }

            // Separador inferior suave entre faixas (sem aparência de tabela)
            using (var linePen = new Pen(Color.FromArgb(24, 32, 50), 1))
            {
                g.DrawLine(linePen, e.Bounds.Left, e.Bounds.Bottom - 1, e.Bounds.Right, e.Bounds.Bottom - 1);
            }

            // Renderização customizada de cada coluna
            var itemData = e.Item.Tag as MediaItem;

            if (e.ColumnIndex == 0) // Coluna Estado / #
            {
                if (isPlaying)
                {
                    // Pill Badge Verde Esmeralda: [▶ NO AR]
                    var badgeRect = new Rectangle(e.Bounds.X + 5, e.Bounds.Y + (e.Bounds.Height - 18) / 2, 56, 18);
                    using var path = ThemeHelper.CreateRoundedPath(badgeRect, 6);
                    using var bBg = new SolidBrush(Color.FromArgb(10, 48, 28));
                    using var bPen = new Pen(ThemeHelper.NeonGreen, 1);
                    using var bTxt = new SolidBrush(ThemeHelper.NeonGreen);
                    using var font = new Font("Segoe UI", 7f, FontStyle.Bold);
                    using var sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center };
                    g.FillPath(bBg, path);
                    g.DrawPath(bPen, path);
                    g.DrawString("▶ NO AR", font, bTxt, badgeRect, sf);
                }
                else if (isNext)
                {
                    // Pill Badge Âmbar: [⏭ NEXT]
                    var badgeRect = new Rectangle(e.Bounds.X + 5, e.Bounds.Y + (e.Bounds.Height - 18) / 2, 56, 18);
                    using var path = ThemeHelper.CreateRoundedPath(badgeRect, 6);
                    using var bBg = new SolidBrush(Color.FromArgb(48, 34, 10));
                    using var bPen = new Pen(ThemeHelper.StudioAmber, 1);
                    using var bTxt = new SolidBrush(ThemeHelper.StudioAmber);
                    using var font = new Font("Segoe UI", 7f, FontStyle.Bold);
                    using var sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center };
                    g.FillPath(bBg, path);
                    g.DrawPath(bPen, path);
                    g.DrawString("⏭ NEXT", font, bTxt, badgeRect, sf);
                }
                else
                {
                    // Número da faixa em fonte mono suave
                    using var numBrush = new SolidBrush(Color.FromArgb(115, 136, 168));
                    var numFont = ThemeHelper.FontSmallBold; // fonte compartilhada: não descartar
                    g.DrawString(e.SubItem?.Text ?? "", numFont, numBrush, e.Bounds.X + 16, e.Bounds.Y + (e.Bounds.Height - 14) / 2);
                }
            }
            else if (e.ColumnIndex == 1) // Coluna Faixa / Artista
            {
                string title = itemData?.Title ?? e.SubItem?.Text ?? "Sem título";
                string artist = itemData?.Artist ?? "";

                // Título em destaque com tipografia moderna
                using var titleFont = new Font("Segoe UI", 9.2f, isPlaying ? FontStyle.Bold : FontStyle.Regular);
                using var titleBrush = new SolidBrush(isPlaying ? ThemeHelper.NeonGreen : (isNext ? Color.FromArgb(255, 235, 180) : Color.White));

                if (!string.IsNullOrEmpty(artist))
                {
                    g.DrawString(title, titleFont, titleBrush, e.Bounds.X + 4, e.Bounds.Y + 3);

                    using var artistFont = new Font("Segoe UI", 7.8f, FontStyle.Regular);
                    using var artistBrush = new SolidBrush(Color.FromArgb(135, 155, 188));
                    g.DrawString(artist, artistFont, artistBrush, e.Bounds.X + 4, e.Bounds.Y + 19);
                }
                else
                {
                    g.DrawString(title, titleFont, titleBrush, e.Bounds.X + 4, e.Bounds.Y + (e.Bounds.Height - 16) / 2);
                }
            }
            else if (e.ColumnIndex == 2) // Coluna Categoria / Badge
            {
                string cat = e.SubItem?.Text ?? "MÚSICA";
                Color catColor;
                Color catBg;

                switch (cat)
                {
                    case "VINHETA":
                        catColor = Color.FromArgb(192, 132, 252);
                        catBg = Color.FromArgb(42, 22, 71);
                        break;
                    case "COMERCIAL":
                        catColor = Color.FromArgb(251, 191, 36);
                        catBg = Color.FromArgb(56, 38, 11);
                        break;
                    case "HORA CERTA":
                        catColor = Color.FromArgb(52, 211, 153);
                        catBg = Color.FromArgb(6, 46, 30);
                        break;
                    case "EFEITO":
                        catColor = Color.FromArgb(244, 114, 182);
                        catBg = Color.FromArgb(56, 16, 36);
                        break;
                    default:
                        catColor = Color.FromArgb(56, 189, 248);
                        catBg = Color.FromArgb(12, 38, 56);
                        break;
                }

                int pillW = 72;
                int pillH = 18;
                int pillX = e.Bounds.X + (e.Bounds.Width - pillW) / 2;
                int pillY = e.Bounds.Y + (e.Bounds.Height - pillH) / 2;

                var badgeRect = new Rectangle(pillX, pillY, pillW, pillH);
                using var badgePath = ThemeHelper.CreateRoundedPath(badgeRect, 6);
                using var badgeBgBrush = new SolidBrush(catBg);
                using var badgeBorderPen = new Pen(catColor, 1);
                using var badgeFont = new Font("Segoe UI", 7f, FontStyle.Bold);
                using var badgeTextBrush = new SolidBrush(catColor);

                g.FillPath(badgeBgBrush, badgePath);
                g.DrawPath(badgeBorderPen, badgePath);

                var sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center };
                g.DrawString(cat, badgeFont, badgeTextBrush, badgeRect, sf);
            }
            else if (e.ColumnIndex == 3) // Coluna Duração
            {
                string dur = e.SubItem?.Text ?? "00:00";
                using var durFont = new Font("Consolas", 9f, FontStyle.Bold);
                using var durBrush = new SolidBrush(isPlaying ? ThemeHelper.NeonGreen : Color.FromArgb(160, 180, 210));

                var sf = new StringFormat { Alignment = StringAlignment.Far, LineAlignment = StringAlignment.Center };
                var durRect = new Rectangle(e.Bounds.X, e.Bounds.Y, e.Bounds.Width - 12, e.Bounds.Height);
                g.DrawString(dur, durFont, durBrush, durRect, sf);
            }
        }

        // ===== HELPERS =====

        private void UpdateHeader(int count)
        {
            headerCountBadge.Text = $"{count} {(count == 1 ? "FAIXA" : "FAIXAS")}";
        }

        private void RenumberItems()
        {
            for (int i = 0; i < listView.Items.Count; i++)
            {
                listView.Items[i].SubItems[0].Text = (i + 1).ToString("D2");
            }
        }
    }
}
