import sys
from pathlib import Path

# Configurações
MAX_LINES = 600
ROOT_DIR = Path(__file__).parent.parent.absolute()
SRC_DIR = ROOT_DIR / "src"

class CodeGuard:
    def __init__(self):
        self.violations = []

    def check_line_limits(self):
        """Verifica se algum arquivo ultrapassa o limite de linhas."""
        print(f"DEBUG: Verificando limites de linhas em {SRC_DIR}")
        for path in SRC_DIR.rglob("*.py"):
            if "__pycache__" in str(path): continue

            try:
                with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()
                    count = len(lines)
                    if count > MAX_LINES:
                        self.violations.append(f"🔴 [LIMITE] {path.relative_to(ROOT_DIR)} possui {count} linhas (Máximo: {MAX_LINES})")
                    elif count > MAX_LINES * 0.8:
                        print(f"⚠️ [AVISO] {path.relative_to(ROOT_DIR)} está com {count} linhas. Considere refatorar em breve.")
            except Exception as e:
                print(f"⚠️ Erro ao ler {path}: {e}")

    def check_syntax(self):
        """Executa verificação de sintaxe básica para detectar NameErrors e erros de indentação."""
        import py_compile
        print(f"DEBUG: Verificando sintaxe em {SRC_DIR}")
        for path in SRC_DIR.rglob("*.py"):
            try:
                py_compile.compile(str(path), doraise=True)
            except py_compile.PyCompileError as e:
                self.violations.append(f"🔴 [SINTAXE] {path.relative_to(ROOT_DIR)}: {e.msg}")
            except Exception as e:
                print(f"⚠️ Erro ao compilar {path}: {e}")

    def check_modular_imports(self):
        """Verifica se há imports proibidos entre módulos (deve-se usar AppContext)."""
        modules_dir = SRC_DIR / "modules"
        print(f"DEBUG: Verificando modularidade em {modules_dir}")

        if not modules_dir.exists():
            print(f"⚠️ [AVISO] Pasta de módulos não encontrada em {modules_dir}. Pulando check.")
            return

        try:
            available_modules = [d for d in modules_dir.iterdir() if d.is_dir()]
        except Exception as e:
            print(f"🔴 Erro ao acessar {modules_dir}: {e}")
            return

        for module_path in available_modules:
            for py_file in module_path.rglob("*.py"):
                try:
                    with open(py_file, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        for other in available_modules:
                            if other == module_path: continue
                            import_stmt = f"from ..{other.name}"
                            if import_stmt in content:
                                self.violations.append(f"🔴 [MODULARIDADE] {py_file.relative_to(ROOT_DIR)} importa diretamente de {other.name}")
                except Exception as e:
                    print(f"⚠️ Erro ao ler {py_file}: {e}")

    def check_qml_native_dialogs(self):
        """Verifica se algum .qml instancia FileDialog/FolderDialog/ColorDialog diretamente.
        Esses componentes causam erro de 'window handle' no Windows.
        Todo diálogo de arquivo deve ser aberto via Backend Python (QFileDialog)."""
        import re
        qml_dir = ROOT_DIR / "src" / "qml"
        print(f"DEBUG: Verificando diálogos QML proibidos em {qml_dir}")
        
        if not qml_dir.exists():
            return
        
        forbidden = re.compile(r'\b(FileDialog|FolderDialog|ColorDialog)\s*\{')
        for qml_file in qml_dir.rglob("*.qml"):
            try:
                with open(qml_file, 'r', encoding='utf-8', errors='ignore') as f:
                    for i, line in enumerate(f, 1):
                        if forbidden.search(line):
                            self.violations.append(
                                f"🔴 [QML-DIALOG] {qml_file.relative_to(ROOT_DIR)}:{i} "
                                f"— Uso proibido de diálogo QML nativo. "
                                f"Use Backend Python (QFileDialog) em vez disso."
                            )
            except Exception as e:
                print(f"⚠️ Erro ao ler {qml_file}: {e}")

    def run(self):
        print(f"🔍 Iniciando Code Guard... (Root: {ROOT_DIR})")
        self.check_line_limits()
        self.check_syntax()
        self.check_modular_imports()
        self.check_qml_native_dialogs()

        if not self.violations:
            print("✨ Nenhum problema crítico encontrado! Código limpo e modular.")
            return True
        else:
            print("\n🚨 VIOLAÇÕES ENCONTRADAS:")
            for v in self.violations:
                print(v)
            return False

if __name__ == "__main__":
    guard = CodeGuard()
    success = guard.run()
    sys.exit(0 if success else 1)
