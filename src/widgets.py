"""Widgets propios: línea de tiempo con los capítulos dibujados encima."""
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QToolTip, QWidget

from .utilidades import fmt_tiempo

COLOR_RANURA = QColor("#313641")
COLORES_CAP = (QColor("#3aa6a0"), QColor("#5b7bd5"))
COLOR_CABEZAL = QColor("#e8a33d")
MARGEN = 10
ALTO_RANURA = 14


class Timeline(QWidget):
    """Barra de progreso que muestra cada capítulo como un tramo de color."""

    seek_solicitado = Signal(int)   # ms
    arrastrando = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(46)
        self.setCursor(Qt.PointingHandCursor)
        self.setMouseTracking(True)
        self._duracion = 1
        self._pos = 0
        self._caps = []        # [(inicio, fin, titulo)]
        self._sel = -1
        self._arrastre = False

    # ---- Estado ---------------------------------------------------------
    def set_duracion(self, ms):
        self._duracion = max(1, int(ms))
        self.update()

    def set_posicion(self, ms):
        if not self._arrastre:
            self._pos = int(ms)
            self.update()

    def set_capitulos(self, caps, seleccionado=-1):
        self._caps = list(caps)
        self._sel = seleccionado
        self.update()

    # ---- Conversión -----------------------------------------------------
    def _ancho(self):
        return max(1, self.width() - 2 * MARGEN)

    def _ms_a_x(self, ms):
        ms = min(max(ms, 0), self._duracion)
        return MARGEN + self._ancho() * ms / self._duracion

    def _x_a_ms(self, x):
        frac = (x - MARGEN) / self._ancho()
        return int(min(max(frac, 0.0), 1.0) * self._duracion)

    # ---- Dibujo ---------------------------------------------------------
    def paintEvent(self, _evento):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cy = self.height() / 2
        ranura = QRectF(MARGEN, cy - ALTO_RANURA / 2, self._ancho(), ALTO_RANURA)
        camino = QPainterPath()
        camino.addRoundedRect(ranura, 5, 5)
        p.fillPath(camino, COLOR_RANURA)

        p.save()
        p.setClipPath(camino)
        for i, (ini, fin, _t) in enumerate(self._caps):
            x1, x2 = self._ms_a_x(ini), self._ms_a_x(fin)
            color = QColor(COLORES_CAP[i % 2])
            color.setAlpha(255 if i == self._sel else 140)
            p.fillRect(QRectF(x1, ranura.top(), max(2.0, x2 - x1 - 1), ALTO_RANURA), color)
        xp = self._ms_a_x(self._pos)
        p.fillRect(QRectF(MARGEN, ranura.top(), xp - MARGEN, ALTO_RANURA), QColor(255, 255, 255, 40))
        p.restore()

        p.setPen(QPen(COLOR_CABEZAL, 2))
        p.drawLine(QPointF(xp, cy - 15), QPointF(xp, cy + 15))
        p.setBrush(COLOR_CABEZAL)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(xp, cy), 5, 5)

    # ---- Ratón ----------------------------------------------------------
    def _titulo_en(self, ms):
        for ini, fin, titulo in self._caps:
            if ini <= ms < fin:
                return titulo
        return ""

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._arrastre = True
            self.arrastrando.emit(True)
            self._mover(e.position().x())

    def mouseMoveEvent(self, e):
        ms = self._x_a_ms(e.position().x())
        if self._arrastre:
            self._mover(e.position().x())
        titulo = self._titulo_en(ms)
        texto = fmt_tiempo(ms) + (f"  ·  {titulo}" if titulo else "")
        QToolTip.showText(e.globalPosition().toPoint(), texto, self)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self._arrastre:
            self._arrastre = False
            self.arrastrando.emit(False)

    def _mover(self, x):
        ms = self._x_a_ms(x)
        self._pos = ms
        self.update()
        self.seek_solicitado.emit(ms)
