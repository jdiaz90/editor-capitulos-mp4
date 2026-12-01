"""Editor de capítulos MP4 — punto de entrada."""
import os
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from src import config_app, estilos
from src.ventana import VentanaPrincipal


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Editor de capítulos MP4")
    app.setStyle("Fusion")
    app.setStyleSheet(estilos.QSS)

    try:
        vlc = config_app.preparar_vlc()
    except config_app.ConfigError as e:
        QMessageBox.critical(None, "VLC no disponible", str(e))
        return 1

    # Opcional: python app.py ruta/al/video.mp4
    ruta = sys.argv[1] if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]) else None

    ventana = VentanaPrincipal(vlc, ruta)
    ventana.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
