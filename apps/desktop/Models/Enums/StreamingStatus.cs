namespace Eldoradio.Models.Enums
{
    /// <summary>
    /// Status de conexão de um serviço de streaming.
    /// </summary>
    public enum StreamingStatus
    {
        /// <summary>Desconectado do servidor.</summary>
        Disconnected,
        /// <summary>Tentando conectar ao servidor.</summary>
        Connecting,
        /// <summary>Conectado e transmitindo.</summary>
        Connected,
        /// <summary>Erro de conexão.</summary>
        Error,
        /// <summary>Reconectando após queda de conexão.</summary>
        Reconnecting
    }
}
