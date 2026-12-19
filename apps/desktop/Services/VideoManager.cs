using System;
using System.Drawing;
using System.IO;
using System.Threading.Tasks;
using System.Windows.Forms;
using LibVLCSharp.Shared;
using LibVLCSharp.WinForms;

namespace Eldoradio.Services
{
    public class VideoManager : IDisposable
    {
        private LibVLC libVLC = null!;
        private MediaPlayer mediaPlayer = null!;
        private Media? media;
        private string currentVideoPath = string.Empty;
        private bool isDisposed = false;
        private VideoView videoView = null!;

        public VideoManager()
        {
            Core.Initialize();
            libVLC = new LibVLC();
            mediaPlayer = new MediaPlayer(libVLC);
            videoView = new VideoView();
            videoView.MediaPlayer = mediaPlayer;
            currentVideoPath = string.Empty;
        }

        public async Task LoadVideo(string filePath)
        {
            Stop();
            
            if (File.Exists(filePath))
            {
                currentVideoPath = filePath;
                media = new Media(libVLC, new Uri(filePath));
                
                await media.Parse(MediaParseOptions.ParseNetwork);
                mediaPlayer.Media = media;
            }
            else
            {
                throw new FileNotFoundException("O arquivo de vídeo não foi encontrado.", filePath);
            }
        }

        public Task Play(PictureBox? videoDisplay)
        {
            if (videoDisplay != null)
            {
                videoView.MediaPlayer = mediaPlayer;
                videoDisplay.Controls.Clear();
                videoDisplay.Controls.Add(videoView);
                videoView.Dock = DockStyle.Fill;
            }
            mediaPlayer.Play();
            return Task.CompletedTask;
        }

        public void Pause()
        {
            mediaPlayer.Pause();
        }

        public void Stop()
        {
            mediaPlayer.Stop();
        }

        public double GetPosition()
        {
            if (mediaPlayer.IsPlaying)
            {
                return mediaPlayer.Time / 1000.0; // Convert milliseconds to seconds
            }
            return 0;
        }

        public void SetPosition(double positionPercent)
        {
            if (media != null)
            {
                mediaPlayer.Position = (float)positionPercent;
            }
        }

        public double GetDuration()
        {
            if (media != null)
            {
                return media.Duration / 1000.0; // Convert milliseconds to seconds
            }
            return 0;
        }

        public void Dispose()
        {
            Dispose(true);
            GC.SuppressFinalize(this);
        }

        protected virtual void Dispose(bool disposing)
        {
            if (!isDisposed)
            {
                if (disposing)
                {
                    mediaPlayer.Stop();
                    mediaPlayer.Dispose();
                    mediaPlayer = null!;

                    if (media != null)
                    {
                        media.Dispose();
                        media = null;
                    }

                    libVLC.Dispose();
                    libVLC = null!;
                    
                    videoView.Dispose();
                    videoView = null!;
                }

                isDisposed = true;
            }
        }

        ~VideoManager()
        {
            Dispose(false);
        }
    }
}