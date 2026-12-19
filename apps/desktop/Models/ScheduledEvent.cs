using System;
using Eldoradio.Models.Enums;

namespace Eldoradio.Models
{
    /// <summary>
    /// Representa um evento agendado no sistema de automação.
    /// Pode tocar uma mídia, exibir texto ou executar um comando em um horário específico.
    /// </summary>
    public class ScheduledEvent
    {
        public int Id { get; set; }

        /// <summary>Nome descritivo do evento (ex: "Vinheta das 14h").</summary>
        public string Name { get; set; } = string.Empty;

        /// <summary>Tipo de ação a executar quando o evento disparar.</summary>
        public EventType Type { get; set; } = EventType.PlayMedia;

        /// <summary>Horário de disparo no formato HH:MM:SS.</summary>
        public string TriggerTime { get; set; } = "00:00:00";

        /// <summary>
        /// Dias da semana em que o evento dispara (JSON array).
        /// Exemplo: ["mon","tue","wed","thu","fri"]
        /// Null = todos os dias.
        /// </summary>
        public string? TriggerDays { get; set; }

        /// <summary>ID do item de mídia a reproduzir (quando Type = PlayMedia).</summary>
        public int? MediaItemId { get; set; }

        /// <summary>Conteúdo de texto a exibir (quando Type = ShowText).</summary>
        public string? TextContent { get; set; }

        /// <summary>
        /// Prioridade do evento:
        /// 0 = enfileirar (adiciona como próximo item na playlist)
        /// 1 = interromper (pausa a playlist, executa, e retoma)
        /// </summary>
        public int Priority { get; set; } = 0;

        /// <summary>Se o evento está ativo.</summary>
        public bool IsEnabled { get; set; } = true;

        /// <summary>Se o evento se repete nos dias configurados.</summary>
        public bool IsRecurring { get; set; } = false;

        /// <summary>Data/hora da última execução.</summary>
        public DateTime? LastExecuted { get; set; }

        /// <summary>Data/hora de criação do evento.</summary>
        public DateTime CreatedAt { get; set; } = DateTime.Now;

        // ===== PROPRIEDADES CALCULADAS =====

        /// <summary>Retorna o TimeSpan correspondente ao TriggerTime.</summary>
        public TimeSpan TriggerTimeSpan
        {
            get
            {
                if (TimeSpan.TryParse(TriggerTime, out var ts))
                    return ts;
                return TimeSpan.Zero;
            }
        }

        /// <summary>
        /// Verifica se o evento deve disparar agora, com tolerância de 1 segundo.
        /// </summary>
        public bool ShouldTriggerNow()
        {
            if (!IsEnabled) return false;

            var now = DateTime.Now;
            var diff = Math.Abs((now.TimeOfDay - TriggerTimeSpan).TotalSeconds);

            if (diff > 1.0) return false;

            // Verifica se já executou hoje
            if (LastExecuted.HasValue && LastExecuted.Value.Date == now.Date)
                return false;

            // Verifica dia da semana (se configurado)
            if (!string.IsNullOrEmpty(TriggerDays))
            {
                string today = now.DayOfWeek switch
                {
                    DayOfWeek.Monday => "mon",
                    DayOfWeek.Tuesday => "tue",
                    DayOfWeek.Wednesday => "wed",
                    DayOfWeek.Thursday => "thu",
                    DayOfWeek.Friday => "fri",
                    DayOfWeek.Saturday => "sat",
                    DayOfWeek.Sunday => "sun",
                    _ => ""
                };

                if (!TriggerDays.Contains(today, StringComparison.OrdinalIgnoreCase))
                    return false;
            }

            return true;
        }

        /// <summary>Propriedade de navegação para o item de mídia associado.</summary>
        public MediaItem? MediaItem { get; set; }
    }
}
