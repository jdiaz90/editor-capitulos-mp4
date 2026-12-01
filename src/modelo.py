"""Modelo de la tabla de capítulos: edición en línea, validación y avisos."""
import bisect

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, Signal
from PySide6.QtGui import QColor, QFontDatabase

from .capitulos import Capitulo
from .utilidades import fmt_tiempo, parse_tiempo

COLUMNAS = ["#", "Inicio", "Fin", "Duración", "Título"]
COL_INICIO, COL_FIN, COL_DURACION, COL_TITULO = 1, 2, 3, 4
COLOR_PROBLEMA = QColor("#ee7d82")


class ModeloCapitulos(QAbstractTableModel):
    modificado = Signal()   # se emite tras cualquier cambio hecho por el usuario
    error = Signal(str)

    def __init__(self):
        super().__init__()
        self._caps: list[Capitulo] = []
        self._problemas: dict[int, tuple[bool, str]] = {}  # fila -> (grave, mensaje)
        self.duracion_ms = 0
        self._mono = QFontDatabase.systemFont(QFontDatabase.FixedFont)

    # ---- API de Qt ------------------------------------------------------
    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._caps)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(COLUMNAS)

    def headerData(self, seccion, orientacion, rol=Qt.DisplayRole):
        if orientacion == Qt.Horizontal and rol == Qt.DisplayRole:
            return COLUMNAS[seccion]
        return None

    def flags(self, index):
        base = Qt.ItemIsEnabled | Qt.ItemIsSelectable
        if index.column() in (COL_INICIO, COL_FIN, COL_TITULO):
            base |= Qt.ItemIsEditable
        return base

    def data(self, index, rol=Qt.DisplayRole):
        if not index.isValid():
            return None
        fila, col = index.row(), index.column()
        c = self._caps[fila]
        if rol in (Qt.DisplayRole, Qt.EditRole):
            if col == 0:
                return str(fila + 1)
            if col == COL_INICIO:
                return fmt_tiempo(c.inicio)
            if col == COL_FIN:
                return fmt_tiempo(c.fin)
            if col == COL_DURACION:
                return fmt_tiempo(c.fin - c.inicio) if c.fin > c.inicio else "—"
            return c.titulo
        if rol == Qt.TextAlignmentRole:
            if col == 0:
                return int(Qt.AlignCenter)
            if col != COL_TITULO:
                return int(Qt.AlignVCenter | Qt.AlignRight)
        if rol == Qt.FontRole and col in (COL_INICIO, COL_FIN, COL_DURACION):
            return self._mono
        if fila in self._problemas:
            if rol == Qt.ForegroundRole:
                return COLOR_PROBLEMA
            if rol == Qt.ToolTipRole:
                return self._problemas[fila][1]
        return None

    def setData(self, index, valor, rol=Qt.EditRole):
        if rol != Qt.EditRole or not index.isValid():
            return False
        fila, col = index.row(), index.column()
        c = self._caps[fila]
        inicio, fin, titulo = c.inicio, c.fin, c.titulo
        try:
            if col == COL_INICIO:
                inicio = parse_tiempo(str(valor))
            elif col == COL_FIN:
                fin = parse_tiempo(str(valor))
            elif col == COL_TITULO:
                titulo = str(valor).strip()
            else:
                return False
        except ValueError:
            self.error.emit("Tiempo no válido. Usa segundos (83.5) o hh:mm:ss.mmm.")
            return False
        if (inicio, fin, titulo) == (c.inicio, c.fin, c.titulo):
            return False
        msg = self.validar(inicio, fin, titulo)
        if msg:
            self.error.emit(msg)
            return False
        self._caps[fila] = Capitulo(inicio, fin, titulo)
        self._cambiado()
        return True

    # ---- Validación -----------------------------------------------------
    def validar(self, inicio: int, fin: int, titulo: str):
        """Devuelve un mensaje de error o None si los datos son correctos."""
        if inicio < 0 or fin < 0:
            return "Inicio y fin no pueden ser negativos."
        if inicio >= fin:
            return "El inicio debe ser anterior al fin."
        if self.duracion_ms and fin > self.duracion_ms + 50:
            return f"El fin supera la duración del vídeo ({fmt_tiempo(self.duracion_ms)})."
        if not titulo.strip():
            return "El título no puede estar vacío."
        return None

    def _recalcular(self):
        self._problemas = {}
        n = len(self._caps)
        for i, c in enumerate(self._caps):
            if c.fin <= c.inicio:
                self._problemas[i] = (True, "El fin debe ser posterior al inicio.")
        orden = sorted(range(n), key=lambda i: self._caps[i].inicio)
        for a, b in zip(orden, orden[1:]):
            if self._caps[b].inicio < self._caps[a].fin:
                for i in (a, b):
                    self._problemas.setdefault(i, (False, "Se solapa con otro capítulo."))

    def _cambiado(self):
        self._recalcular()
        if self._caps:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self._caps) - 1, len(COLUMNAS) - 1))
        self.modificado.emit()

    # ---- Operaciones ----------------------------------------------------
    def cargar(self, capitulos, duracion_ms):
        self.beginResetModel()
        self._caps = list(capitulos)
        self.duracion_ms = duracion_ms
        self._recalcular()
        self.endResetModel()

    def caps(self):
        return list(self._caps)

    def ordenados(self):
        return sorted(self._caps, key=lambda c: c.inicio)

    def capitulo(self, fila):
        return self._caps[fila]

    def agregar(self, cap: Capitulo) -> int:
        pos = bisect.bisect_right([c.inicio for c in self._caps], cap.inicio)
        self.beginInsertRows(QModelIndex(), pos, pos)
        self._caps.insert(pos, cap)
        self.endInsertRows()
        self._cambiado()
        return pos

    def reemplazar(self, fila, cap: Capitulo):
        self._caps[fila] = cap
        self._cambiado()

    def eliminar(self, fila):
        self.beginRemoveRows(QModelIndex(), fila, fila)
        self._caps.pop(fila)
        self.endRemoveRows()
        self._cambiado()

    def fijar(self, fila, campo: str, ms: int):
        """Cambia 'inicio' o 'fin' de una fila. Devuelve un error o None."""
        c = self._caps[fila]
        inicio, fin = (ms, c.fin) if campo == "inicio" else (c.inicio, ms)
        msg = self.validar(inicio, fin, c.titulo)
        if msg:
            return msg
        self._caps[fila] = Capitulo(inicio, fin, c.titulo)
        self._cambiado()
        return None

    def dividir(self, fila, ms) -> int:
        c = self._caps[fila]
        if not c.inicio < ms < c.fin:
            return -1
        self._caps[fila] = Capitulo(c.inicio, ms, c.titulo)
        self.beginInsertRows(QModelIndex(), fila + 1, fila + 1)
        self._caps.insert(fila + 1, Capitulo(ms, c.fin, f"{c.titulo} (2)"))
        self.endInsertRows()
        self._cambiado()
        return fila + 1

    # ---- Consultas ------------------------------------------------------
    def capitulo_en(self, ms) -> int:
        for i, c in enumerate(self._caps):
            if c.inicio <= ms < c.fin:
                return i
        return -1

    def siguiente_inicio(self, ms):
        posteriores = [c.inicio for c in self._caps if c.inicio > ms]
        return min(posteriores) if posteriores else None

    def inicio_anterior(self, ms):
        previos = [c.inicio for c in self._caps if c.inicio < ms]
        return max(previos) if previos else None

    def hay_graves(self):
        return any(g for g, _ in self._problemas.values())

    def hay_solapes(self):
        return any(not g for g, _ in self._problemas.values())
