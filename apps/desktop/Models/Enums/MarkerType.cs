namespace Eldoradio.Models.Enums
{
    /// <summary>
    /// Tipos de marcador na timeline. Extraído de MediaMarker para uso independente.
    /// </summary>
    public enum MarkerType
    {
        /// <summary>Ponto de referência geral.</summary>
        CuePoint,
        /// <summary>Início da introdução da faixa.</summary>
        IntroPoint,
        /// <summary>Início do encerramento da faixa.</summary>
        OutroPoint,
        /// <summary>Ponto para iniciar fade in.</summary>
        FadeInPoint,
        /// <summary>Ponto para iniciar fade out.</summary>
        FadeOutPoint,
        /// <summary>Início de uma região de loop.</summary>
        LoopStart,
        /// <summary>Fim de uma região de loop.</summary>
        LoopEnd,
        /// <summary>Tipo personalizado definido pelo usuário.</summary>
        Custom
    }
}
