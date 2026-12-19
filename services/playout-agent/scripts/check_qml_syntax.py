import os
import re
import sys


def check_qml_file(filepath):
    """Verifica balanceamento de chaves em um arquivo QML."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Remove strings primeiro para evitar confusão com // ou /* dentro de aspas
        content = re.sub(r'"[^"]*"|\'[^\']*\'', '', content)
        
        # Remove comentários
        content = re.sub(r'//.*', '', content)
        content = re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)
        
        open_count = content.count('{')
        close_count = content.count('}')
        
        if open_count != close_count:
            return False, f"Desbalanceamento: {open_count} abertas vs {close_count} fechadas"
            
        return True, "OK"
    except Exception as e:
        return False, str(e)

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else 'src/qml'
    errors = 0
    
    print(f"🔍 Verificando sintaxe QML em: {path}")
    
    for root, _, files in os.walk(path):
        for file in files:
            if file.endswith('.qml'):
                full_path = os.path.join(root, file)
                success, msg = check_qml_file(full_path)
                if not success:
                    print(f"❌ {full_path}: {msg}")
                    errors += 1
                else:
                    # Opcional: print de progresso
                    pass
    
    if errors > 0:
        print(f"\n🚨 TOTAL DE ERROS QML: {errors}")
        sys.exit(1)
    else:
        print("✅ Todos os arquivos QML estão balanceados.")
        sys.exit(0)

if __name__ == "__main__":
    main()
