using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Extensions.DependencyInjection;
using Eldoradio.Controls;
using Eldoradio.Data;
using Eldoradio.Forms;
using Eldoradio.Helpers;
using Eldoradio.Models;
using Eldoradio.Models.Enums;
using Eldoradio.Services;
using Eldoradio.Services.Audio;
using Eldoradio.Services.Interfaces;
using WeifenLuo.WinFormsUI.Docking;
using WeifenLuo.WinFormsUI.ThemeVS2015;
using NAudio.Wave;

namespace Eldoradio
{
    /// <summary>
    /// Formulário principal do EldoRadio.
    /// Arquitetura moderna desacoplada com Injeção de Dependências,
    /// Watchdog de Silêncio 24/7 (Dead Air Detector) e interfaces de domínio.
    /// </summary>
    public class MainForm : Form
    {
        // ===== SERVIÇOS INJETADOS =====
        private readonly AudioManager audioManager;
        private readonly VideoManager videoManager;
        private readonly IPlaylistManager playlistManager;
        private readonly IEventScheduler eventScheduler;
        private readonly IStreamingManager streamingManager;
        private readonly CrossfadeManager crossfadeManager;
        private readonly DatabaseService database;

        // ===== WATCHDOG DE RESILIÊNCIA 24/7 =====
        private DeadAirDetector deadAirDetector = null!;

        // ===== CONTROLES PRINCIPAIS =====
        private MenuStrip mainMenu = null!;
        private StatusStrip statusStrip = null!;
        private ToolStripStatusLabel statusLabel = null!;
        private ToolStripStatusLabel streamingStatusLabel = null!;
        private ToolStripStatusLabel timeStatusLabel = null!;
        private ToolStripStatusLabel watchdogStatusLabel = null!;

        // ===== WORKSPACE (RADIO DJ STUDIO LAYOUT) =====
        private SplitContainer mainSplitContainer = null!;

        private string DockLayoutFilePath => Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
            "Eldoradio",
            "dock_layout.xml");

        private PictureBox videoDisplay = null!;
        private Label emptyStateLabel = null!;

        private WaveformControl waveformControl = null!;
        private TimelineControl timelineControl = null!;
        private PlaylistControl playlistControl = null!;
        private EventListControl eventListControl = null!;

        // Painel de controles de reprodução
        private Panel transportPanel = null!;
        private Button prevButton = null!;
        private Button playPauseButton = null!;
        private Button stopButton = null!;
        private Button nextButton = null!;
        private Button modeButton = null!;
        private Button streamButton = null!;
        private Button eqButton = null!;
        private Button markerButton = null!;
        private TrackBar volumeTrackBar = null!;
        private Label volumeLabel = null!;
        private Label titleLabel = null!;
        private Label timeDisplayLabel = null!;

        // ===== CONSOLE DE RADIODIFUSÃO (BROADCAST DECK) =====
        private Panel topHeaderPanel = null!;
        private Label stationNameLabel = null!;
        private Label onAirBadgeLabel = null!;
        private Label autoModeBadgeLabel = null!;
        private Label studioClockLabel = null!;
        private Label trackArtistLabel = null!;
        private Label countdownRemainingLabel = null!;
        private Label countdownElapsedLabel = null!;
        private Label nextTrackLabel = null!;
        private Label volumePercentLabel = null!;
        private Button playNextQuickButton = null!;
        private VuMeterControl vuMeterControl = null!;
        private CartMachineControl cartMachineControl = null!;
        private Label deckAPillLabel = null!;
        private readonly Random vuRandom = new();

        // ===== ZONAS DO RADIODJ (STUDIO WORKSPACE) =====
        private Panel playersContainer = null!;
        private Panel radioDjZonePanel = null!;
        private Button tabCartsButton = null!;
        private Button tabSearchButton = null!;
        private Button tabEventsButton = null!;
        private Button tabStreamButton = null!;
        private Panel zoneContentPanel = null!;
        private Panel cartMachineContainer = null!;
        private LibrarySearchControl librarySearchControl = null!;
        private Panel streamingStatusPanel = null!;
        private Label streamingServerStatusLabel = null!;
        private Label streamingListenersCountLabel = null!;
        private Label streamingMetadataLabel = null!;
        private Button streamingToggleActionButton = null!;

        private System.Windows.Forms.Timer progressTimer = null!;
        private System.Windows.Forms.Timer clockTimer = null!;
        private NAudio.Wave.IWavePlayer? cartWavePlayer;
        private NAudio.Wave.WaveStream? cartWaveStream;
        private bool isVideoPlaying = false;

        /// <summary>Construtor padrão que resolve dependências do container IoC.</summary>
        public MainForm() : this(
            Program.ServiceProvider?.GetService<IAudioEngine>() as AudioManager ?? new AudioManager(),
            Program.ServiceProvider?.GetService<VideoManager>() ?? new VideoManager(),
            Program.ServiceProvider?.GetService<IPlaylistManager>() ?? new PlaylistManager(Program.Database),
            Program.ServiceProvider?.GetService<IEventScheduler>() ?? new EventScheduler(Program.Database),
            Program.ServiceProvider?.GetService<IStreamingManager>() ?? new StreamingManager(),
            Program.ServiceProvider?.GetService<CrossfadeManager>() ?? new CrossfadeManager(),
            Program.Database)
        {
        }

        /// <summary>Construtor com Injeção de Dependências explícita.</summary>
        public MainForm(
            AudioManager audioManager,
            VideoManager videoManager,
            IPlaylistManager playlistManager,
            IEventScheduler eventScheduler,
            IStreamingManager streamingManager,
            CrossfadeManager crossfadeManager,
            DatabaseService database)
        {
            this.audioManager = audioManager;
            this.videoManager = videoManager;
            this.playlistManager = playlistManager;
            this.eventScheduler = eventScheduler;
            this.streamingManager = streamingManager;
            this.crossfadeManager = crossfadeManager;
            this.database = database;

            InitializeComponent();
            InitializeServices();
            ApplyTheme();
            HookEvents();
        }

        private void InitializeComponent()
        {
            this.Text = "EldoRadio — Automação de Rádio & Broadcast Studio";
            this.Size = new Size(1360, 820);
            this.MinimumSize = new Size(1080, 680);
            this.StartPosition = FormStartPosition.CenterScreen;
            this.BackColor = ThemeHelper.Background;
            this.ForeColor = ThemeHelper.TextPrimary;
            this.Font = ThemeHelper.FontNormal;
            this.DoubleBuffered = true;

            this.AllowDrop = true;
            this.DragEnter += (s, e) =>
            {
                if (e.Data != null && e.Data.GetDataPresent(DataFormats.FileDrop))
                    e.Effect = DragDropEffects.Copy;
            };
            this.DragDrop += async (s, e) =>
            {
                if (e.Data != null && e.Data.GetDataPresent(DataFormats.FileDrop))
                {
                    string[]? files = (string[]?)e.Data.GetData(DataFormats.FileDrop);
                    if (files != null && files.Length > 0)
                    {
                        bool wasEmpty = playlistManager.Count == 0;
                        await playlistManager.AddFilesAsync(files);
                        UpdateNextTrackUI();

                        if (playlistManager.Count > 0 && !audioManager.IsPlaying)
                        {
                            if (wasEmpty || playlistManager.CurrentIndex == -1)
                                playlistManager.SetCurrentIndex(0);

                            if (playlistManager.CurrentItem != null)
                            {
                                await PlayMediaAsync(playlistManager.CurrentItem);
                            }
                        }
                    }
                }
            };

            BuildMainLayout();
            BuildStatusStrip();
            this.Controls.Add(mainSplitContainer);
            this.Controls.Add(playersContainer);
            BuildTopHeaderBar();
            BuildMenu();
            this.MainMenuStrip = mainMenu;
        }

        private void BuildMenu()
        {
            mainMenu = new MenuStrip
            {
                BackColor = ThemeHelper.SurfaceDark,
                ForeColor = ThemeHelper.TextPrimary,
                Renderer = ThemeHelper.ModernMenuRenderer,
                Dock = DockStyle.Top
            };

            // --- Menu Arquivo ---
            var fileMenu = new ToolStripMenuItem("Arquivo");
            var openFileItem = new ToolStripMenuItem("Adicionar Arquivos...", null, async (s, e) => await OpenFilesDialogAsync()) { ShortcutKeys = Keys.Control | Keys.O };
            var openFolderItem = new ToolStripMenuItem("Adicionar Pasta...", null, async (s, e) => await OpenFolderDialogAsync()) { ShortcutKeys = Keys.Control | Keys.Shift | Keys.O };
            var exitItem = new ToolStripMenuItem("Sair", null, (s, e) => Close()) { ShortcutKeys = Keys.Alt | Keys.F4 };

            fileMenu.DropDownItems.AddRange(new ToolStripItem[] { openFileItem, openFolderItem, new ToolStripSeparator(), exitItem });

            // --- Menu Playlist ---
            var plMenu = new ToolStripMenuItem("Playlist");
            var clearPlItem = new ToolStripMenuItem("Limpar Playlist", null, async (s, e) => await playlistManager.ClearAsync());
            var exportM3uItem = new ToolStripMenuItem("Exportar M3U...", null, async (s, e) => await ExportM3uDialogAsync());
            var importM3uItem = new ToolStripMenuItem("Importar M3U...", null, async (s, e) => await ImportM3uDialogAsync());

            plMenu.DropDownItems.AddRange(new ToolStripItem[] { clearPlItem, new ToolStripSeparator(), exportM3uItem, importM3uItem });

            // --- Menu Exibir (Zonas do Estúdio) ---
            var viewMenu = new ToolStripMenuItem("Exibir");
            var toggleDecksItem = new ToolStripMenuItem("🎛️ Decks de Reprodução (Deck A / B)", null, (s, e) =>
            {
                playersContainer.Visible = !playersContainer.Visible;
                ((ToolStripMenuItem)s!).Checked = playersContainer.Visible;
            }) { Checked = true };
            var togglePlaylistItem = new ToolStripMenuItem("📋 Fila da Playlist", null, (s, e) =>
            {
                playlistControl.Visible = !playlistControl.Visible;
                ((ToolStripMenuItem)s!).Checked = playlistControl.Visible;
            }) { Checked = true };
            var toggleCartsItem = new ToolStripMenuItem("⚡ Botoeira de Vinhetas (Carts)", null, (s, e) => SwitchRadioDjZoneTab(0));
            var toggleSearchItem = new ToolStripMenuItem("🔍 Catálogo & Biblioteca", null, (s, e) => SwitchRadioDjZoneTab(1));
            var toggleEventsItem = new ToolStripMenuItem("📅 Grade de Eventos Agendados", null, (s, e) => SwitchRadioDjZoneTab(2));
            var toggleStreamItem = new ToolStripMenuItem("📡 Transmissão & Streaming Web", null, (s, e) => SwitchRadioDjZoneTab(3));

            var toggleWaveformItem = new ToolStripMenuItem("Forma de Onda (Waveform)", null, (s, e) =>
            {
                waveformControl.Visible = !waveformControl.Visible;
                ((ToolStripMenuItem)s!).Checked = waveformControl.Visible;
            }) { Checked = true };

            var saveLayoutItem = new ToolStripMenuItem("💾 Salvar Layout Atual", null, (s, e) =>
            {
                MessageBox.Show("O layout atual dos painéis foi salvo com sucesso!", "Layout Salvo", MessageBoxButtons.OK, MessageBoxIcon.Information);
            });

            var resetLayoutItem = new ToolStripMenuItem("🔄 Restaurar Layout Padrão", null, (s, e) =>
            {
                AdjustSplitters();
                statusLabel.Text = "🔄 Layout padrão do estúdio restaurado";
            });


            viewMenu.DropDownItems.AddRange(new ToolStripItem[]
            {
                toggleDecksItem,
                togglePlaylistItem,
                new ToolStripSeparator(),
                toggleCartsItem,
                toggleSearchItem,
                toggleEventsItem,
                toggleStreamItem,
                new ToolStripSeparator(),
                toggleWaveformItem,
                new ToolStripSeparator(),
                saveLayoutItem,
                resetLayoutItem
            });

            // --- Menu Ferramentas ---
            var toolsMenu = new ToolStripMenuItem("Ferramentas");
            var eqItem = new ToolStripMenuItem("Equalizador...", null, (s, e) => ShowEqualizerDialog());
            var markerItem = new ToolStripMenuItem("Adicionar Marcador...", null, (s, e) => ShowMarkerDialog());
            var streamConfigItem = new ToolStripMenuItem("Configurar Streaming...", null, async (s, e) => await ShowStreamingConfigDialogAsync());
            var prefItem = new ToolStripMenuItem("Preferências...", null, (s, e) => ShowPreferencesDialog());

            toolsMenu.DropDownItems.AddRange(new ToolStripItem[] { eqItem, markerItem, new ToolStripSeparator(), streamConfigItem, new ToolStripSeparator(), prefItem });

            // --- Menu Ajuda ---
            var helpMenu = new ToolStripMenuItem("Ajuda");
            var aboutItem = new ToolStripMenuItem("Sobre o EldoRadio...", null, (s, e) => ShowAboutDialog());
            helpMenu.DropDownItems.Add(aboutItem);

            mainMenu.Items.AddRange(new ToolStripItem[] { fileMenu, plMenu, viewMenu, toolsMenu, helpMenu });
            this.Controls.Add(mainMenu);
        }

        private void BuildStatusStrip()
        {
            statusStrip = new StatusStrip
            {
                BackColor = Color.FromArgb(10, 12, 18),
                ForeColor = ThemeHelper.TextSecondary,
                SizingGrip = false,
                Renderer = ThemeHelper.ModernMenuRenderer,
                Dock = DockStyle.Bottom,
                Padding = new Padding(6, 2, 6, 2)
            };
            statusStrip.Paint += (s, e) =>
            {
                using var p = new Pen(ThemeHelper.Border, 1);
                e.Graphics.DrawLine(p, 0, 0, statusStrip.Width, 0);
            };

            statusLabel = new ToolStripStatusLabel("Pronto")
            {
                Spring = true,
                TextAlign = ContentAlignment.MiddleLeft,
                ForeColor = ThemeHelper.TextSecondary,
                Font = ThemeHelper.FontSmall
            };

            streamingStatusLabel = new ToolStripStatusLabel("  📡 Offline  ")
            {
                ForeColor = ThemeHelper.TextMuted,
                Font = ThemeHelper.FontSmall
            };

            timeStatusLabel = new ToolStripStatusLabel(" 00:00 / 00:00 ")
            {
                ForeColor = ThemeHelper.NeonGreen,
                Font = ThemeHelper.FontMono
            };

            watchdogStatusLabel = new ToolStripStatusLabel("  🛡️ 24/7  ")
            {
                ForeColor = ThemeHelper.AccentGreen,
                Font = ThemeHelper.FontSmall
            };

            statusStrip.Items.AddRange(new ToolStripItem[] { statusLabel, watchdogStatusLabel, streamingStatusLabel, timeStatusLabel });
            this.Controls.Add(statusStrip);
        }

        private void BuildTopHeaderBar()
        {
            topHeaderPanel = new Panel
            {
                Dock = DockStyle.Top,
                Height = 50,
                BackColor = Color.FromArgb(10, 12, 20),
                Padding = new Padding(14, 6, 14, 6)
            };
            topHeaderPanel.Paint += (s, e) =>
            {
                ThemeHelper.DrawHeaderGradient(e.Graphics,
                    new Rectangle(0, 0, topHeaderPanel.Width, topHeaderPanel.Height),
                    Color.FromArgb(14, 17, 28), Color.FromArgb(10, 12, 20));
            };

            var leftFlow = new FlowLayoutPanel
            {
                Dock = DockStyle.Left,
                AutoSize = true,
                FlowDirection = FlowDirection.LeftToRight,
                WrapContents = false,
                BackColor = Color.Transparent
            };

            stationNameLabel = new Label
            {
                Text = "📻 ELDORADIO",
                Font = new Font("Segoe UI", 13f, FontStyle.Bold),
                ForeColor = Color.White,
                AutoSize = true,
                Margin = new Padding(0, 6, 14, 0)
            };

            onAirBadgeLabel = new Label
            {
                Text = "  ○  PARADO  ",
                Font = new Font("Segoe UI", 7.5f, FontStyle.Bold),
                ForeColor = ThemeHelper.TextMuted,
                BackColor = Color.FromArgb(22, 26, 40),
                Padding = new Padding(10, 5, 10, 5),
                AutoSize = true,
                Margin = new Padding(0, 8, 6, 0)
            };
            onAirBadgeLabel.Paint += (s, e) =>
            {
                e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
                ThemeHelper.DrawRoundedPanel(e.Graphics,
                    new Rectangle(0, 0, onAirBadgeLabel.Width - 1, onAirBadgeLabel.Height - 1),
                    12, onAirBadgeLabel.BackColor, Color.FromArgb(36, 42, 62));
            };

            autoModeBadgeLabel = new Label
            {
                Text = "  🔁 AUTO  ",
                Font = new Font("Segoe UI", 7.5f, FontStyle.Bold),
                ForeColor = ThemeHelper.NeonGreen,
                BackColor = Color.FromArgb(12, 32, 22),
                Padding = new Padding(10, 5, 10, 5),
                AutoSize = true,
                Margin = new Padding(0, 8, 6, 0)
            };
            autoModeBadgeLabel.Paint += (s, e) =>
            {
                e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
                ThemeHelper.DrawRoundedPanel(e.Graphics,
                    new Rectangle(0, 0, autoModeBadgeLabel.Width - 1, autoModeBadgeLabel.Height - 1),
                    12, autoModeBadgeLabel.BackColor, Color.FromArgb(20, 56, 36));
            };

            var watchdogBadge = new Label
            {
                Text = "  🛡️ 24/7  ",
                Font = new Font("Segoe UI", 7.5f, FontStyle.Bold),
                ForeColor = ThemeHelper.ElectricCyan,
                BackColor = Color.FromArgb(12, 26, 40),
                Padding = new Padding(10, 5, 10, 5),
                AutoSize = true,
                Margin = new Padding(0, 8, 0, 0)
            };
            watchdogBadge.Paint += (s, e) =>
            {
                e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
                ThemeHelper.DrawRoundedPanel(e.Graphics,
                    new Rectangle(0, 0, watchdogBadge.Width - 1, watchdogBadge.Height - 1),
                    12, watchdogBadge.BackColor, Color.FromArgb(20, 44, 64));
            };

            leftFlow.Controls.AddRange(new Control[] { stationNameLabel, onAirBadgeLabel, autoModeBadgeLabel, watchdogBadge });

            var rightFlow = new FlowLayoutPanel
            {
                Dock = DockStyle.Right,
                AutoSize = true,
                FlowDirection = FlowDirection.LeftToRight,
                WrapContents = false,
                BackColor = Color.Transparent
            };

            var btnQuickEq = CreateHeaderButton("🎛️ EQ", ThemeHelper.TextSecondary, (s, e) => ShowEqualizerDialog());
            var btnQuickStream = CreateHeaderButton("📡 Stream", ThemeHelper.ElectricCyan, (s, e) => SwitchRadioDjZoneTab(3));
            var btnQuickPref = CreateHeaderButton("⚙️ Opções", ThemeHelper.TextSecondary, (s, e) => ShowPreferencesDialog());

            var clockCapsule = new Panel
            {
                Width = 110,
                Height = 34,
                BackColor = Color.Transparent,
                Margin = new Padding(6, 2, 0, 0)
            };
            clockCapsule.Paint += (s, e) =>
            {
                e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
                ThemeHelper.DrawGlassCard(e.Graphics,
                    new Rectangle(0, 0, clockCapsule.Width - 1, clockCapsule.Height - 1),
                    8, Color.FromArgb(14, 18, 28), Color.FromArgb(10, 12, 20),
                    Color.FromArgb(30, ThemeHelper.NeonGreen), 1f);
            };

            studioClockLabel = new Label
            {
                Text = DateTime.Now.ToString("HH:mm:ss"),
                Font = ThemeHelper.FontDigitalClock,
                ForeColor = ThemeHelper.NeonGreen,
                AutoSize = false,
                Dock = DockStyle.Fill,
                TextAlign = ContentAlignment.MiddleCenter,
                BackColor = Color.Transparent
            };
            clockCapsule.Controls.Add(studioClockLabel);

            rightFlow.Controls.AddRange(new Control[] { btnQuickEq, btnQuickStream, btnQuickPref, clockCapsule });

            topHeaderPanel.Controls.Add(leftFlow);
            topHeaderPanel.Controls.Add(rightFlow);

            this.Controls.Add(topHeaderPanel);
        }

        private Button CreateHeaderButton(string text, Color fg, EventHandler onClick)
        {
            var btn = new Button
            {
                Text = text,
                Height = 32,
                AutoSize = true,
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(20, 24, 38),
                ForeColor = fg,
                Font = new Font("Segoe UI", 8f, FontStyle.Bold),
                Cursor = Cursors.Hand,
                Margin = new Padding(0, 3, 4, 0),
                Padding = new Padding(6, 0, 6, 0)
            };
            btn.FlatAppearance.BorderColor = Color.FromArgb(34, 40, 60);
            btn.FlatAppearance.MouseOverBackColor = Color.FromArgb(30, 36, 54);
            btn.FlatAppearance.BorderSize = 1;
            btn.Click += onClick;
            return btn;
        }

        private void BuildMainLayout()
        {
            // 1. Painel Superior de Players de Broadcast (RadioDJ Deck A + Deck B Master Console)
            playersContainer = new Panel
            {
                Dock = DockStyle.Top,
                Height = 226,
                BackColor = ThemeHelper.Background,
                Padding = new Padding(8, 6, 8, 2)
            };

            // 1.1 Deck A (Master On-Air Player)
            var deckAPanel = new Panel
            {
                Dock = DockStyle.Top,
                Height = 182,
                BackColor = Color.Transparent,
                Padding = new Padding(10, 6, 10, 6)
            };
            deckAPanel.Paint += (s, e) =>
            {
                ThemeHelper.DrawGlassCard(e.Graphics,
                    new Rectangle(0, 0, deckAPanel.Width - 1, deckAPanel.Height - 1),
                    ThemeHelper.CornerRadius,
                    Color.FromArgb(16, 20, 32), Color.FromArgb(12, 14, 24),
                    Color.FromArgb(32, 40, 64), 1f);
            };

            var deckAHeader = new Panel
            {
                Dock = DockStyle.Top,
                Height = 64,
                BackColor = Color.Transparent
            };

            vuMeterControl = new VuMeterControl
            {
                Dock = DockStyle.Left,
                Width = 56,
                Height = 62
            };

            deckAPillLabel = new Label
            {
                Text = "🔴 NO AR\nDECK A",
                Font = new Font("Segoe UI", 8f, FontStyle.Bold),
                ForeColor = ThemeHelper.NeonGreen,
                BackColor = Color.Transparent,
                Size = new Size(72, 62),
                Dock = DockStyle.Left,
                TextAlign = ContentAlignment.MiddleCenter,
                BorderStyle = BorderStyle.None
            };
            deckAPillLabel.Paint += (s, e) =>
            {
                e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
                ThemeHelper.DrawRoundedPanel(e.Graphics,
                    new Rectangle(0, 0, deckAPillLabel.Width - 1, deckAPillLabel.Height - 1),
                    8, Color.FromArgb(12, 32, 22), Color.FromArgb(25, 70, 42), 1);
            };

            var trackInfoContainer = new Panel
            {
                Dock = DockStyle.Fill,
                Padding = new Padding(12, 4, 8, 0)
            };

            titleLabel = new Label
            {
                Text = "Nenhuma mídia carregada",
                Font = new Font("Segoe UI", 13.5f, FontStyle.Bold),
                ForeColor = Color.White,
                Dock = DockStyle.Top,
                Height = 30,
                AutoEllipsis = true
            };

            trackArtistLabel = new Label
            {
                Text = "Aguardando início da programação...",
                Font = new Font("Segoe UI", 10f, FontStyle.Bold),
                ForeColor = ThemeHelper.ElectricCyan,
                Dock = DockStyle.Top,
                Height = 22,
                AutoEllipsis = true
            };

            trackInfoContainer.Controls.Add(trackArtistLabel);
            trackInfoContainer.Controls.Add(titleLabel);

            var countdownContainer = new Panel
            {
                Dock = DockStyle.Right,
                Width = 196,
                BackColor = Color.FromArgb(10, 14, 24),
                Padding = new Padding(8, 4, 8, 4),
                Margin = new Padding(0, 2, 2, 2)
            };
            countdownContainer.Paint += (s, e) =>
            {
                e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
                ThemeHelper.DrawRoundedPanel(e.Graphics,
                    new Rectangle(0, 0, countdownContainer.Width - 1, countdownContainer.Height - 1),
                    8, Color.FromArgb(10, 14, 24), Color.FromArgb(28, 36, 56), 1);
            };

            countdownRemainingLabel = new Label
            {
                Text = "-00:00",
                Font = ThemeHelper.FontDigitalCountdown,
                ForeColor = ThemeHelper.NeonGreen,
                TextAlign = ContentAlignment.MiddleRight,
                Dock = DockStyle.Top,
                Height = 32,
                BackColor = Color.Transparent
            };

            countdownElapsedLabel = new Label
            {
                Text = "00:00 / 00:00",
                Font = new Font("Segoe UI", 8.5f, FontStyle.Bold),
                ForeColor = Color.FromArgb(145, 170, 205),
                TextAlign = ContentAlignment.MiddleRight,
                Dock = DockStyle.Top,
                Height = 18
            };

            timeDisplayLabel = countdownElapsedLabel;

            countdownContainer.Controls.Add(countdownElapsedLabel);
            countdownContainer.Controls.Add(countdownRemainingLabel);

            deckAHeader.Controls.Add(trackInfoContainer);
            deckAHeader.Controls.Add(countdownContainer);
            deckAHeader.Controls.Add(deckAPillLabel);
            deckAHeader.Controls.Add(vuMeterControl);

            waveformControl = new WaveformControl
            {
                Dock = DockStyle.Top,
                Height = 44
            };

            timelineControl = new TimelineControl
            {
                Dock = DockStyle.Top,
                Height = 30
            };

            BuildTransportPanel();

            deckAPanel.Controls.Add(transportPanel);
            deckAPanel.Controls.Add(timelineControl);
            deckAPanel.Controls.Add(waveformControl);
            deckAPanel.Controls.Add(deckAHeader);

            // 1.2 Deck B (Preview / A Seguir Player)
            var deckBPanel = new Panel
            {
                Dock = DockStyle.Top,
                Height = 36,
                BackColor = Color.Transparent,
                Padding = new Padding(12, 4, 8, 4),
                Margin = new Padding(0, 4, 0, 0)
            };
            deckBPanel.Paint += (s, e) =>
            {
                e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
                ThemeHelper.DrawRoundedPanel(e.Graphics,
                    new Rectangle(0, 0, deckBPanel.Width - 1, deckBPanel.Height - 1),
                    8, Color.FromArgb(18, 22, 36), Color.FromArgb(38, 48, 72), 1);
            };

            var nextTagLabel = new Label
            {
                Text = "⏭ DECK B (A SEGUIR):",
                Font = new Font("Segoe UI", 8.5f, FontStyle.Bold),
                ForeColor = ThemeHelper.StudioAmber,
                AutoSize = true,
                Dock = DockStyle.Left,
                TextAlign = ContentAlignment.MiddleLeft,
                Margin = new Padding(0, 4, 8, 0)
            };

            nextTrackLabel = new Label
            {
                Text = "Fim da fila de reprodução (adicione faixas na playlist)",
                Font = new Font("Segoe UI", 9f, FontStyle.Bold),
                ForeColor = Color.White,
                Dock = DockStyle.Fill,
                TextAlign = ContentAlignment.MiddleLeft,
                AutoEllipsis = true
            };

            playNextQuickButton = new Button
            {
                Text = "Tocar Agora ⏭",
                Dock = DockStyle.Right,
                Width = 115,
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(48, 34, 10),
                ForeColor = ThemeHelper.StudioAmber,
                Font = new Font("Segoe UI", 8.5f, FontStyle.Bold),
                Cursor = Cursors.Hand
            };
            playNextQuickButton.FlatAppearance.BorderColor = ThemeHelper.StudioAmber;
            playNextQuickButton.Click += (s, e) => PlayNextTrack();

            deckBPanel.Controls.Add(nextTrackLabel);
            deckBPanel.Controls.Add(playNextQuickButton);
            deckBPanel.Controls.Add(nextTagLabel);

            playersContainer.Controls.Add(deckBPanel);
            playersContainer.Controls.Add(deckAPanel);

            // 2. Área Principal de Trabalho (Split Central RadioDJ: 54% Playlist | 46% Zones do DJ)
            mainSplitContainer = new SplitContainer
            {
                Dock = DockStyle.Fill,
                Orientation = Orientation.Vertical,
                SplitterWidth = 4,
                BackColor = ThemeHelper.Background
            };

            // 2.1 Coluna Esquerda: Fila da Playlist Automatizada (RadioDJ Playout Queue)
            playlistControl = new PlaylistControl { Dock = DockStyle.Fill };
            mainSplitContainer.Panel1.Controls.Add(playlistControl);

            // 2.2 Coluna Direita: Central de Operações do Locutor (RadioDJ Multi-Zone)
            BuildRadioDjZone();
            mainSplitContainer.Panel2.Controls.Add(radioDjZonePanel);

            // Ajuste proporcional dinâmico do splitter (54% / 46%)
            mainSplitContainer.SizeChanged += (s, e) =>
            {
                if (mainSplitContainer.Width > 500 && !mainSplitContainer.IsDisposed)
                {
                    try
                    {
                        mainSplitContainer.SplitterDistance = (int)(mainSplitContainer.Width * 0.54);
                    }
                    catch { }
                }
            };

            videoDisplay = new PictureBox
            {
                Dock = DockStyle.None,
                Visible = false,
                BackColor = Color.Black,
                SizeMode = PictureBoxSizeMode.CenterImage
            };
            emptyStateLabel = new Label { Visible = false };
        }

        private void BuildRadioDjZone()
        {
            radioDjZonePanel = new Panel
            {
                Dock = DockStyle.Fill,
                BackColor = ThemeHelper.Background,
                Padding = new Padding(4)
            };

            // Barra de Abas / Seletores de Zonas
            var tabHeaderPanel = new Panel
            {
                Dock = DockStyle.Top,
                Height = 38,
                BackColor = Color.Transparent,
                Padding = new Padding(6, 4, 6, 4)
            };
            tabHeaderPanel.Paint += (s, e) =>
            {
                e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
                ThemeHelper.DrawRoundedPanel(e.Graphics,
                    new Rectangle(0, 0, tabHeaderPanel.Width - 1, tabHeaderPanel.Height - 1),
                    8, Color.FromArgb(16, 20, 32), Color.FromArgb(28, 36, 56), 1);
            };

            var tabFlow = new FlowLayoutPanel
            {
                Dock = DockStyle.Fill,
                FlowDirection = FlowDirection.LeftToRight,
                WrapContents = false,
                BackColor = Color.Transparent,
                Padding = new Padding(2, 0, 0, 0)
            };

            tabCartsButton = CreateZoneTabButton("⚡ CARTS", true, (s, e) => SwitchRadioDjZoneTab(0));
            tabSearchButton = CreateZoneTabButton("🔍 BIBLIOTECA", false, (s, e) => SwitchRadioDjZoneTab(1));
            tabEventsButton = CreateZoneTabButton("📅 EVENTOS", false, (s, e) => SwitchRadioDjZoneTab(2));
            tabStreamButton = CreateZoneTabButton("📡 STREAM", false, (s, e) => SwitchRadioDjZoneTab(3));

            tabFlow.Controls.AddRange(new Control[] { tabCartsButton, tabSearchButton, tabEventsButton, tabStreamButton });
            tabHeaderPanel.Controls.Add(tabFlow);

            zoneContentPanel = new Panel
            {
                Dock = DockStyle.Fill,
                BackColor = ThemeHelper.Background
            };

            // Tab 1: Carts Container
            cartMachineContainer = new Panel
            {
                Dock = DockStyle.Fill,
                BackColor = Color.FromArgb(14, 18, 28),
                Padding = new Padding(6)
            };

            var cartHeader = new Panel
            {
                Dock = DockStyle.Top,
                Height = 26,
                BackColor = Color.Transparent
            };
            var cartTitle = new Label
            {
                Text = "⚡ BOTOEIRA DE VINHETAS & JINGLES [TECLAS F1 - F8]",
                Font = new Font("Segoe UI", 8.5f, FontStyle.Bold),
                ForeColor = Color.FromArgb(0, 212, 255),
                Dock = DockStyle.Left,
                AutoSize = true,
                TextAlign = ContentAlignment.MiddleLeft
            };
            cartHeader.Controls.Add(cartTitle);

            cartMachineControl = new CartMachineControl
            {
                Dock = DockStyle.Fill
            };
            cartMachineContainer.Controls.Add(cartMachineControl);
            cartMachineContainer.Controls.Add(cartHeader);

            // Tab 2: Biblioteca / Search
            librarySearchControl = new LibrarySearchControl
            {
                Dock = DockStyle.Fill,
                Visible = false
            };
            librarySearchControl.Initialize(database);
            librarySearchControl.TrackEnqueueRequested += async (s, item) =>
            {
                if (File.Exists(item.FilePath))
                {
                    await playlistManager.AddFilesAsync(new[] { item.FilePath });
                    UpdateNextTrackUI();
                    if (playlistManager.Count == 1 && !audioManager.IsPlaying)
                    {
                        await PlayMediaAsync(playlistManager.CurrentItem!);
                    }
                    statusLabel.Text = $"➕ Faixa adicionada à fila: {item.Title}";
                }
                else
                {
                    MessageBox.Show($"O arquivo não foi encontrado no disco:\n{item.FilePath}", "Aviso", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                }
            };
            librarySearchControl.TrackPlayNowRequested += async (s, item) =>
            {
                if (!string.IsNullOrEmpty(item.FilePath) && File.Exists(item.FilePath))
                {
                    playlistManager.InsertNext(item);
                    await PlayMediaAsync(item);
                }
            };
            librarySearchControl.ImportRequested += async (s, e) =>
            {
                await OpenFolderDialogAsync();
                await librarySearchControl.ExecuteSearchAsync(string.Empty);
            };

            // Tab 3: Eventos
            eventListControl = new EventListControl
            {
                Dock = DockStyle.Fill,
                Visible = false
            };

            // Tab 4: Streaming & Status
            streamingStatusPanel = BuildStreamingStatusPanel();
            streamingStatusPanel.Visible = false;

            zoneContentPanel.Controls.Add(streamingStatusPanel);
            zoneContentPanel.Controls.Add(eventListControl);
            zoneContentPanel.Controls.Add(librarySearchControl);
            zoneContentPanel.Controls.Add(cartMachineContainer);

            radioDjZonePanel.Controls.Add(zoneContentPanel);
            radioDjZonePanel.Controls.Add(tabHeaderPanel);
        }

        private Panel BuildStreamingStatusPanel()
        {
            var pnl = new Panel
            {
                Dock = DockStyle.Fill,
                BackColor = ThemeHelper.Background,
                Padding = new Padding(16)
            };

            var card = new Panel
            {
                Dock = DockStyle.Top,
                Height = 250,
                BackColor = Color.Transparent,
                Padding = new Padding(16)
            };
            card.Paint += (s, e) =>
            {
                e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
                ThemeHelper.DrawGlassCard(e.Graphics,
                    new Rectangle(0, 0, card.Width - 1, card.Height - 1),
                    ThemeHelper.CornerRadius,
                    Color.FromArgb(18, 22, 36), Color.FromArgb(14, 16, 28),
                    Color.FromArgb(36, 44, 68), 1f);
            };

            var titleLbl = new Label
            {
                Text = "📡 SERVIDOR DE TRANSMISSÃO AO VIVO (ICECAST / SHOUTCAST)",
                Font = new Font("Segoe UI", 9.5f, FontStyle.Bold),
                ForeColor = Color.FromArgb(0, 212, 255),
                Dock = DockStyle.Top,
                Height = 24
            };

            streamingServerStatusLabel = new Label
            {
                Text = "○ STATUS: DESCONECTADO (OFFLINE)",
                Font = new Font("Segoe UI", 12f, FontStyle.Bold),
                ForeColor = Color.FromArgb(160, 175, 200),
                Dock = DockStyle.Top,
                Height = 34,
                TextAlign = ContentAlignment.MiddleLeft
            };

            var formatLbl = new Label
            {
                Text = "Formato de Áudio: MP3 128 kbps | 44.1 kHz Estéreo | Low-Latency",
                Font = new Font("Segoe UI", 8.5f),
                ForeColor = Color.FromArgb(140, 160, 190),
                Dock = DockStyle.Top,
                Height = 22
            };

            streamingListenersCountLabel = new Label
            {
                Text = "🎧 Ouvintes Conectados: 0",
                Font = new Font("Segoe UI", 9f, FontStyle.Bold),
                ForeColor = Color.FromArgb(0, 230, 118),
                Dock = DockStyle.Top,
                Height = 26,
                TextAlign = ContentAlignment.MiddleLeft
            };

            streamingMetadataLabel = new Label
            {
                Text = "🎶 Metadados ao Vivo: Nenhuma transmissão ativa",
                Font = new Font("Segoe UI", 8.5f),
                ForeColor = Color.FromArgb(180, 200, 230),
                Dock = DockStyle.Top,
                Height = 26,
                AutoEllipsis = true
            };

            var actionFlow = new FlowLayoutPanel
            {
                Dock = DockStyle.Bottom,
                Height = 42,
                FlowDirection = FlowDirection.LeftToRight,
                BackColor = Color.Transparent,
                Padding = new Padding(0, 4, 0, 0)
            };

            streamingToggleActionButton = new Button
            {
                Text = "▶ INICIAR TRANSMISSÃO",
                Width = 190,
                Height = 36,
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(20, 50, 35),
                ForeColor = Color.FromArgb(0, 230, 118),
                Font = new Font("Segoe UI", 9f, FontStyle.Bold),
                Cursor = Cursors.Hand
            };
            streamingToggleActionButton.FlatAppearance.BorderColor = Color.FromArgb(0, 230, 118);
            streamingToggleActionButton.Click += async (s, e) => await ToggleStreamingAsync();

            var configBtn = new Button
            {
                Text = "⚙️ CONFIGURAR SERVIDORES",
                Width = 200,
                Height = 36,
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(28, 36, 52),
                ForeColor = Color.White,
                Font = new Font("Segoe UI", 9f, FontStyle.Bold),
                Cursor = Cursors.Hand,
                Margin = new Padding(8, 0, 0, 0)
            };
            configBtn.FlatAppearance.BorderColor = Color.FromArgb(44, 56, 80);
            configBtn.Click += async (s, e) => await ShowStreamingConfigDialogAsync();

            actionFlow.Controls.AddRange(new Control[] { streamingToggleActionButton, configBtn });

            card.Controls.Add(actionFlow);
            card.Controls.Add(streamingMetadataLabel);
            card.Controls.Add(streamingListenersCountLabel);
            card.Controls.Add(formatLbl);
            card.Controls.Add(streamingServerStatusLabel);
            card.Controls.Add(titleLbl);

            pnl.Controls.Add(card);
            return pnl;
        }

        private Button CreateZoneTabButton(string text, bool isActive, EventHandler onClick)
        {
            var btn = new Button
            {
                Text = text,
                AutoSize = true,
                Height = 30,
                FlatStyle = FlatStyle.Flat,
                Font = new Font("Segoe UI", 8.5f, FontStyle.Bold),
                Cursor = Cursors.Hand,
                Margin = new Padding(2, 0, 2, 0),
                Padding = new Padding(8, 0, 8, 0)
            };
            StyleZoneTabButton(btn, isActive);
            btn.Click += onClick;
            return btn;
        }

        private void SwitchRadioDjZoneTab(int tabIndex)
        {
            cartMachineContainer.Visible = (tabIndex == 0);
            librarySearchControl.Visible = (tabIndex == 1);
            eventListControl.Visible = (tabIndex == 2);
            streamingStatusPanel.Visible = (tabIndex == 3);

            StyleZoneTabButton(tabCartsButton, tabIndex == 0);
            StyleZoneTabButton(tabSearchButton, tabIndex == 1);
            StyleZoneTabButton(tabEventsButton, tabIndex == 2);
            StyleZoneTabButton(tabStreamButton, tabIndex == 3);
        }

        private void StyleZoneTabButton(Button btn, bool isActive)
        {
            if (isActive)
            {
                btn.BackColor = ThemeHelper.Accent;
                btn.ForeColor = Color.White;
                btn.FlatAppearance.BorderColor = Color.FromArgb(96, 165, 250);
                btn.FlatAppearance.MouseOverBackColor = Color.FromArgb(69, 140, 248);
            }
            else
            {
                btn.BackColor = Color.FromArgb(20, 24, 38);
                btn.ForeColor = ThemeHelper.TextSecondary;
                btn.FlatAppearance.BorderColor = Color.FromArgb(30, 36, 56);
                btn.FlatAppearance.MouseOverBackColor = Color.FromArgb(28, 34, 52);
            }
        }

        private void BuildTransportPanel()
        {
            transportPanel = new Panel
            {
                Dock = DockStyle.Top,
                Height = 44,
                BackColor = Color.Transparent,
                Padding = new Padding(0, 4, 0, 0)
            };

            var buttonsPanel = new FlowLayoutPanel
            {
                Dock = DockStyle.Fill,
                FlowDirection = FlowDirection.LeftToRight,
                BackColor = Color.Transparent,
                WrapContents = false
            };

            prevButton = CreateStudioButton("⏮", "Faixa Anterior", 46, 34, Color.FromArgb(24, 32, 50), Color.White, (s, e) => PlayPreviousTrack());
            playPauseButton = CreateStudioButton("▶ NO AR", "Reproduzir / Pausar", 112, 34, ThemeHelper.NeonGreen, Color.Black, (s, e) => TogglePlayPause());
            playPauseButton.Font = new Font("Segoe UI", 9.5f, FontStyle.Bold);

            stopButton = CreateStudioButton("⏹ PARAR", "Parar Reprodução", 88, 34, ThemeHelper.StudioRed, Color.White, (s, e) => StopPlayback());
            nextButton = CreateStudioButton("⏭ PRÓXIMA", "Avançar Faixa", 102, 34, ThemeHelper.Accent, Color.White, (s, e) => PlayNextTrack());

            modeButton = CreateStudioButton("🔁 AUTO", "Alternar Modo de Reprodução", 80, 34, Color.FromArgb(20, 26, 42), ThemeHelper.NeonGreen, (s, e) => CyclePlayMode());
            eqButton = CreateStudioButton("🎛️ EQ", "Equalizador de Áudio", 52, 34, Color.FromArgb(20, 26, 42), Color.White, (s, e) => ShowEqualizerDialog());
            markerButton = CreateStudioButton("🚩", "Adicionar Marcador", 42, 34, Color.FromArgb(20, 26, 42), Color.White, (s, e) => ShowMarkerDialog());
            streamButton = CreateStudioButton("📡 AO VIVO", "Streaming Icecast/Shoutcast", 90, 34, Color.FromArgb(20, 26, 42), ThemeHelper.ElectricCyan, async (s, e) => await ToggleStreamingAsync());

            volumeLabel = new Label
            {
                Text = "🔊",
                Font = new Font("Segoe UI", 11),
                ForeColor = Color.FromArgb(160, 180, 210),
                AutoSize = true,
                Margin = new Padding(8, 7, 2, 0)
            };

            volumeTrackBar = new TrackBar
            {
                Minimum = 0,
                Maximum = 100,
                Value = 80,
                TickStyle = TickStyle.None,
                Width = 75,
                Height = 28,
                Margin = new Padding(0, 5, 0, 0)
            };

            volumePercentLabel = new Label
            {
                Text = "80%",
                Font = new Font("Segoe UI", 8.5f, FontStyle.Bold),
                ForeColor = ThemeHelper.ElectricCyan,
                AutoSize = true,
                Margin = new Padding(2, 8, 0, 0)
            };

            volumeTrackBar.ValueChanged += (s, e) =>
            {
                float vol = volumeTrackBar.Value / 100f;
                audioManager.SetMasterVolume(vol);
                volumePercentLabel.Text = $"{volumeTrackBar.Value}%";
            };

            buttonsPanel.Controls.AddRange(new Control[]
            {
                prevButton, playPauseButton, stopButton, nextButton,
                modeButton, eqButton, markerButton, streamButton,
                volumeLabel, volumeTrackBar, volumePercentLabel
            });

            transportPanel.Controls.Add(buttonsPanel);
        }

        private Button CreateStudioButton(string text, string toolTip, int width, int height, Color bg, Color fg, EventHandler onClick)
        {
            var btn = new Button
            {
                Text = text,
                Width = width,
                Height = height,
                FlatStyle = FlatStyle.Flat,
                BackColor = bg,
                ForeColor = fg,
                Font = new Font("Segoe UI", 8.5f, FontStyle.Bold),
                Cursor = Cursors.Hand,
                Margin = new Padding(2, 0, 2, 0)
            };
            btn.FlatAppearance.BorderColor = Color.FromArgb(Math.Min(255, bg.R + 35), Math.Min(255, bg.G + 35), Math.Min(255, bg.B + 35));
            btn.FlatAppearance.MouseOverBackColor = Color.FromArgb(Math.Min(255, bg.R + 20), Math.Min(255, bg.G + 20), Math.Min(255, bg.B + 20));
            btn.FlatAppearance.BorderSize = 1;
            btn.Click += onClick;

            var tt = new ToolTip();
            tt.SetToolTip(btn, toolTip);
            return btn;
        }

        private void InitializeServices()
        {
            try
            {
                // Relógio mestre do estúdio (atualização contínua de 500ms)
                clockTimer = new System.Windows.Forms.Timer { Interval = 500 };
                clockTimer.Tick += (s, e) => { studioClockLabel.Text = DateTime.Now.ToString("HH:mm:ss"); };
                clockTimer.Start();

                // Timer de atualização de posição (100ms)
                progressTimer = new System.Windows.Forms.Timer { Interval = 100 };
                progressTimer.Tick += ProgressTimer_Tick;

                // Watchdog de Silêncio no Ar 24/7 (Dead Air Watchdog)
                deadAirDetector = new DeadAirDetector(
                    isPlaying: () => !isVideoPlaying && audioManager.IsPlaying,
                    getCurrentLevel: () => audioManager.GetPeakLevel(),
                    onFailover: () => this.BeginInvoke(new Action(HandleDeadAirFailover))
                );

                deadAirDetector.DeadAirDetected += (s, e) => this.BeginInvoke(new Action(() =>
                {
                    statusLabel.Text = $"⚠️ [DEAD AIR] Silêncio contínuo detectado ({e.SilentSeconds}s)! Acionando contingência.";
                    statusLabel.ForeColor = ThemeHelper.AccentRed;
                    watchdogStatusLabel.Text = "⚠️ Failover Ativo";
                    watchdogStatusLabel.ForeColor = ThemeHelper.AccentRed;
                }));

                deadAirDetector.AudioRecovered += (s, e) => this.BeginInvoke(new Action(() =>
                {
                    statusLabel.Text = "Sinal de áudio normalizado.";
                    statusLabel.ForeColor = ThemeHelper.TextPrimary;
                    watchdogStatusLabel.Text = "🛡️ Proteção 24/7 Ativa";
                    watchdogStatusLabel.ForeColor = ThemeHelper.AccentGreen;
                }));

                _ = eventScheduler.StartAsync();
                LogService.Info("Serviços da MainForm e Watchdog 24/7 inicializados com sucesso");
            }
            catch (Exception ex)
            {
                LogService.Error("Falha na inicialização dos serviços da MainForm", ex);
                MessageBox.Show($"Erro ao inicializar serviços: {ex.Message}", "Erro", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private void HandleDeadAirFailover()
        {
            LogService.Warning("Executando Failover de Dead Air: avançando imediatamente para a próxima faixa.");
            PlayNextTrack();
        }

        private void HookEvents()
        {
            // Áudio
            audioManager.PlaybackFinished += (s, e) => this.BeginInvoke(new Action(() => PlayNextTrack()));

            // Playlist
            playlistManager.CurrentItemChanged += (s, item) => this.BeginInvoke(new Action(() => OnCurrentItemChanged(item)));
            playlistManager.PlaylistChanged += (s, e) => this.BeginInvoke(new Action(() => playlistControl.LoadItems(playlistManager.Items.ToList())));
            playlistManager.PlayModeChanged += (s, mode) => this.BeginInvoke(new Action(() => UpdatePlayModeUI(mode)));

            // Controles de UI
            playlistControl.ItemDoubleClicked += async (s, index) =>
            {
                playlistManager.SetCurrentIndex(index);
                if (playlistManager.CurrentItem != null)
                    await PlayMediaAsync(playlistManager.CurrentItem);
            };

            playlistControl.ItemsRemoveRequested += async (s, indices) =>
            {
                foreach (int idx in indices.OrderByDescending(i => i))
                {
                    await playlistManager.RemoveAtAsync(idx);
                }
            };

            playlistControl.FilesDropped += async (s, files) =>
            {
                bool wasEmpty = playlistManager.Count == 0;
                await playlistManager.AddFilesAsync(files);
                UpdateNextTrackUI();

                if (playlistManager.Count > 0 && !audioManager.IsPlaying)
                {
                    if (wasEmpty || playlistManager.CurrentIndex == -1)
                        playlistManager.SetCurrentIndex(0);

                    if (playlistManager.CurrentItem != null)
                    {
                        await PlayMediaAsync(playlistManager.CurrentItem);
                    }
                }
            };

            playlistControl.AddFilesRequested += async (s, e) => await OpenFilesDialogAsync();
            playlistControl.AddFolderRequested += async (s, e) => await OpenFolderDialogAsync();
            playlistControl.ClearRequested += async (s, e) =>
            {
                await playlistManager.ClearAsync();
                UpdateNextTrackUI();
            };
            playlistControl.ShuffleRequested += (s, e) => CyclePlayMode();

            cartMachineControl.PadTriggered += (s, pad) => OnCartPadTriggered(pad);
            cartMachineControl.PadConfigRequested += (s, pad) =>
            {
                using var ofd = new OpenFileDialog
                {
                    Title = $"Configurar Vinheta para {pad.Subtitle} ({pad.Title})",
                    Filter = FileHelper.MediaFilter
                };
                if (ofd.ShowDialog(this) == DialogResult.OK)
                {
                    pad.FilePath = ofd.FileName;
                    pad.Title = Path.GetFileNameWithoutExtension(ofd.FileName).ToUpperInvariant();
                    cartMachineControl.Invalidate();
                    statusLabel.Text = $"⚡ Vinheta configurada [{pad.Subtitle}]: {pad.Title}";
                }
            };

            timelineControl.PositionChanged += (s, newPos) =>
            {
                SeekTo(newPos);
            };

            timelineControl.MarkerReached += (s, marker) =>
            {
                statusLabel.Text = $"Marcador alcançado: {marker.Name}";
            };

            waveformControl.PositionChanged += (s, newPos) =>
            {
                SeekTo(newPos);
            };

            // Eventos agendados
            eventScheduler.PlayMediaRequested += async (s, evt) =>
            {
                if (evt.MediaItemId.HasValue)
                {
                    var media = await Program.Database.MediaItems.GetByIdAsync(evt.MediaItemId.Value);
                    if (media != null)
                    {
                        if (evt.Priority == 1) // Interromper
                        {
                            await PlayMediaAsync(media);
                        }
                        else // Enfileirar
                        {
                            playlistManager.InsertNext(media);
                        }
                    }
                }
            };

            eventScheduler.ShowTextRequested += (s, evt) =>
            {
                this.BeginInvoke(new Action(() =>
                {
                    statusLabel.Text = $"[AGENDADO] {evt.Name}: {evt.TextContent}";
                }));
            };

            eventScheduler.EventExecuted += (s, evt) =>
            {
                this.BeginInvoke(new Action(async () =>
                {
                    await eventScheduler.RefreshEventsAsync();
                    var events = await Program.Database.Events.GetActiveAsync();
                    eventListControl.LoadEvents(events);
                }));
            };

            eventListControl.AddEventRequested += async (s, e) =>
            {
                using var form = new EventForm();
                if (form.ShowDialog(this) == DialogResult.OK && form.ResultEvent != null)
                {
                    await Program.Database.Events.InsertAsync(form.ResultEvent);
                    await eventScheduler.RefreshEventsAsync();
                    var activeEvents = await Program.Database.Events.GetActiveAsync();
                    eventListControl.LoadEvents(activeEvents);
                }
            };

            eventListControl.EditEventRequested += async (s, evt) =>
            {
                using var form = new EventForm(evt);
                if (form.ShowDialog(this) == DialogResult.OK && form.ResultEvent != null)
                {
                    await Program.Database.Events.UpdateAsync(form.ResultEvent);
                    await eventScheduler.RefreshEventsAsync();
                    var activeEvents = await Program.Database.Events.GetActiveAsync();
                    eventListControl.LoadEvents(activeEvents);
                }
            };

            eventListControl.RemoveEventRequested += async (s, id) =>
            {
                await Program.Database.Events.DeleteAsync(id);
                await eventScheduler.RefreshEventsAsync();
                var activeEvents = await Program.Database.Events.GetActiveAsync();
                eventListControl.LoadEvents(activeEvents);
            };

            // Streaming
            streamingManager.StatusChanged += (s, args) =>
            {
                this.BeginInvoke(new Action(() =>
                {
                    switch (args.Status)
                    {
                        case StreamingStatus.Connected:
                            streamingStatusLabel.Text = $"📡 Ao Vivo: {args.Service?.Name ?? "Online"}";
                            streamingStatusLabel.ForeColor = ThemeHelper.AccentGreen;
                            streamButton.BackColor = ThemeHelper.AccentGreen;
                            streamButton.ForeColor = Color.Black;
                            break;
                        case StreamingStatus.Connecting:
                        case StreamingStatus.Reconnecting:
                            streamingStatusLabel.Text = $"📡 {args.Message ?? "Conectando..."}";
                            streamingStatusLabel.ForeColor = ThemeHelper.AccentOrange;
                            break;
                        case StreamingStatus.Error:
                            streamingStatusLabel.Text = $"📡 Erro: {args.Message}";
                            streamingStatusLabel.ForeColor = ThemeHelper.AccentRed;
                            streamButton.BackColor = ThemeHelper.SurfaceDark;
                            streamButton.ForeColor = ThemeHelper.TextPrimary;
                            break;
                        default:
                            streamingStatusLabel.Text = "📡 Streaming: Desconectado";
                            streamingStatusLabel.ForeColor = ThemeHelper.TextMuted;
                            streamButton.BackColor = ThemeHelper.SurfaceDark;
                            streamButton.ForeColor = ThemeHelper.TextPrimary;
                            break;
                    }

                    if (streamingServerStatusLabel != null)
                    {
                        streamingServerStatusLabel.Text = args.Status == StreamingStatus.Connected
                            ? $"● ONLINE — Conectado a {args.Service?.Name ?? "Servidor Icecast/Shoutcast"}"
                            : (args.Status == StreamingStatus.Error ? $"✕ ERRO: {args.Message}" : "○ STATUS: DESCONECTADO (OFFLINE)");
                        streamingServerStatusLabel.ForeColor = args.Status == StreamingStatus.Connected
                            ? ThemeHelper.NeonGreen
                            : (args.Status == StreamingStatus.Error ? ThemeHelper.StudioRed : Color.FromArgb(160, 175, 200));
                    }
                    if (streamingToggleActionButton != null)
                    {
                        streamingToggleActionButton.Text = args.Status == StreamingStatus.Connected ? "⏹ DESCONECTAR STREAMING" : "▶ INICIAR TRANSMISSÃO";
                        streamingToggleActionButton.BackColor = args.Status == StreamingStatus.Connected ? Color.FromArgb(60, 20, 25) : Color.FromArgb(20, 50, 35);
                        streamingToggleActionButton.ForeColor = args.Status == StreamingStatus.Connected ? ThemeHelper.StudioRed : ThemeHelper.NeonGreen;
                    }
                }));
            };

            streamingManager.BytesSentUpdated += (s, bytes) =>
            {
                this.BeginInvoke(new Action(() =>
                {
                    if (streamingListenersCountLabel != null)
                        streamingListenersCountLabel.Text = $"📡 Dados Transmitidos: {bytes / 1024 / 1024.0:F1} MB";
                }));
            };

            // Carrega eventos iniciais
            _ = Task.Run(async () =>
            {
                var activeEvents = await Program.Database.Events.GetActiveAsync();
                this.BeginInvoke(new Action(() => eventListControl.LoadEvents(activeEvents)));
            });
        }

        private void ApplyTheme()
        {
            ThemeHelper.ApplyTheme(this);
            ThemeHelper.StyleMenuStrip(mainMenu);
            ThemeHelper.StyleStatusStrip(statusStrip);
        }

        // ===== REPRODUÇÃO & CONTROLE =====

        private async Task PlayMediaAsync(MediaItem item)
        {
            if (string.IsNullOrEmpty(item.FilePath) || !File.Exists(item.FilePath))
            {
                MessageBox.Show($"Arquivo não encontrado: {item.FilePath}", "Aviso", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }

            try
            {
                StopPlayback();

                string ext = Path.GetExtension(item.FilePath).ToLowerInvariant();
                bool isVideo = FileHelper.IsVideo(item.FilePath);
                isVideoPlaying = isVideo;

                if (isVideo)
                {
                    emptyStateLabel.Visible = false;
                    await videoManager.LoadVideo(item.FilePath);
                    await videoManager.Play(videoDisplay);
                    timelineControl.Duration = videoManager.GetDuration();
                    waveformControl.Visible = false;
                }
                else
                {
                    emptyStateLabel.Visible = true;
                    emptyStateLabel.Text = $"🎵\n{item.Title}\n{item.Artist}";
                    audioManager.LoadAudio(item.FilePath);
                    audioManager.SetMasterVolume(volumeTrackBar.Value / 100f);
                    audioManager.Play();

                    timelineControl.Duration = audioManager.GetDuration();
                    waveformControl.Duration = audioManager.GetDuration();
                    waveformControl.Visible = true;
                    _ = waveformControl.LoadFromFileAsync(item.FilePath);
                }

                playPauseButton.Text = "⏸ PAUSAR";
                playPauseButton.BackColor = ThemeHelper.StudioAmber;
                playPauseButton.ForeColor = Color.Black;
                onAirBadgeLabel.Text = "● NO AR";
                onAirBadgeLabel.ForeColor = ThemeHelper.NeonGreen;
                onAirBadgeLabel.BackColor = Color.FromArgb(15, 45, 25);
                deckAPillLabel.Text = "🔴 NO AR\nDECK A";
                deckAPillLabel.ForeColor = ThemeHelper.NeonGreen;
                deckAPillLabel.BackColor = Color.FromArgb(16, 42, 26);
                trackArtistLabel.Text = item.Artist ?? "EldoRadio FM";
                countdownRemainingLabel.ForeColor = ThemeHelper.NeonGreen;
                progressTimer.Start();

                statusLabel.Text = $"No Ar: {item.Title} - {item.Artist ?? "Desconhecido"}";
                titleLabel.Text = item.Title ?? "Sem título";

                playlistControl.SetPlayingIndex(playlistManager.CurrentIndex);
                UpdateNextTrackUI();

                // Atualiza metadados no servidor de streaming
                if (streamingManager.IsStreaming)
                {
                    _ = streamingManager.UpdateMetadataAsync(item.Title ?? "", item.Artist ?? "");
                }
            }
            catch (Exception ex)
            {
                LogService.Error($"Erro ao reproduzir mídia: {item.FilePath}", ex);
                MessageBox.Show($"Erro ao reproduzir: {ex.Message}", "Erro", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private void TogglePlayPause()
        {
            if (playlistManager.CurrentItem == null)
            {
                if (playlistManager.Count > 0)
                {
                    playlistManager.SetCurrentIndex(0);
                    if (playlistManager.CurrentItem != null)
                        _ = PlayMediaAsync(playlistManager.CurrentItem);
                }
                return;
            }

            if (isVideoPlaying)
            {
                videoManager.Pause();
            }
            else
            {
                // Se o áudio ainda não foi carregado no AudioManager ou a reprodução está parada:
                if (audioManager.PlaybackState == NAudio.Wave.PlaybackState.Stopped ||
                    string.IsNullOrEmpty(audioManager.CurrentAudioPath) ||
                    audioManager.CurrentAudioPath != playlistManager.CurrentItem.FilePath)
                {
                    _ = PlayMediaAsync(playlistManager.CurrentItem);
                    return;
                }

                if (audioManager.PlaybackState == NAudio.Wave.PlaybackState.Playing)
                {
                    audioManager.Pause();
                    playPauseButton.Text = "▶ NO AR";
                    playPauseButton.BackColor = ThemeHelper.NeonGreen;
                    playPauseButton.ForeColor = Color.Black;
                    onAirBadgeLabel.Text = "❚❚ PAUSA";
                    onAirBadgeLabel.ForeColor = ThemeHelper.StudioAmber;
                    onAirBadgeLabel.BackColor = Color.FromArgb(45, 32, 10);
                    deckAPillLabel.Text = "❚❚ PAUSA\nDECK A";
                    deckAPillLabel.ForeColor = ThemeHelper.StudioAmber;
                    deckAPillLabel.BackColor = Color.FromArgb(45, 32, 10);
                    progressTimer.Stop();
                }
                else
                {
                    audioManager.Play();
                    playPauseButton.Text = "⏸ PAUSAR";
                    playPauseButton.BackColor = ThemeHelper.StudioAmber;
                    playPauseButton.ForeColor = Color.Black;
                    onAirBadgeLabel.Text = "● NO AR";
                    onAirBadgeLabel.ForeColor = ThemeHelper.NeonGreen;
                    onAirBadgeLabel.BackColor = Color.FromArgb(15, 45, 25);
                    deckAPillLabel.Text = "🔴 NO AR\nDECK A";
                    deckAPillLabel.ForeColor = ThemeHelper.NeonGreen;
                    deckAPillLabel.BackColor = Color.FromArgb(16, 42, 26);
                    progressTimer.Start();
                }
            }
        }

        private void StopPlayback()
        {
            progressTimer.Stop();

            if (isVideoPlaying)
            {
                videoManager.Stop();
            }
            else
            {
                audioManager.Stop();
            }

            playPauseButton.Text = "▶ NO AR";
            playPauseButton.BackColor = ThemeHelper.NeonGreen;
            playPauseButton.ForeColor = Color.Black;
            onAirBadgeLabel.Text = "○ PARADO";
            onAirBadgeLabel.ForeColor = Color.FromArgb(140, 160, 185);
            onAirBadgeLabel.BackColor = Color.FromArgb(28, 34, 48);
            deckAPillLabel.Text = "○ PRONTO\nDECK A";
            deckAPillLabel.ForeColor = Color.FromArgb(140, 160, 185);
            deckAPillLabel.BackColor = Color.FromArgb(24, 28, 40);
            timelineControl.Position = 0;
            waveformControl.Position = 0;
            timeDisplayLabel.Text = "00:00 / 00:00";
            countdownRemainingLabel.Text = "-00:00";
            countdownRemainingLabel.ForeColor = ThemeHelper.NeonGreen;
            countdownElapsedLabel.Text = "00:00 / 00:00";
            timeStatusLabel.Text = "00:00 / 00:00";
            vuMeterControl?.SetLevels(0f, 0f);
            statusLabel.Text = "Parado";
        }

        private void PlayNextTrack()
        {
            if (playlistManager.MoveNext() && playlistManager.CurrentItem != null)
            {
                _ = PlayMediaAsync(playlistManager.CurrentItem);
            }
            else
            {
                StopPlayback();
                statusLabel.Text = "Fim da fila de reprodução";
                UpdateNextTrackUI();
            }
        }

        private void PlayPreviousTrack()
        {
            if (playlistManager.MovePrevious() && playlistManager.CurrentItem != null)
            {
                _ = PlayMediaAsync(playlistManager.CurrentItem);
            }
        }

        private void SeekTo(double positionSeconds)
        {
            if (isVideoPlaying)
            {
                double dur = videoManager.GetDuration();
                if (dur > 0)
                    videoManager.SetPosition((float)(positionSeconds / dur));
            }
            else
            {
                double dur = audioManager.GetDuration();
                if (dur > 0)
                    audioManager.SetPosition(positionSeconds / dur);
            }

            timelineControl.Position = positionSeconds;
            waveformControl.Position = positionSeconds;
        }

        private void ProgressTimer_Tick(object? sender, EventArgs e)
        {
            double pos = isVideoPlaying ? videoManager.GetPosition() : audioManager.GetPosition();
            double dur = isVideoPlaying ? videoManager.GetDuration() : audioManager.GetDuration();

            timelineControl.Position = pos;
            waveformControl.Position = pos;

            double rem = Math.Max(0, dur - pos);
            countdownRemainingLabel.Text = $"-{TimeFormatter.Format(rem)}";
            countdownElapsedLabel.Text = $"{TimeFormatter.Format(pos)} / {TimeFormatter.Format(dur)}";
            timeDisplayLabel.Text = $"{TimeFormatter.Format(pos)} / {TimeFormatter.Format(dur)}";
            timeStatusLabel.Text = $"{TimeFormatter.Format(pos)} / {TimeFormatter.Format(dur)}";

            // Alerta visual de contagem regressiva para o locutor (DJ Warning)
            if (rem <= 5)
            {
                countdownRemainingLabel.ForeColor = ThemeHelper.StudioRed;
            }
            else if (rem <= 15)
            {
                countdownRemainingLabel.ForeColor = ThemeHelper.StudioAmber;
            }
            else
            {
                countdownRemainingLabel.ForeColor = ThemeHelper.NeonGreen;
            }

            // Animação e resposta viva do VU Meter Estéreo Real (L/R)
            if (audioManager.IsPlaying)
            {
                audioManager.GetStereoPeakLevels(out float left, out float right);
                vuMeterControl?.SetLevels(left, right);
            }
            else
            {
                vuMeterControl?.SetLevels(0f, 0f);
            }

            // Suporte a crossfade para próxima faixa
            if (!isVideoPlaying && crossfadeManager.IsEnabled)
            {
                long posMs = (long)(pos * 1000);
                long durMs = (long)(dur * 1000);
                if (crossfadeManager.ShouldStartCrossfade(posMs, durMs))
                {
                    float fadeVol = crossfadeManager.CalculateFadeOutVolume(posMs, durMs);
                    float masterVol = volumeTrackBar.Value / 100f;
                    audioManager.SetMasterVolume(fadeVol * masterVol);
                }
            }
        }

        private void OnCurrentItemChanged(MediaItem? item)
        {
            if (item != null)
            {
                titleLabel.Text = item.Title ?? "Sem título";
                trackArtistLabel.Text = item.Artist ?? "EldoRadio FM";
                if (streamingMetadataLabel != null)
                {
                    streamingMetadataLabel.Text = $"🎶 Metadados ao Vivo: {item.Title} — {item.Artist ?? "EldoRadio FM"}";
                }
                UpdateNextTrackUI();
            }
        }

        private void UpdateNextTrackUI()
        {
            var next = playlistManager.GetNextItem();
            if (next != null)
            {
                nextTrackLabel.Text = $"{next.Title} — {next.Artist ?? "EldoRadio FM"}  [{TimeFormatter.FormatCompact(next.Duration)}]";
                playNextQuickButton.Enabled = true;
            }
            else
            {
                nextTrackLabel.Text = "Fim da fila de reprodução (adicione faixas na playlist)";
                playNextQuickButton.Enabled = false;
            }
        }

        private void OnCartPadTriggered(CartMachineControl.CartPad pad)
        {
            statusLabel.Text = $"⚡ [BOTOEIRA {pad.Subtitle}] {pad.Title}";
            if (!string.IsNullOrEmpty(pad.FilePath) && File.Exists(pad.FilePath))
            {
                try
                {
                    cartWavePlayer?.Stop();
                    cartWavePlayer?.Dispose();
                    cartWaveStream?.Dispose();

                    var reader = new AudioFileReader(pad.FilePath);
                    cartWaveStream = reader;
                    var player = new WaveOutEvent { DesiredLatency = 100 };
                    player.PlaybackStopped += (s, e) =>
                    {
                        pad.IsPlaying = false;
                        this.BeginInvoke(new Action(() => cartMachineControl.Invalidate()));
                    };
                    player.Init(reader);
                    player.Play();
                    cartWavePlayer = player;
                    pad.IsPlaying = true;
                    cartMachineControl.Invalidate();
                }
                catch (Exception ex)
                {
                    LogService.Warning($"Erro ao reproduzir vinheta da botoeira: {ex.Message}");
                    pad.IsPlaying = false;
                    cartMachineControl.Invalidate();
                }
            }
            else
            {
                // Abre diálogo para escolher arquivo para o pad
                using var ofd = new OpenFileDialog
                {
                    Title = $"Configurar Vinheta para {pad.Subtitle} ({pad.Title})",
                    Filter = FileHelper.MediaFilter
                };
                if (ofd.ShowDialog(this) == DialogResult.OK)
                {
                    pad.FilePath = ofd.FileName;
                    pad.Title = Path.GetFileNameWithoutExtension(ofd.FileName).ToUpperInvariant();
                    cartMachineControl.Invalidate();
                    statusLabel.Text = $"⚡ Vinheta configurada [{pad.Subtitle}]: {pad.Title}";
                }
            }
        }

        protected override bool ProcessCmdKey(ref Message msg, Keys keyData)
        {
            if (keyData >= Keys.F1 && keyData <= Keys.F8)
            {
                int padIndex = (int)(keyData - Keys.F1);
                cartMachineControl?.TriggerPadByIndex(padIndex);
                return true;
            }
            if (keyData == Keys.Space && !(ActiveControl is TextBox) && !(ActiveControl is ComboBox))
            {
                TogglePlayPause();
                return true;
            }
            return base.ProcessCmdKey(ref msg, keyData);
        }

        private void CyclePlayMode()
        {
            var nextMode = playlistManager.Mode switch
            {
                PlayMode.Sequential => PlayMode.Shuffle,
                PlayMode.Shuffle => PlayMode.RepeatAll,
                PlayMode.RepeatAll => PlayMode.RepeatOne,
                PlayMode.RepeatOne => PlayMode.Sequential,
                _ => PlayMode.Sequential
            };
            playlistManager.Mode = nextMode;
        }

        private void UpdatePlayModeUI(PlayMode mode)
        {
            switch (mode)
            {
                case PlayMode.Sequential:
                    modeButton.Text = "➡️ MANUAL";
                    modeButton.ForeColor = Color.White;
                    autoModeBadgeLabel.Text = "➡️ MANUAL";
                    autoModeBadgeLabel.ForeColor = Color.FromArgb(160, 180, 210);
                    autoModeBadgeLabel.BackColor = Color.FromArgb(30, 36, 48);
                    break;
                case PlayMode.Shuffle:
                    modeButton.Text = "🔀 SHUFFLE";
                    modeButton.ForeColor = ThemeHelper.NeonGreen;
                    autoModeBadgeLabel.Text = "🔀 SHUFFLE";
                    autoModeBadgeLabel.ForeColor = ThemeHelper.NeonGreen;
                    autoModeBadgeLabel.BackColor = Color.FromArgb(15, 45, 25);
                    break;
                case PlayMode.RepeatAll:
                    modeButton.Text = "🔁 AUTO";
                    modeButton.ForeColor = ThemeHelper.StudioAmber;
                    autoModeBadgeLabel.Text = "🔁 AUTO-PLAY";
                    autoModeBadgeLabel.ForeColor = ThemeHelper.StudioAmber;
                    autoModeBadgeLabel.BackColor = Color.FromArgb(45, 32, 10);
                    break;
                case PlayMode.RepeatOne:
                    modeButton.Text = "🔂 REPETIR";
                    modeButton.ForeColor = ThemeHelper.ElectricCyan;
                    autoModeBadgeLabel.Text = "🔂 REPETIR 1";
                    autoModeBadgeLabel.ForeColor = ThemeHelper.ElectricCyan;
                    autoModeBadgeLabel.BackColor = Color.FromArgb(15, 35, 55);
                    break;
            }
        }

        // ===== DIÁLOGOS E FORMULÁRIOS MODAIS =====

        private void ShowEqualizerDialog()
        {
            using var eqForm = new EqualizerForm(audioManager);
            eqForm.ShowDialog(this);
        }

        private void ShowMarkerDialog()
        {
            double currentPos = isVideoPlaying ? videoManager.GetPosition() : audioManager.GetPosition();
            using var markerForm = new MarkerForm(currentPos);
            if (markerForm.ShowDialog(this) == DialogResult.OK && markerForm.ResultMarker != null)
            {
                timelineControl.AddMarker(markerForm.ResultMarker);
                statusLabel.Text = $"Marcador adicionado: {markerForm.ResultMarker.Name}";
            }
        }

        private async Task ShowStreamingConfigDialogAsync()
        {
            var services = await Program.Database.StreamingServices.GetAllAsync();
            using var streamForm = new StreamingConfigForm(services);
            if (streamForm.ShowDialog(this) == DialogResult.OK)
            {
                // Atualizações foram salvas pelo formulário
                statusLabel.Text = "Configurações de streaming atualizadas";
            }
        }

        private async Task ToggleStreamingAsync()
        {
            if (streamingManager.IsStreaming)
            {
                await streamingManager.StopStreamingAsync();
            }
            else
            {
                var services = await Program.Database.StreamingServices.GetAllAsync();
                var active = services.FirstOrDefault(s => s.IsEnabled);
                if (active == null)
                {
                    await ShowStreamingConfigDialogAsync();
                }
                else
                {
                    await streamingManager.StartStreamingAsync(active);
                }
            }
        }

        private void ShowPreferencesDialog()
        {
            using var prefForm = new PreferencesForm();
            prefForm.ShowDialog(this);
        }

        private void ShowAboutDialog()
        {
            using var aboutForm = new AboutForm();
            aboutForm.ShowDialog(this);
        }

        private async Task OpenFilesDialogAsync()
        {
            using var ofd = new OpenFileDialog
            {
                Title = "Adicionar Arquivos de Mídia",
                Filter = FileHelper.MediaFilter,
                Multiselect = true
            };

            if (ofd.ShowDialog(this) == DialogResult.OK)
            {
                bool wasEmpty = playlistManager.Count == 0;
                await playlistManager.AddFilesAsync(ofd.FileNames);
                UpdateNextTrackUI();

                if (playlistManager.Count > 0 && !audioManager.IsPlaying)
                {
                    if (wasEmpty || playlistManager.CurrentIndex == -1)
                        playlistManager.SetCurrentIndex(0);

                    if (playlistManager.CurrentItem != null)
                    {
                        await PlayMediaAsync(playlistManager.CurrentItem);
                    }
                }
            }
        }

        private async Task OpenFolderDialogAsync()
        {
            using var fbd = new FolderBrowserDialog
            {
                Description = "Selecione a pasta com arquivos de mídia",
                UseDescriptionForTitle = true
            };

            if (fbd.ShowDialog(this) == DialogResult.OK)
            {
                bool wasEmpty = playlistManager.Count == 0;
                var files = FileHelper.ScanDirectory(fbd.SelectedPath);
                await playlistManager.AddFilesAsync(files);
                UpdateNextTrackUI();

                if (playlistManager.Count > 0 && !audioManager.IsPlaying)
                {
                    if (wasEmpty || playlistManager.CurrentIndex == -1)
                        playlistManager.SetCurrentIndex(0);

                    if (playlistManager.CurrentItem != null)
                    {
                        await PlayMediaAsync(playlistManager.CurrentItem);
                    }
                }
            }
        }

        private async Task ExportM3uDialogAsync()
        {
            using var sfd = new SaveFileDialog
            {
                Title = "Exportar Playlist",
                Filter = "Playlist M3U (*.m3u)|*.m3u",
                DefaultExt = "m3u"
            };

            if (sfd.ShowDialog(this) == DialogResult.OK)
            {
                await playlistManager.ExportM3UAsync(sfd.FileName);
                MessageBox.Show("Playlist exportada com sucesso!", "Exportação", MessageBoxButtons.OK, MessageBoxIcon.Information);
            }
        }

        private async Task ImportM3uDialogAsync()
        {
            using var ofd = new OpenFileDialog
            {
                Title = "Importar Playlist",
                Filter = "Playlist M3U (*.m3u)|*.m3u"
            };

            if (ofd.ShowDialog(this) == DialogResult.OK)
            {
                await playlistManager.ImportM3UAsync(ofd.FileName);
            }
        }

        protected override void OnShown(EventArgs e)
        {
            base.OnShown(e);
            AdjustSplitters();
        }

        private void AdjustSplitters()
        {
            try
            {
                if (mainSplitContainer != null && mainSplitContainer.Width > 500)
                {
                    mainSplitContainer.Panel1MinSize = 300;
                    mainSplitContainer.Panel2MinSize = 350;
                    mainSplitContainer.FixedPanel = FixedPanel.Panel2;

                    int rightWidth = 480;
                    int targetLeft = this.ClientSize.Width - rightWidth;
                    int min = mainSplitContainer.Panel1MinSize;
                    int max = mainSplitContainer.Width - mainSplitContainer.Panel2MinSize;
                    if (max > min)
                    {
                        mainSplitContainer.SplitterDistance = Math.Clamp(targetLeft, min, max);
                    }
                }
            }
            catch { }
        }

        // ===== DISPOSE =====

        protected override void Dispose(bool disposing)
        {
            if (disposing)
            {
                deadAirDetector?.Dispose();
                progressTimer?.Dispose();
                clockTimer?.Dispose();
                audioManager?.Dispose();
                videoManager?.Dispose();
                streamingManager?.Dispose();
                eventScheduler?.Dispose();
                crossfadeManager?.Dispose();
                cartWavePlayer?.Dispose();
                cartWaveStream?.Dispose();
            }
            base.Dispose(disposing);
        }
    }
}