"""QML engine import paths for the studio UI."""

import os


def configure_qml_engine(engine, root_dir: str) -> str:
    """Adds the import paths the UI needs and returns the path of Main.qml.

    ``src/qml`` must NOT be an import path: with it, Qt Quick Controls' MenuBar
    loses its content item and collapses to height 0, which hides the
    Arquivo / Perfil / Configurações / Ajuda menu. The QML files import their
    siblings by relative path ("components", ".."), so the folder is not needed.
    """
    engine.addImportPath(root_dir)
    return os.path.join(root_dir, "src", "qml", "Main.qml")
