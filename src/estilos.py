"""Tema oscuro de la aplicación (QSS).

Paleta: pizarra azulada de base y ámbar como único acento, el mismo color
del cabezal de la línea de tiempo y del botón principal.
"""

FONDO = "#1a1d23"
PANEL = "#22262e"
PANEL_ALT = "#272c35"
BORDE = "#313641"
TEXTO = "#e8e9ec"
TEXTO_SUAVE = "#8b91a0"
ACENTO = "#e8a33d"
ACENTO_HOVER = "#f0b659"
PELIGRO = "#ee7d82"

QSS = f"""
* {{ font-family: "Segoe UI", "SF Pro Text", "Noto Sans", sans-serif; font-size: 13px; }}
QWidget {{ background: {FONDO}; color: {TEXTO}; }}
QMainWindow, QDialog {{ background: {FONDO}; }}

QMenuBar {{ background: {FONDO}; border-bottom: 1px solid {BORDE}; }}
QMenuBar::item {{ padding: 6px 10px; background: transparent; }}
QMenuBar::item:selected {{ background: {PANEL_ALT}; border-radius: 4px; }}
QMenu {{ background: {PANEL}; border: 1px solid {BORDE}; padding: 4px; }}
QMenu::item {{ padding: 6px 24px 6px 14px; border-radius: 4px; }}
QMenu::item:selected {{ background: {PANEL_ALT}; }}
QMenu::separator {{ height: 1px; background: {BORDE}; margin: 4px 8px; }}

QStatusBar {{ background: {FONDO}; color: {TEXTO_SUAVE}; border-top: 1px solid {BORDE}; }}
QToolTip {{ background: {PANEL_ALT}; color: {TEXTO}; border: 1px solid {BORDE}; padding: 4px 6px; }}

QSplitter::handle {{ background: {BORDE}; width: 1px; }}

QLabel#titulo {{ font-size: 16px; font-weight: 600; }}
QLabel#contador, QLabel#ayuda {{ color: {TEXTO_SUAVE}; }}
QLabel#error {{ color: {PELIGRO}; }}
QLabel#tiempo {{ font-family: "Cascadia Mono", "Consolas", "Menlo", monospace; color: {TEXTO}; }}
QLabel#vacio {{ color: {TEXTO_SUAVE}; font-size: 15px; background: #101216; }}
QFrame#pantalla {{ background: #000000; }}

QPushButton {{
    background: {PANEL_ALT}; border: 1px solid {BORDE}; border-radius: 6px;
    padding: 6px 12px; min-height: 18px;
}}
QPushButton:hover {{ border-color: {TEXTO_SUAVE}; }}
QPushButton:pressed {{ background: {PANEL}; }}
QPushButton:disabled {{ color: {TEXTO_SUAVE}; background: {PANEL}; }}
QPushButton:focus {{ border-color: {ACENTO}; }}
QPushButton[tipo="primario"] {{
    background: {ACENTO}; color: #1a1d23; border: none; font-weight: 600; padding: 9px 14px;
}}
QPushButton[tipo="primario"]:hover {{ background: {ACENTO_HOVER}; }}
QPushButton[tipo="peligro"]:hover {{ border-color: {PELIGRO}; color: {PELIGRO}; }}
QPushButton[tipo="transporte"] {{ padding: 6px 10px; }}
QPushButton#reproducir {{ min-width: 44px; font-weight: 600; }}

QLineEdit, QComboBox {{
    background: {PANEL}; border: 1px solid {BORDE}; border-radius: 6px; padding: 6px 8px;
    selection-background-color: {ACENTO}; selection-color: #1a1d23;
}}
QLineEdit:focus, QComboBox:focus {{ border-color: {ACENTO}; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{ background: {PANEL}; border: 1px solid {BORDE}; selection-background-color: {PANEL_ALT}; }}

QCheckBox {{ spacing: 6px; background: transparent; }}
QCheckBox::indicator {{ width: 15px; height: 15px; border-radius: 4px; border: 1px solid {TEXTO_SUAVE}; background: {PANEL}; }}
QCheckBox::indicator:checked {{ background: {ACENTO}; border-color: {ACENTO}; }}

QSlider::groove:horizontal {{ height: 4px; background: {BORDE}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {TEXTO_SUAVE}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {TEXTO}; width: 12px; height: 12px; margin: -4px 0; border-radius: 6px; }}

QTableView {{
    background: {PANEL}; alternate-background-color: {PANEL_ALT}; border: 1px solid {BORDE};
    border-radius: 6px; gridline-color: transparent; outline: 0;
    selection-background-color: #3a3322; selection-color: {TEXTO};
}}
QTableView::item {{ padding: 4px 8px; border: none; }}
QTableView::item:selected {{ border-left: 3px solid {ACENTO}; }}
QHeaderView::section {{
    background: {FONDO}; color: {TEXTO_SUAVE}; border: none;
    border-bottom: 1px solid {BORDE}; padding: 6px 8px; text-align: left;
}}
QTableView QLineEdit {{ border-radius: 0; padding: 2px 6px; }}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {BORDE}; border-radius: 5px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {TEXTO_SUAVE}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}

QProgressBar {{ background: {PANEL}; border: 1px solid {BORDE}; border-radius: 6px; text-align: center; min-height: 16px; }}
QProgressBar::chunk {{ background: {ACENTO}; border-radius: 5px; }}
"""
