import io
import sys

# Força UTF-8 para evitar erros de encode de emojis no Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import subprocess
import time


def run_step(name, command):
    print(f"\n{'='*20} {name} {'='*20}")
    start_time = time.time()
    try:
        # Executa sem capturar, permitindo que a saída vá direto para o console
        result = subprocess.run(command, shell=True)
        duration = time.time() - start_time

        if result.returncode == 0:
            print(f"\n✅ {name} passou! ({duration:.2f}s)")
            return True
        else:
            print(f"\n❌ {name} FALHOU! ({duration:.2f}s)")
            return False
    except Exception as e:
        print(f"\n❗ Erro ao executar {name}: {e}")
        return False

def main():
    print("🚀 INICIANDO VERIFICAÇÃO TOTAL DE QUALIDADE\n")

    steps = [
        ("CODE GUARD", "python scripts/code_guard.py"),
        ("QML SYNTAX CHECK", "python scripts/check_qml_syntax.py"),
        ("LINTER (RUFF)", "python -m ruff check ."),
        ("TESTES UNITÁRIOS (QUALIFICAÇÕES/CORE)", "python -m pytest tests/ -v --tb=short -q"),
    ]

    all_passed = True
    for name, cmd in steps:
        if not run_step(name, cmd):
            all_passed = False

    print("\n" + "="*50)
    if all_passed:
        print("✨ TUDO VERDE! O código está pronto para produção. ✨")
        sys.exit(0)
    else:
        print("🚨 FALHAS DETECTADAS. Verifique os erros acima. 🚨")
        sys.exit(1)

if __name__ == "__main__":
    main()
