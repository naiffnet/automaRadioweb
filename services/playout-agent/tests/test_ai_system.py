"""
═══════════════════════════════════════════════════════════════════════════════
                    TESTE - Sistema de IA de Rádio
═══════════════════════════════════════════════════════════════════════════════

Script de teste para verificar o funcionamento do VoiceEngine e módulos de IA.
"""

import os
import sys

# Adiciona o diretório raiz ao path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)


def test_cache_manager():
    """Testa o CacheManager"""
    print("\n" + "="*60)
    print("  TESTE: CacheManager")
    print("="*60)

    from src.ai.cache_manager import CacheManager

    cache = CacheManager()
    print("✓ CacheManager inicializado")
    print(f"  Diretório: {cache.cache_dir}")
    print(f"  Itens em cache: {len(cache.index)}")

    stats = cache.get_stats()
    print(f"  Estatísticas: {stats}")

    return True


def test_voice_engine():
    """Testa o VoiceEngine"""
    print("\n" + "="*60)
    print("  TESTE: VoiceEngine")
    print("="*60)

    from src.ai.voice_engine import PIPER_AVAILABLE, VoiceEngine

    print(f"  Piper disponível: {PIPER_AVAILABLE}")

    if not PIPER_AVAILABLE:
        print("✗ Piper não está instalado!")
        return False

    engine = VoiceEngine()
    print("✓ VoiceEngine inicializado")
    print(f"  Motor pronto: {engine._is_ready}")

    # Lista vozes
    voices = engine.getVoices()
    print(f"  Vozes disponíveis: {len(voices)}")
    for v in voices:
        print(f"    - {v['name']}: {v['description']}")

    return True


def test_song_announcer():
    """Testa o SongAnnouncer"""
    print("\n" + "="*60)
    print("  TESTE: SongAnnouncer")
    print("="*60)

    from src.ai.modules.song_announcer import SongAnnouncer

    announcer = SongAnnouncer()
    print("✓ SongAnnouncer inicializado")

    # Testa geração de locuções
    styles = announcer.getStyles()
    print(f"  Estilos disponíveis: {styles}")

    for style in styles[:3]:  # Testa 3 estilos
        announcer.style = style
        text = announcer.generate("Roberto Carlos", "Emoções")
        if text:
            print(f"  [{style}]: {text[:60]}...")

    return True


def test_filters():
    """Testa os filtros de conteúdo"""
    print("\n" + "="*60)
    print("  TESTE: Filtros de Conteúdo")
    print("="*60)

    from src.ai.filters import ProfanityFilter, SpamFilter

    # Profanity Filter
    pf = ProfanityFilter()
    print("✓ ProfanityFilter inicializado")

    safe_text = "Olá, tudo bem com você?"
    is_safe, words = pf.check(safe_text)
    print(f"  Texto seguro: {is_safe} ('{safe_text}')")

    # Spam Filter
    sf = SpamFilter()
    print("✓ SpamFilter inicializado")

    spam_text = "CLIQUE AQUI para ganhar dinheiro!!!"
    is_safe, issues = sf.check(spam_text)
    print(f"  Texto spam: {not is_safe} (issues: {issues})")

    return True


def main():
    """Executa todos os testes"""
    print("\n" + "="*60)
    print("  🎙️ TESTE DO SISTEMA DE IA DE RÁDIO")
    print("="*60)

    results = []

    # Testa cada componente
    results.append(("CacheManager", test_cache_manager()))
    results.append(("VoiceEngine", test_voice_engine()))
    results.append(("SongAnnouncer", test_song_announcer()))
    results.append(("Filters", test_filters()))

    # Resumo
    print("\n" + "="*60)
    print("  RESUMO DOS TESTES")
    print("="*60)

    passed = 0
    for name, success in results:
        status = "✓ PASSOU" if success else "✗ FALHOU"
        print(f"  {name}: {status}")
        if success:
            passed += 1

    print(f"\n  Total: {passed}/{len(results)} testes passaram")
    print("="*60 + "\n")

    return passed == len(results)


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
