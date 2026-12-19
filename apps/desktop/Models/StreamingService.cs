using System;

namespace Eldoradio.Models
{
    public class StreamingService
    {
        public int Id { get; set; }
        public string? Name { get; set; }
        public string? ServerType { get; set; } // Icecast, Shoutcast, RTMP
        public string? ServerUrl { get; set; }
        public int Port { get; set; }
        public string? MountPoint { get; set; }
        public string? Username { get; set; }
        public string? Password { get; set; }
        public string? StreamName { get; set; }
        public string? Description { get; set; }
        public string? Genre { get; set; }
        public int Bitrate { get; set; }
        public string? Format { get; set; } // MP3, AAC, etc
        public bool IsEnabled { get; set; }
        public DateTime LastConnected { get; set; }
        public string? Status { get; set; } // Connected, Disconnected, Error
        public string? ErrorMessage { get; set; }

        public StreamingService()
        {
            IsEnabled = true;
            Status = "Disconnected";
            LastConnected = DateTime.MinValue;
            Name = string.Empty;
            ServerType = string.Empty;
            ServerUrl = string.Empty;
            MountPoint = string.Empty;
            Username = string.Empty;
            Password = string.Empty;
            StreamName = string.Empty;
            Description = string.Empty;
            Genre = string.Empty;
            Format = string.Empty;
            ErrorMessage = string.Empty;
        }
    }
}