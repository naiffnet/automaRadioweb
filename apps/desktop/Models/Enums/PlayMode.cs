namespace Eldoradio.Models.Enums
{
    /// <summary>
    /// Modos de reprodução da playlist.
    /// </summary>
    public enum PlayMode
    {
        /// <summary>Reproduz sequencialmente do início ao fim.</summary>
        Sequential,
        /// <summary>Reproduz em ordem aleatória.</summary>
        Shuffle,
        /// <summary>Repete toda a playlist ao terminar.</summary>
        RepeatAll,
        /// <summary>Repete a faixa atual indefinidamente.</summary>
        RepeatOne
    }
}
