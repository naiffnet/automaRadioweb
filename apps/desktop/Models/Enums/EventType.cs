namespace Eldoradio.Models.Enums
{
    /// <summary>
    /// Tipos de evento agendado no sistema de automação.
    /// </summary>
    public enum EventType
    {
        /// <summary>Reproduzir um arquivo de mídia no horário agendado.</summary>
        PlayMedia,
        /// <summary>Exibir uma mensagem de texto na tela.</summary>
        ShowText,
        /// <summary>Executar um comando externo.</summary>
        RunCommand
    }
}
