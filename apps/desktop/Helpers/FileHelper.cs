using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace Eldoradio.Helpers
{
    /// <summary>
    /// Utilitários para manipulação e filtragem de arquivos de mídia.
    /// Centraliza extensões suportadas e filtros de diálogo.
    /// </summary>
    public static class FileHelper
    {
        // ===== EXTENSÕES SUPORTADAS =====

        public static readonly string[] AudioExtensions = 
        { 
            ".mp3", ".wav", ".flac", ".ogg", ".aac", ".wma", ".m4a" 
        };

        public static readonly string[] VideoExtensions = 
        { 
            ".mp4", ".avi", ".mkv", ".wmv", ".mov", ".webm", ".flv" 
        };

        public static readonly string[] AllMediaExtensions = 
            AudioExtensions.Concat(VideoExtensions).ToArray();

        // ===== FILTROS DE DIÁLOGO =====

        /// <summary>
        /// Filtro para OpenFileDialog que inclui todos os tipos de mídia suportados.
        /// </summary>
        public static string MediaFilter =>
            "Arquivos de Mídia|" + string.Join(";", AllMediaExtensions.Select(e => "*" + e)) +
            "|Arquivos de Áudio|" + string.Join(";", AudioExtensions.Select(e => "*" + e)) +
            "|Arquivos de Vídeo|" + string.Join(";", VideoExtensions.Select(e => "*" + e)) +
            "|Todos os Arquivos|*.*";

        /// <summary>
        /// Filtro para playlists (M3U, PLS).
        /// </summary>
        public static string PlaylistFilter =>
            "Playlists|*.m3u;*.m3u8;*.pls|Todos os Arquivos|*.*";

        // ===== MÉTODOS DE VERIFICAÇÃO =====

        /// <summary>
        /// Verifica se o caminho aponta para um arquivo de áudio suportado.
        /// </summary>
        public static bool IsAudio(string filePath)
        {
            if (string.IsNullOrEmpty(filePath)) return false;
            string ext = Path.GetExtension(filePath).ToLowerInvariant();
            return AudioExtensions.Contains(ext);
        }

        /// <summary>
        /// Verifica se o caminho aponta para um arquivo de vídeo suportado.
        /// </summary>
        public static bool IsVideo(string filePath)
        {
            if (string.IsNullOrEmpty(filePath)) return false;
            string ext = Path.GetExtension(filePath).ToLowerInvariant();
            return VideoExtensions.Contains(ext);
        }

        /// <summary>
        /// Verifica se o caminho aponta para qualquer tipo de mídia suportada.
        /// </summary>
        public static bool IsMedia(string filePath)
        {
            return IsAudio(filePath) || IsVideo(filePath);
        }

        /// <summary>
        /// Retorna o tipo de mídia como string ("audio" ou "video").
        /// </summary>
        public static string GetMediaType(string filePath)
        {
            if (IsAudio(filePath)) return "audio";
            if (IsVideo(filePath)) return "video";
            return "unknown";
        }

        // ===== MÉTODOS DE VARREDURA =====

        /// <summary>
        /// Escaneia um diretório e retorna todos os arquivos de mídia encontrados.
        /// </summary>
        /// <param name="directoryPath">Caminho do diretório a escanear.</param>
        /// <param name="recursive">Se true, inclui subdiretórios.</param>
        /// <returns>Array de caminhos completos dos arquivos de mídia encontrados.</returns>
        public static string[] ScanDirectory(string directoryPath, bool recursive = true)
        {
            if (!Directory.Exists(directoryPath))
                return Array.Empty<string>();

            var searchOption = recursive ? SearchOption.AllDirectories : SearchOption.TopDirectoryOnly;

            try
            {
                return Directory.GetFiles(directoryPath, "*.*", searchOption)
                    .Where(f => IsMedia(f))
                    .OrderBy(f => f, StringComparer.OrdinalIgnoreCase)
                    .ToArray();
            }
            catch (UnauthorizedAccessException)
            {
                // Se não tem permissão para algum subdiretório, tenta sem recursão
                return Directory.GetFiles(directoryPath, "*.*", SearchOption.TopDirectoryOnly)
                    .Where(f => IsMedia(f))
                    .OrderBy(f => f, StringComparer.OrdinalIgnoreCase)
                    .ToArray();
            }
        }

        /// <summary>
        /// Filtra uma lista de caminhos, retornando apenas os que são arquivos de mídia válidos.
        /// Útil para processar drag & drop que pode incluir arquivos não-mídia.
        /// </summary>
        public static string[] FilterMediaFiles(string[] paths)
        {
            var result = new List<string>();

            foreach (var path in paths)
            {
                if (Directory.Exists(path))
                {
                    // Se for um diretório, escaneia recursivamente
                    result.AddRange(ScanDirectory(path));
                }
                else if (File.Exists(path) && IsMedia(path))
                {
                    result.Add(path);
                }
            }

            return result.ToArray();
        }

        /// <summary>
        /// Retorna o formato do arquivo sem o ponto (ex: "mp3", "mp4").
        /// </summary>
        public static string GetFormat(string filePath)
        {
            return Path.GetExtension(filePath).TrimStart('.').ToLowerInvariant();
        }

        /// <summary>
        /// Gera um título legível a partir do nome do arquivo.
        /// Remove extensão e substitui underscores/hífens por espaços.
        /// </summary>
        public static string GetTitleFromFileName(string filePath)
        {
            string name = Path.GetFileNameWithoutExtension(filePath);
            // Substitui separadores comuns por espaços
            name = name.Replace('_', ' ').Replace('-', ' ');
            // Remove espaços duplos
            while (name.Contains("  "))
                name = name.Replace("  ", " ");
            return name.Trim();
        }
    }
}
