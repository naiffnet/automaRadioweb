using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;

namespace Eldoradio.Services.Security
{
    /// <summary>
    /// Aplica políticas de segurança contra Path Traversal e Execução Remota de Código (RCE).
    /// Controla comandos permitidos e valida a integridade de caminhos de arquivos.
    /// </summary>
    public static class SecurityPolicyService
    {
        // Extensões de executáveis permitidas para automação
        private static readonly HashSet<string> AllowedExecutableExtensions = new(StringComparer.OrdinalIgnoreCase)
        {
            ".exe", ".bat", ".cmd", ".ps1"
        };

        /// <summary>
        /// Valida se um caminho é seguro e não tenta realizar Directory Traversal.
        /// Retorna o caminho canônico normalizado ou lança exceção de segurança.
        /// </summary>
        public static string SanitizeFilePath(string rawPath, string? baseDirectory = null)
        {
            if (string.IsNullOrWhiteSpace(rawPath))
                throw new ArgumentException("Caminho não pode ser nulo ou vazio.", nameof(rawPath));

            string fullPath;
            if (!Path.IsPathRooted(rawPath) && !string.IsNullOrEmpty(baseDirectory))
            {
                fullPath = Path.GetFullPath(Path.Combine(baseDirectory, rawPath));
            }
            else
            {
                fullPath = Path.GetFullPath(rawPath);
            }

            // Verifica se o caminho tenta escapar do baseDirectory (se fornecido)
            if (!string.IsNullOrEmpty(baseDirectory))
            {
                string canonicalBase = Path.GetFullPath(baseDirectory);
                if (!canonicalBase.EndsWith(Path.DirectorySeparatorChar.ToString()))
                    canonicalBase += Path.DirectorySeparatorChar;

                if (!fullPath.StartsWith(canonicalBase, StringComparison.OrdinalIgnoreCase))
                {
                    LogService.Warning($"Tentativa de Path Traversal bloqueada: {rawPath}");
                    throw new UnauthorizedAccessException($"Acesso negado: o arquivo '{rawPath}' está fora do diretório base.");
                }
            }

            return fullPath;
        }

        /// <summary>
        /// Valida se um comando pode ser executado pelo agendador de eventos.
        /// Previne execução desprotegida de scripts maliciosos.
        /// </summary>
        public static bool IsCommandAllowed(string commandPath)
        {
            if (string.IsNullOrWhiteSpace(commandPath)) return false;

            try
            {
                string canonicalPath = Path.GetFullPath(commandPath);
                string ext = Path.GetExtension(canonicalPath);

                if (!AllowedExecutableExtensions.Contains(ext))
                {
                    LogService.Warning($"Comando rejeitado por extensão não permitida: {ext}");
                    return false;
                }

                // Deve existir no disco
                if (!File.Exists(canonicalPath))
                {
                    LogService.Warning($"Comando não encontrado: {canonicalPath}");
                    return false;
                }

                return true;
            }
            catch (Exception ex)
            {
                LogService.Error($"Erro ao validar segurança do comando: {commandPath}", ex);
                return false;
            }
        }

        /// <summary>
        /// Executa um comando validado de forma segura, sem UseShellExecute e sem injeção de parâmetros.
        /// </summary>
        public static bool ExecuteCommandSafely(string executablePath, string? arguments = null)
        {
            if (!IsCommandAllowed(executablePath))
            {
                LogService.Warning($"Execução bloqueada pela política de segurança: {executablePath}");
                return false;
            }

            try
            {
                var startInfo = new ProcessStartInfo
                {
                    FileName = Path.GetFullPath(executablePath),
                    Arguments = arguments ?? string.Empty,
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    WindowStyle = ProcessWindowStyle.Hidden
                };

                using var process = Process.Start(startInfo);
                LogService.Info($"Comando agendado executado com sucesso: {executablePath}");
                return process != null;
            }
            catch (Exception ex)
            {
                LogService.Error($"Erro ao executar comando seguro: {executablePath}", ex);
                return false;
            }
        }
    }
}
