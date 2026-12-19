using System;
using System.IO;
using System.Threading.Tasks;
using Eldoradio.Helpers;
using Eldoradio.Models;
using NAudio.Wave;

namespace Eldoradio.Services
{
    /// <summary>
    /// Extrai metadados (título, artista, duração, formato) de arquivos de mídia.
    /// Usa NAudio para áudio e FFMpegCore para vídeo.
    /// </summary>
    public static class MetadataExtractor
    {
        /// <summary>
        /// Extrai metadados de um arquivo de mídia e retorna um MediaItem preenchido.
        /// </summary>
        public static async Task<MediaItem> ExtractAsync(string filePath)
        {
            var item = new MediaItem
            {
                FilePath = filePath,
                Format = FileHelper.GetFormat(filePath),
                MediaType = FileHelper.GetMediaType(filePath),
                Title = FileHelper.GetTitleFromFileName(filePath),
                DateAdded = DateTime.Now
            };

            try
            {
                if (FileHelper.IsAudio(filePath))
                {
                    await ExtractAudioMetadataAsync(item, filePath);
                }
                else if (FileHelper.IsVideo(filePath))
                {
                    await ExtractVideoMetadataAsync(item, filePath);
                }
            }
            catch (Exception ex)
            {
                LogService.Warning($"Falha parcial ao extrair metadados de '{filePath}': {ex.Message}");
                // Retorna o item com o que conseguiu extrair
            }

            return item;
        }

        /// <summary>
        /// Extrai metadados de um arquivo de áudio via NAudio.
        /// </summary>
        private static Task ExtractAudioMetadataAsync(MediaItem item, string filePath)
        {
            return Task.Run(() =>
            {
                try
                {
                    using var reader = new AudioFileReader(filePath);
                    item.Duration = reader.TotalTime.TotalSeconds;

                    // Tenta extrair tags ID3 para MP3
                    if (filePath.EndsWith(".mp3", StringComparison.OrdinalIgnoreCase))
                    {
                        try
                        {
                            using var mp3Reader = new Mp3FileReader(filePath);
                            var tag = mp3Reader.Id3v2Tag;
                            if (tag != null)
                            {
                                // NAudio tem suporte limitado a ID3
                                // Para tags completas, pode-se usar TagLibSharp no futuro
                            }
                        }
                        catch
                        {
                            // Tags opcionais - falha silenciosa
                        }
                    }
                }
                catch (Exception ex)
                {
                    LogService.Warning($"Erro ao ler áudio '{filePath}': {ex.Message}");
                    // Tenta alternativa com MediaFoundation
                    try
                    {
                        using var reader = new MediaFoundationReader(filePath);
                        item.Duration = reader.TotalTime.TotalSeconds;
                    }
                    catch
                    {
                        // Deixa duração como 0
                    }
                }
            });
        }

        /// <summary>
        /// Extrai metadados de um arquivo de vídeo via FFMpegCore.
        /// </summary>
        private static async Task ExtractVideoMetadataAsync(MediaItem item, string filePath)
        {
            try
            {
                var mediaInfo = await FFMpegCore.FFProbe.AnalyseAsync(filePath);
                if (mediaInfo != null)
                {
                    item.Duration = mediaInfo.Duration.TotalSeconds;

                    // Extrai metadados do formato
                    if (mediaInfo.Format != null)
                    {
                        // Tags de metadados do contêiner
                        if (mediaInfo.Format.Tags != null)
                        {
                            if (mediaInfo.Format.Tags.TryGetValue("title", out var title) && !string.IsNullOrEmpty(title))
                                item.Title = title;
                            if (mediaInfo.Format.Tags.TryGetValue("artist", out var artist))
                                item.Artist = artist;
                            if (mediaInfo.Format.Tags.TryGetValue("album", out var album))
                                item.Album = album;
                            if (mediaInfo.Format.Tags.TryGetValue("genre", out var genre))
                                item.Genre = genre;
                        }
                    }
                }
            }
            catch (Exception ex)
            {
                LogService.Warning($"FFProbe não disponível para '{filePath}': {ex.Message}");
                // Se FFProbe não está instalado, deixa duração como 0
            }
        }

        /// <summary>
        /// Extrai apenas a duração de um arquivo de mídia (mais rápido que ExtractAsync).
        /// </summary>
        public static async Task<double> GetDurationAsync(string filePath)
        {
            try
            {
                if (FileHelper.IsAudio(filePath))
                {
                    return await Task.Run(() =>
                    {
                        using var reader = new AudioFileReader(filePath);
                        return reader.TotalTime.TotalSeconds;
                    });
                }
                else if (FileHelper.IsVideo(filePath))
                {
                    var mediaInfo = await FFMpegCore.FFProbe.AnalyseAsync(filePath);
                    return mediaInfo?.Duration.TotalSeconds ?? 0;
                }
            }
            catch (Exception ex)
            {
                LogService.Warning($"Falha ao obter duração de '{filePath}': {ex.Message}");
            }

            return 0;
        }
    }
}
