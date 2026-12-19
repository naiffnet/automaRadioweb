using System;
using System.IO;
using System.Windows.Forms;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Eldoradio.Data;
using Eldoradio.Services;
using Eldoradio.Services.Interfaces;

namespace Eldoradio
{
    /// <summary>
    /// Ponto de entrada do aplicativo com Composição de Inversão de Controle (IoC/DI)
    /// utilizando Microsoft.Extensions.DependencyInjection.
    /// </summary>
    static class Program
    {
        public static IServiceProvider ServiceProvider { get; private set; } = null!;
        public static DatabaseService Database => ServiceProvider.GetRequiredService<DatabaseService>();

        [STAThread]
        static void Main()
        {
            Application.SetHighDpiMode(HighDpiMode.SystemAware);
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            string appDataPath = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                "EldoRadio");

            string logPath = Path.Combine(appDataPath, "logs");
            LogService.Initialize(logPath);

            // Captura exceções não tratadas em threads da UI
            Application.ThreadException += (sender, args) =>
            {
                LogService.Error("Exceção não tratada na thread da UI", args.Exception);
            };

            // Captura exceções não tratadas em threads de background
            AppDomain.CurrentDomain.UnhandledException += (sender, args) =>
            {
                if (args.ExceptionObject is Exception ex)
                {
                    LogService.Error("Exceção não tratada no domínio da aplicação", ex);
                }
            };

            // Define o modo de tratamento de exceções para não exibir diálogos do JIT
            Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);

            try
            {
                // Configuração do Container de Injeção de Dependências
                var services = new ServiceCollection();
                ConfigureServices(services);
                ServiceProvider = services.BuildServiceProvider();

                // Inicializa o Banco de Dados
                var db = ServiceProvider.GetRequiredService<DatabaseService>();
                db.Initialize();

                LogService.Info("Aplicação e Container IoC inicializados com sucesso");

                // Resolve a janela principal via DI
                var mainForm = ServiceProvider.GetRequiredService<MainForm>();
                Application.Run(mainForm);
            }
            catch (Exception ex)
            {
                LogService.Error("Erro fatal na inicialização do EldoRadio", ex);
                MessageBox.Show(
                    $"Erro fatal ao inicializar o EldoRadio:\n\n{ex.Message}",
                    "Erro Fatal",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error);
            }
            finally
            {
                if (ServiceProvider is IDisposable disposable)
                {
                    disposable.Dispose();
                }
                LogService.Info("=== EldoRadio encerrado ===");
            }
        }

        private static void ConfigureServices(IServiceCollection services)
        {
            // Camada de Dados
            services.AddSingleton<DatabaseService>(sp => DatabaseService.CreateDefault());

            // Serviços de Mídia e Automação (Injetados por Interface)
            services.AddSingleton<IAudioEngine, AudioManager>();
            services.AddSingleton<VideoManager>();
            services.AddSingleton<IPlaylistManager, PlaylistManager>();
            services.AddSingleton<IStreamingManager, StreamingManager>();
            services.AddSingleton<IEventScheduler, EventScheduler>();
            services.AddSingleton<CrossfadeManager>();

            // Formulário Principal
            services.AddTransient<MainForm>();
        }
    }
}