using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using System.Windows.Forms;
using Eldoradio.Data;
using Eldoradio.Models;
using Eldoradio.Services.Interfaces;

namespace Eldoradio.Services
{
    /// <summary>
    /// Monitora eventos agendados e dispara ações nos horários configurados.
    /// Executa verificação a cada segundo via Timer.
    /// </summary>
    public class EventScheduler : IEventScheduler
    {
        private readonly DatabaseService database;
        private System.Windows.Forms.Timer checkTimer = null!;
        private List<ScheduledEvent> activeEvents = new();
        private bool isRunning = false;
        private bool isDisposed = false;

        /// <summary>Disparado quando um evento PlayMedia deve executar.</summary>
        public event EventHandler<ScheduledEvent>? PlayMediaRequested;

        /// <summary>Disparado quando um evento ShowText deve executar.</summary>
        public event EventHandler<ScheduledEvent>? ShowTextRequested;

        /// <summary>Disparado quando um evento RunCommand deve executar.</summary>
        public event EventHandler<ScheduledEvent>? RunCommandRequested;

        /// <summary>Disparado quando um evento é executado (para logging/UI).</summary>
        public event EventHandler<ScheduledEvent>? EventExecuted;

        public EventScheduler(DatabaseService database)
        {
            this.database = database;
        }

        // ===== CONTROLE =====

        /// <summary>
        /// Inicia o monitoramento de eventos.
        /// </summary>
        public async Task StartAsync()
        {
            if (isRunning) return;

            // Carrega eventos ativos do banco
            await RefreshEventsAsync();

            // Timer de 1 segundo para verificação
            checkTimer = new System.Windows.Forms.Timer { Interval = 1000 };
            checkTimer.Tick += CheckTimer_Tick;
            checkTimer.Start();

            isRunning = true;
            LogService.Info($"EventScheduler iniciado com {activeEvents.Count} eventos ativos");
        }

        /// <summary>
        /// Para o monitoramento de eventos.
        /// </summary>
        public void Stop()
        {
            checkTimer?.Stop();
            isRunning = false;
            LogService.Info("EventScheduler parado");
        }

        /// <summary>
        /// Recarrega a lista de eventos ativos do banco de dados.
        /// </summary>
        public async Task RefreshEventsAsync()
        {
            try
            {
                activeEvents = await database.Events.GetActiveAsync();
                LogService.Debug($"EventScheduler: {activeEvents.Count} eventos carregados");
            }
            catch (Exception ex)
            {
                LogService.Error("Falha ao carregar eventos agendados", ex);
            }
        }

        // ===== VERIFICAÇÃO =====

        private async void CheckTimer_Tick(object? sender, EventArgs e)
        {
            if (!isRunning || activeEvents.Count == 0) return;

            var now = DateTime.Now;

            foreach (var evt in activeEvents.ToList()) // ToList para evitar modification durante iteração
            {
                if (evt.ShouldTriggerNow())
                {
                    await ExecuteEventAsync(evt);
                }
            }
        }

        private async Task ExecuteEventAsync(ScheduledEvent evt)
        {
            try
            {
                LogService.Info($"Executando evento: '{evt.Name}' (tipo: {evt.Type})");

                // Dispara o handler apropriado
                switch (evt.Type)
                {
                    case Models.Enums.EventType.PlayMedia:
                        PlayMediaRequested?.Invoke(this, evt);
                        break;

                    case Models.Enums.EventType.ShowText:
                        ShowTextRequested?.Invoke(this, evt);
                        break;

                    case Models.Enums.EventType.RunCommand:
                        if (!string.IsNullOrWhiteSpace(evt.TextContent))
                        {
                            Security.SecurityPolicyService.ExecuteCommandSafely(evt.TextContent);
                        }
                        RunCommandRequested?.Invoke(this, evt);
                        break;
                }

                // Marca como executado no banco
                await database.Events.MarkExecutedAsync(evt.Id);
                evt.LastExecuted = DateTime.Now;

                // Se não é recorrente, desabilita
                if (!evt.IsRecurring)
                {
                    evt.IsEnabled = false;
                    await database.Events.UpdateAsync(evt);
                    activeEvents.Remove(evt);
                }

                EventExecuted?.Invoke(this, evt);
            }
            catch (Exception ex)
            {
                LogService.Error($"Erro ao executar evento '{evt.Name}'", ex);
            }
        }

        // ===== GERENCIAMENTO =====

        /// <summary>
        /// Adiciona um novo evento e o persiste no banco.
        /// </summary>
        public async Task<int> AddEventAsync(ScheduledEvent evt)
        {
            int id = await database.Events.InsertAsync(evt);
            evt.Id = id;

            if (evt.IsEnabled)
                activeEvents.Add(evt);

            LogService.Info($"Evento adicionado: '{evt.Name}' às {evt.TriggerTime}");
            return id;
        }

        /// <summary>
        /// Atualiza um evento existente.
        /// </summary>
        public async Task UpdateEventAsync(ScheduledEvent evt)
        {
            await database.Events.UpdateAsync(evt);
            await RefreshEventsAsync();
            LogService.Info($"Evento atualizado: '{evt.Name}'");
        }

        /// <summary>
        /// Remove um evento pelo ID.
        /// </summary>
        public async Task RemoveEventAsync(int eventId)
        {
            await database.Events.DeleteAsync(eventId);
            activeEvents.RemoveAll(e => e.Id == eventId);
            LogService.Info($"Evento removido: ID {eventId}");
        }

        /// <summary>
        /// Retorna a lista atual de eventos ativos.
        /// </summary>
        public List<ScheduledEvent> GetActiveEvents() => new(activeEvents);

        /// <summary>
        /// Retorna o próximo evento a disparar.
        /// </summary>
        public ScheduledEvent? GetNextEvent()
        {
            if (activeEvents.Count == 0) return null;

            var now = DateTime.Now.TimeOfDay;

            // Encontra o próximo evento após o horário atual
            var next = activeEvents
                .Where(e => e.TriggerTimeSpan > now)
                .OrderBy(e => e.TriggerTimeSpan)
                .FirstOrDefault();

            // Se não há evento hoje, pega o primeiro do dia seguinte
            return next ?? activeEvents.OrderBy(e => e.TriggerTimeSpan).FirstOrDefault();
        }

        // ===== CLEANUP =====

        public void Dispose()
        {
            if (!isDisposed)
            {
                Stop();
                checkTimer?.Dispose();
                isDisposed = true;
                GC.SuppressFinalize(this);
            }
        }
    }
}
