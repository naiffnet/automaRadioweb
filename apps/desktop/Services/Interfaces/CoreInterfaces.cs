using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Eldoradio.Models;
using Eldoradio.Models.Enums;
using Eldoradio.Services;
using Eldoradio.Services.Audio;

namespace Eldoradio.Services.Interfaces
{
    /// <summary>Contrato do motor de áudio para desacoplamento e testabilidade.</summary>
    public interface IAudioEngine : IDisposable
    {
        void LoadAudio(string filePath);
        void Play();
        void Pause();
        void Stop();
        void SetMasterVolume(float volume);
        double GetPosition();
        double GetDuration();
        void SetPosition(double percent);
        bool IsPlaying { get; }
        float GetPeakLevel();
        void GetStereoPeakLevels(out float left, out float right);
        event EventHandler? PlaybackFinished;
    }

    /// <summary>Contrato do gerenciador de playlist.</summary>
    public interface IPlaylistManager
    {
        IReadOnlyList<MediaItem> Items { get; }
        MediaItem? CurrentItem { get; }
        int CurrentIndex { get; }
        int Count { get; }
        PlayMode Mode { get; set; }
        Task AddFilesAsync(IEnumerable<string> filePaths);
        Task ClearAsync();
        Task RemoveAtAsync(int index);
        MediaItem? GetNextItem();
        MediaItem? GetPreviousItem();
        MediaItem? PeekNext();
        MediaItem? PeekPrevious();
        bool MoveNext();
        bool MovePrevious();
        void SetCurrentIndex(int index);
        void InsertNext(MediaItem item);
        Task ExportM3UAsync(string filePath);
        Task ImportM3UAsync(string filePath);
        event EventHandler<MediaItem?>? CurrentItemChanged;
        event EventHandler? PlaylistChanged;
        event EventHandler<PlayMode>? PlayModeChanged;
    }

    /// <summary>Contrato do serviço de transmissão e streaming ao vivo.</summary>
    public interface IStreamingManager : IDisposable
    {
        StreamingStatus Status { get; }
        bool IsStreaming { get; }
        StreamingService? ActiveService { get; }
        Task<bool> StartStreamingAsync(StreamingService service);
        Task StopStreamingAsync();
        Task<bool> SendAudioAsync(byte[] buffer, int offset, int count);
        Task UpdateMetadataAsync(string title, string artist);
        event EventHandler<StreamingStatusChangedEventArgs>? StatusChanged;
        event EventHandler<long>? BytesSentUpdated;
    }

    /// <summary>Contrato do agendador de eventos de automação de rádio.</summary>
    public interface IEventScheduler : IDisposable
    {
        Task StartAsync();
        void Stop();
        Task RefreshEventsAsync();
        Task<int> AddEventAsync(ScheduledEvent evt);
        event EventHandler<ScheduledEvent>? PlayMediaRequested;
        event EventHandler<ScheduledEvent>? ShowTextRequested;
        event EventHandler<ScheduledEvent>? RunCommandRequested;
        event EventHandler<ScheduledEvent>? EventExecuted;
    }

    /// <summary>Argumentos do evento de mudança de status de streaming.</summary>
    public class StreamingStatusChangedEventArgs : EventArgs
    {
        public StreamingStatus Status { get; }
        public string? Message { get; }
        public StreamingService? Service { get; }

        public StreamingStatusChangedEventArgs(StreamingStatus status, string? message = null, StreamingService? service = null)
        {
            Status = status;
            Message = message;
            Service = service;
        }
    }
}
