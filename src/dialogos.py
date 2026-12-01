"""Diálogo único para añadir y editar capítulos."""
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QVBoxLayout, QWidget,
)

from .capitulos import Capitulo
from .utilidades import fmt_tiempo, parse_tiempo


class DialogoCapitulo(QDialog):
    def __init__(self, modelo, obtener_tiempo, capitulo: Capitulo, nuevo=True, parent=None):
        super().__init__(parent)
        self.modelo = modelo
        self.obtener_tiempo = obtener_tiempo
        self.setWindowTitle("Añadir capítulo" if nuevo else "Editar capítulo")
        self.setMinimumWidth(460)

        self.ed_inicio = QLineEdit(fmt_tiempo(capitulo.inicio))
        self.ed_fin = QLineEdit(fmt_tiempo(capitulo.fin))
        self.ed_titulo = QLineEdit(capitulo.titulo)
        self.ed_titulo.setPlaceholderText("Nombre del capítulo")

        form = QFormLayout()
        form.addRow("Inicio", self._con_boton(self.ed_inicio))
        form.addRow("Fin", self._con_boton(self.ed_fin))
        form.addRow("Título", self.ed_titulo)

        ayuda = QLabel("Tiempos en segundos (83.5) o hh:mm:ss.mmm")
        ayuda.setObjectName("ayuda")
        self.lbl_error = QLabel("")
        self.lbl_error.setObjectName("error")
        self.lbl_error.setWordWrap(True)

        botones = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        botones.button(QDialogButtonBox.Ok).setText("Aceptar")
        botones.button(QDialogButtonBox.Ok).setProperty("tipo", "primario")
        botones.button(QDialogButtonBox.Cancel).setText("Cancelar")
        botones.accepted.connect(self._aceptar)
        botones.rejected.connect(self.reject)

        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(ayuda)
        lay.addWidget(self.lbl_error)
        lay.addWidget(botones)
        self.ed_titulo.setFocus()

    def _con_boton(self, editor: QLineEdit) -> QWidget:
        cont = QWidget()
        fila = QHBoxLayout(cont)
        fila.setContentsMargins(0, 0, 0, 0)
        btn = QPushButton("Tiempo actual")
        btn.setAutoDefault(False)
        btn.clicked.connect(lambda: editor.setText(fmt_tiempo(self.obtener_tiempo())))
        fila.addWidget(editor, 1)
        fila.addWidget(btn)
        return cont

    def _aceptar(self):
        try:
            inicio = parse_tiempo(self.ed_inicio.text())
            fin = parse_tiempo(self.ed_fin.text())
        except ValueError:
            self.lbl_error.setText("Inicio y fin deben ser tiempos válidos.")
            return
        msg = self.modelo.validar(inicio, fin, self.ed_titulo.text())
        if msg:
            self.lbl_error.setText(msg)
            return
        self.accept()

    def resultado(self) -> Capitulo:
        return Capitulo(
            parse_tiempo(self.ed_inicio.text()),
            parse_tiempo(self.ed_fin.text()),
            self.ed_titulo.text().strip(),
        )
