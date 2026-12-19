using System;
using System.IO;
using System.Runtime.CompilerServices;

namespace Eldoradio.Services
{
    /// <summary>
    /// Serviço de logging em arquivo para diagnóstico e troubleshooting.
    /// Thread-safe, com rotação automática de logs (últimos 30 dias).
    /// </summary>
    public static class LogService
    {
        private static string logDirectory = string.Empty;
        private static readonly object lockObj = new();
        private static bool isInitialized = false;

        /// <summary>
        /// Inicializa o serviço de log com o diretório de destino.
        /// Cria o diretório se não existir e limpa logs antigos.
        /// </summary>
        public static void Initialize(string directory)
        {
            logDirectory = directory;

            if (!Directory.Exists(logDirectory))
            {
                Directory.CreateDirectory(logDirectory);
            }

            isInitialized = true;

            // Limpa logs com mais de 30 dias
            CleanOldLogs(30);

            Info("=== EldoRadio iniciado ===");
        }

        /// <summary>
        /// Registra uma mensagem informativa.
        /// </summary>
        public static void Info(string message,
            [CallerMemberName] string caller = "",
            [CallerFilePath] string filePath = "")
        {
            WriteLog("INFO", message, caller, filePath);
        }

        /// <summary>
        /// Registra um aviso.
        /// </summary>
        public static void Warning(string message,
            [CallerMemberName] string caller = "",
            [CallerFilePath] string filePath = "")
        {
            WriteLog("WARN", message, caller, filePath);
        }

        /// <summary>
        /// Registra um erro, opcionalmente com a exceção completa.
        /// </summary>
        public static void Error(string message, Exception? ex = null,
            [CallerMemberName] string caller = "",
            [CallerFilePath] string filePath = "")
        {
            string fullMessage = ex != null
                ? $"{message} | Exception: {ex.GetType().Name}: {ex.Message}\n  StackTrace: {ex.StackTrace}"
                : message;

            WriteLog("ERROR", fullMessage, caller, filePath);
        }

        /// <summary>
        /// Registra uma mensagem de debug (apenas em builds de debug).
        /// </summary>
        [System.Diagnostics.Conditional("DEBUG")]
        public static void Debug(string message,
            [CallerMemberName] string caller = "",
            [CallerFilePath] string filePath = "")
        {
            WriteLog("DEBUG", message, caller, filePath);
        }

        /// <summary>
        /// Retorna o caminho do diretório de logs.
        /// </summary>
        public static string GetLogDirectory() => logDirectory;

        /// <summary>
        /// Retorna o caminho do arquivo de log do dia atual.
        /// </summary>
        public static string GetCurrentLogPath()
        {
            return Path.Combine(logDirectory, $"{DateTime.Now:yyyy-MM-dd}.log");
        }

        // ===== IMPLEMENTAÇÃO INTERNA =====

        private static void WriteLog(string level, string message, string caller, string filePath)
        {
            if (!isInitialized) return;

            try
            {
                string timestamp = DateTime.Now.ToString("HH:mm:ss.fff");
                string sourceFile = Path.GetFileNameWithoutExtension(filePath);
                string logLine = $"[{timestamp}] [{level,-5}] [{sourceFile}.{caller}] {message}";

                string logPath = GetCurrentLogPath();

                lock (lockObj)
                {
                    File.AppendAllText(logPath, logLine + Environment.NewLine);
                }
            }
            catch
            {
                // Falha silenciosa — não podemos logar uma falha de log
            }
        }

        /// <summary>
        /// Remove arquivos de log mais antigos que o número de dias especificado.
        /// </summary>
        private static void CleanOldLogs(int maxAgeDays)
        {
            try
            {
                var cutoffDate = DateTime.Now.AddDays(-maxAgeDays);
                var logFiles = Directory.GetFiles(logDirectory, "*.log");

                foreach (var file in logFiles)
                {
                    var fileDate = File.GetCreationTime(file);
                    if (fileDate < cutoffDate)
                    {
                        File.Delete(file);
                    }
                }
            }
            catch
            {
                // Falha silenciosa na limpeza
            }
        }
    }
}
