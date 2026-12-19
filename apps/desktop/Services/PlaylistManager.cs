using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Eldoradio.Data;
using Eldoradio.Models;
using Eldoradio.Models.Enums;
using Eldoradio.Services.Interfaces;
using Eldoradio.Services.Security;

namespace Eldoradio.Services
{
    /// <summary>
    /// Gerencia a playlist atual, modos de reprodução, navegação e persistência.
    /// Centraliza toda a lógica de playlist que antes estava espalhada na MainForm.
    /// </summary>
    public class PlaylistManager : IPlaylistManager
    {
        private readonly DatabaseService database;
        private List<MediaItem> items = new();
        private int currentIndex = -1;
        private PlayMode playMode = PlayMode.Sequential;
        private readonly Random random = new();
        private List<int>? shuffleOrder;
        private int shufflePosition = -1;

        // ===== EVENTOS =====

        /// <summary>Disparado quando o item atual muda.</summary>
        public event EventHandler<MediaItem?>? CurrentItemChanged;

        /// <summary>Disparado quando a playlist é modificada (itens adicionados/removidos).</summary>
        public event EventHandler? PlaylistChanged;

        /// <summary>Disparado quando o modo de reprodução muda.</summary>
        public event EventHandler<PlayMode>? PlayModeChanged;

        /// <summary>Disparado quando a reprodução chega ao fim da playlist.</summary>
        public event EventHandler? PlaylistEnded;

        // ===== PROPRIEDADES =====

        /// <summary>Item atualmente selecionado/reproduzindo.</summary>
        public MediaItem? CurrentItem => currentIndex >= 0 && currentIndex < items.Count ? items[currentIndex] : null;

        /// <summary>Índice do item atual.</summary>
        public int CurrentIndex => currentIndex;

        /// <summary>Número total de itens na playlist.</summary>
        public int Count => items.Count;

        /// <summary>Modo de reprodução atual.</summary>
        public PlayMode Mode
        {
            get => playMode;
            set
            {
                if (playMode != value)
                {
                    playMode = value;
                    if (playMode == PlayMode.Shuffle)
                        GenerateShuffleOrder();
                    PlayModeChanged?.Invoke(this, playMode);
                }
            }
        }

        /// <summary>Duração total da playlist em segundos.</summary>
        public double TotalDuration => items.Sum(i => i.Duration);

        /// <summary>Lista somente leitura dos itens.</summary>
        public IReadOnlyList<MediaItem> Items => items.AsReadOnly();

        public PlaylistManager(DatabaseService database)
        {
            this.database = database;
        }

        // ===== CARREGAMENTO =====

        /// <summary>Carrega uma playlist do banco de dados.</summary>
        public async Task LoadPlaylistAsync(int playlistId)
        {
            var playlist = await database.Playlists.GetWithItemsAsync(playlistId);
            if (playlist != null)
            {
                items = playlist.Items;
                currentIndex = items.Count > 0 ? 0 : -1;

                if (playMode == PlayMode.Shuffle)
                    GenerateShuffleOrder();

                PlaylistChanged?.Invoke(this, EventArgs.Empty);
                CurrentItemChanged?.Invoke(this, CurrentItem);
            }
        }

        /// <summary>Carrega itens diretamente (sem persistência).</summary>
        public void LoadItems(List<MediaItem> newItems)
        {
            items = new List<MediaItem>(newItems);
            currentIndex = items.Count > 0 ? 0 : -1;

            if (playMode == PlayMode.Shuffle)
                GenerateShuffleOrder();

            PlaylistChanged?.Invoke(this, EventArgs.Empty);
            CurrentItemChanged?.Invoke(this, CurrentItem);
        }

        // ===== ADIÇÃO / REMOÇÃO =====

        /// <summary>Adiciona um item ao final da playlist.</summary>
        public void AddItem(MediaItem item)
        {
            items.Add(item);

            bool firstItem = (currentIndex == -1);
            if (firstItem)
                currentIndex = 0;

            if (playMode == PlayMode.Shuffle)
                GenerateShuffleOrder();

            PlaylistChanged?.Invoke(this, EventArgs.Empty);

            if (firstItem)
                CurrentItemChanged?.Invoke(this, CurrentItem);
        }

        /// <summary>Adiciona múltiplos itens ao final da playlist.</summary>
        public void AddItems(IEnumerable<MediaItem> newItems)
        {
            items.AddRange(newItems);

            bool firstItem = (currentIndex == -1 && items.Count > 0);
            if (firstItem)
                currentIndex = 0;

            if (playMode == PlayMode.Shuffle)
                GenerateShuffleOrder();

            PlaylistChanged?.Invoke(this, EventArgs.Empty);

            if (firstItem)
                CurrentItemChanged?.Invoke(this, CurrentItem);
        }

        /// <summary>Insere um item como próximo a ser reproduzido.</summary>
        public void InsertNext(MediaItem item)
        {
            int insertAt = currentIndex + 1;
            if (insertAt > items.Count) insertAt = items.Count;
            items.Insert(insertAt, item);

            if (playMode == PlayMode.Shuffle)
                GenerateShuffleOrder();

            PlaylistChanged?.Invoke(this, EventArgs.Empty);
        }

        /// <summary>Remove um item pelo índice.</summary>
        public void RemoveAt(int index)
        {
            if (index < 0 || index >= items.Count) return;

            items.RemoveAt(index);

            if (index < currentIndex)
                currentIndex--;
            else if (index == currentIndex)
            {
                if (currentIndex >= items.Count)
                    currentIndex = items.Count - 1;
                CurrentItemChanged?.Invoke(this, CurrentItem);
            }

            if (playMode == PlayMode.Shuffle)
                GenerateShuffleOrder();

            PlaylistChanged?.Invoke(this, EventArgs.Empty);
        }

        /// <summary>Remove múltiplos itens pelos índices.</summary>
        public void RemoveAt(int[] indices)
        {
            // Ordena do maior ao menor para manter índices válidos
            Array.Sort(indices);
            Array.Reverse(indices);
            foreach (int i in indices)
                RemoveAt(i);
        }

        /// <summary>Limpa toda a playlist.</summary>
        public void Clear()
        {
            items.Clear();
            currentIndex = -1;
            shuffleOrder = null;
            PlaylistChanged?.Invoke(this, EventArgs.Empty);
            CurrentItemChanged?.Invoke(this, null);
        }

        // ===== NAVEGAÇÃO =====

        /// <summary>Avança para o próximo item. Retorna true se avançou, false se chegou ao fim.</summary>
        public bool MoveNext()
        {
            if (items.Count == 0) return false;

            switch (playMode)
            {
                case PlayMode.Sequential:
                    if (currentIndex < items.Count - 1)
                    {
                        currentIndex++;
                        CurrentItemChanged?.Invoke(this, CurrentItem);
                        return true;
                    }
                    PlaylistEnded?.Invoke(this, EventArgs.Empty);
                    return false;

                case PlayMode.RepeatAll:
                    currentIndex = (currentIndex + 1) % items.Count;
                    CurrentItemChanged?.Invoke(this, CurrentItem);
                    return true;

                case PlayMode.RepeatOne:
                    // Mantém o mesmo índice
                    CurrentItemChanged?.Invoke(this, CurrentItem);
                    return true;

                case PlayMode.Shuffle:
                    return MoveNextShuffle();

                default:
                    return false;
            }
        }

        /// <summary>Volta para o item anterior.</summary>
        public bool MovePrevious()
        {
            if (items.Count == 0) return false;

            if (playMode == PlayMode.Shuffle && shuffleOrder != null)
            {
                if (shufflePosition > 0)
                {
                    shufflePosition--;
                    currentIndex = shuffleOrder[shufflePosition];
                    CurrentItemChanged?.Invoke(this, CurrentItem);
                    return true;
                }
                return false;
            }

            if (currentIndex > 0)
            {
                currentIndex--;
                CurrentItemChanged?.Invoke(this, CurrentItem);
                return true;
            }
            else if (playMode == PlayMode.RepeatAll)
            {
                currentIndex = items.Count - 1;
                CurrentItemChanged?.Invoke(this, CurrentItem);
                return true;
            }

            return false;
        }

        /// <summary>Pula para um índice específico.</summary>
        public bool JumpTo(int index)
        {
            if (index < 0 || index >= items.Count) return false;

            currentIndex = index;
            CurrentItemChanged?.Invoke(this, CurrentItem);
            return true;
        }

        // ===== REORDENAÇÃO =====

        /// <summary>Move um item de uma posição para outra.</summary>
        public void MoveItem(int fromIndex, int toIndex)
        {
            if (fromIndex < 0 || fromIndex >= items.Count) return;
            if (toIndex < 0 || toIndex >= items.Count) return;
            if (fromIndex == toIndex) return;

            var item = items[fromIndex];
            items.RemoveAt(fromIndex);
            items.Insert(toIndex, item);

            // Atualiza currentIndex
            if (fromIndex == currentIndex)
                currentIndex = toIndex;
            else if (fromIndex < currentIndex && toIndex >= currentIndex)
                currentIndex--;
            else if (fromIndex > currentIndex && toIndex <= currentIndex)
                currentIndex++;

            PlaylistChanged?.Invoke(this, EventArgs.Empty);
        }

        // ===== PERSISTÊNCIA =====

        /// <summary>Salva a playlist atual no banco de dados.</summary>
        public async Task<int> SaveToPlaylistAsync(string name, string? description = null)
        {
            var playlist = new Playlist
            {
                Name = name,
                Description = description,
                PlaylistType = "manual"
            };

            int playlistId = await database.Playlists.InsertAsync(playlist);

            for (int i = 0; i < items.Count; i++)
            {
                var item = items[i];

                // Insere o MediaItem se não existe no banco
                if (item.Id == 0)
                {
                    var existing = await database.MediaItems.GetByPathAsync(item.FilePath ?? "");
                    if (existing != null)
                    {
                        item.Id = existing.Id;
                    }
                    else
                    {
                        item.Id = await database.MediaItems.InsertAsync(item);
                    }
                }

                await database.Playlists.AddItemAsync(playlistId, item.Id, i);
            }

            return playlistId;
        }

        // ===== SHUFFLE =====

        private void GenerateShuffleOrder()
        {
            shuffleOrder = Enumerable.Range(0, items.Count).ToList();

            // Fisher-Yates shuffle
            for (int i = shuffleOrder.Count - 1; i > 0; i--)
            {
                int j = random.Next(i + 1);
                (shuffleOrder[i], shuffleOrder[j]) = (shuffleOrder[j], shuffleOrder[i]);
            }

            // Garante que o item atual é o primeiro
            if (currentIndex >= 0)
            {
                int pos = shuffleOrder.IndexOf(currentIndex);
                if (pos >= 0)
                {
                    (shuffleOrder[0], shuffleOrder[pos]) = (shuffleOrder[pos], shuffleOrder[0]);
                }
            }

            shufflePosition = 0;
        }

        private bool MoveNextShuffle()
        {
            if (shuffleOrder == null || shuffleOrder.Count == 0) return false;

            if (shufflePosition < shuffleOrder.Count - 1)
            {
                shufflePosition++;
                currentIndex = shuffleOrder[shufflePosition];
                CurrentItemChanged?.Invoke(this, CurrentItem);
                return true;
            }

            // Fim do shuffle
            if (playMode == PlayMode.Shuffle)
            {
                // Gera nova ordem e recomeça
                GenerateShuffleOrder();
                PlaylistEnded?.Invoke(this, EventArgs.Empty);
            }

            return false;
        }

        // ===== MÉTODOS AUXILIARES E INTEGRAÇÃO =====

        /// <summary>Define o índice atual e notifica.</summary>
        public void SetCurrentIndex(int index) => JumpTo(index);

        /// <summary>Consulta a próxima faixa sem avançar a posição da playlist.</summary>
        public MediaItem? PeekNext()
        {
            if (items.Count == 0) return null;

            switch (playMode)
            {
                case PlayMode.Sequential:
                    if (currentIndex >= 0 && currentIndex < items.Count - 1)
                        return items[currentIndex + 1];
                    return null;

                case PlayMode.RepeatAll:
                    if (items.Count == 0) return null;
                    int nextIdx = (currentIndex + 1) % items.Count;
                    return items[nextIdx];

                case PlayMode.RepeatOne:
                    return CurrentItem;

                case PlayMode.Shuffle:
                    if (shuffleOrder != null && shufflePosition >= 0 && shufflePosition < shuffleOrder.Count - 1)
                    {
                        int sIdx = shuffleOrder[shufflePosition + 1];
                        return (sIdx >= 0 && sIdx < items.Count) ? items[sIdx] : null;
                    }
                    return null;

                default:
                    if (currentIndex >= 0 && currentIndex < items.Count - 1)
                        return items[currentIndex + 1];
                    return null;
            }
        }

        /// <summary>Consulta a faixa anterior sem retroceder a posição da playlist.</summary>
        public MediaItem? PeekPrevious()
        {
            if (items.Count == 0) return null;

            if (playMode == PlayMode.Shuffle && shuffleOrder != null)
            {
                if (shufflePosition > 0 && shufflePosition <= shuffleOrder.Count)
                {
                    int prevIdx = shuffleOrder[shufflePosition - 1];
                    return (prevIdx >= 0 && prevIdx < items.Count) ? items[prevIdx] : null;
                }
                return null;
            }

            if (currentIndex > 0 && currentIndex < items.Count)
                return items[currentIndex - 1];

            return null;
        }

        /// <summary>Retorna a próxima faixa para visualização no Deck B (sem alterar o índice).</summary>
        public MediaItem? GetNextItem() => PeekNext();

        /// <summary>Retorna a faixa anterior para visualização (sem alterar o índice).</summary>
        public MediaItem? GetPreviousItem() => PeekPrevious();

        /// <summary>Limpa a playlist assincronamente.</summary>
        public async Task ClearAsync()
        {
            Clear();
            await Task.CompletedTask;
        }

        /// <summary>Remove um item pelo índice assincronamente.</summary>
        public async Task RemoveAtAsync(int index)
        {
            RemoveAt(index);
            await Task.CompletedTask;
        }

        /// <summary>
        /// Adiciona arquivos de mídia extraindo seus metadados.
        /// </summary>
        public async Task AddFilesAsync(IEnumerable<string> filePaths)
        {
            var newItems = new List<MediaItem>();

            foreach (var path in filePaths)
            {
                if (System.IO.File.Exists(path))
                {
                    try
                    {
                        var item = await MetadataExtractor.ExtractAsync(path);
                        newItems.Add(item);
                    }
                    catch (Exception ex)
                    {
                        LogService.Warning($"Erro ao extrair metadados de {path}: {ex.Message}");
                        newItems.Add(new MediaItem
                        {
                            FilePath = path,
                            Title = System.IO.Path.GetFileNameWithoutExtension(path)
                        });
                    }
                }
            }

            if (newItems.Count > 0)
            {
                AddItems(newItems);
            }
        }

        /// <summary>
        /// Exporta a playlist atual para o formato M3U.
        /// </summary>
        public async Task ExportM3UAsync(string filePath)
        {
            var sb = new System.Text.StringBuilder();
            sb.AppendLine("#EXTM3U");

            foreach (var item in items)
            {
                int durationSeconds = (int)item.Duration;
                string artist = string.IsNullOrWhiteSpace(item.Artist) ? "Desconhecido" : item.Artist;
                string title = string.IsNullOrWhiteSpace(item.Title) ? System.IO.Path.GetFileNameWithoutExtension(item.FilePath ?? "") : item.Title;

                sb.AppendLine($"#EXTINF:{durationSeconds},{artist} - {title}");
                sb.AppendLine(item.FilePath);
            }

            await System.IO.File.WriteAllTextAsync(filePath, sb.ToString(), System.Text.Encoding.UTF8);
            LogService.Info($"Playlist exportada para M3U: {filePath} ({items.Count} faixas)");
        }

        /// <summary>
        /// Importa uma playlist M3U e adiciona os arquivos encontrados à lista.
        /// </summary>
        public async Task ImportM3UAsync(string filePath)
        {
            if (!System.IO.File.Exists(filePath)) return;

            var lines = await System.IO.File.ReadAllLinesAsync(filePath);
            var filePaths = new List<string>();
            string basePath = System.IO.Path.GetDirectoryName(filePath) ?? "";

            foreach (var rawLine in lines)
            {
                string line = rawLine.Trim();
                if (string.IsNullOrWhiteSpace(line) || line.StartsWith("#")) continue;

                string fullPath = line;
                try
                {
                    fullPath = SecurityPolicyService.SanitizeFilePath(line, basePath);
                }
                catch (Exception ex)
                {
                    LogService.Warning($"Caminho inseguro rejeitado no M3U ({line}): {ex.Message}");
                    continue;
                }

                if (System.IO.File.Exists(fullPath))
                {
                    filePaths.Add(fullPath);
                }
            }

            if (filePaths.Count > 0)
            {
                await AddFilesAsync(filePaths);
                LogService.Info($"M3U importado com sucesso: {filePath} ({filePaths.Count} faixas adicionadas)");
            }
        }
    }
}
