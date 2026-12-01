"""Ventana principal: reproductor + línea de tiempo + tabla de capítulos."""
import os
from pathlib import Path

from PySide6.QtCore import QTimer, Qt, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QFileDialog, QFrame,
    QHBoxLayout, QHeaderView, QLabel, QMainWindow, QMessageBox, QProgressDialog,
    QPushButton, QSlider, QSplitter, QStackedWidget, QTableView, QVBoxLayout, QWidget,
)

from . import capitulos as cap
from .capitulos import Capitulo, ExportWorker, FFmpegError
from .dialogos import DialogoCapitulo
from .modelo import COL_TITULO, ModeloCapitulos
from .reproductor import Reproductor
from .utilidades import EXTENSIONES_VIDEO, OUTPUT_DIR, fmt_tiempo
from .widgets import Timeline

TITULO_APP = "Editor de capítulos MP4"
VELOCIDADES = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
FILTRO_VIDEO = "Vídeos MP4 (*.mp4 *.m4v *.m4b *.mov);;Todos los archivos (*.*)"


class VentanaPrincipal(QMainWindow):
    def __init__(self, vlc, ruta_inicial=None):
        super().__init__()
        self.setAcceptDrops(True)
        self.resize(1400, 820)

        self.video = None
        self.info = None
        self.modificado = False
        self.worker = None
        self.progreso = None
        self.modelo = ModeloCapitulos()

        self._construir_ui()
        self._construir_menus()
        self.reproductor = Reproductor(vlc, self.pantalla)

        self.modelo.modificado.connect(self._al_modificar_modelo)
        self.modelo.error.connect(lambda m: QMessageBox.warning(self, "Dato no válido", m))
        self.tabla.selectionModel().currentRowChanged.connect(self._al_cambiar_fila)

        self.reloj = QTimer(self)
        self.reloj.setInterval(50)
        self.reloj.timeout.connect(self._tick)
        self.reloj.start()

        self._actualizar_titulo()
        if ruta_inicial:
            QTimer.singleShot(100, lambda: self.abrir(ruta_inicial))
        else:
            QTimer.singleShot(100, self.abrir_dialogo)

    # ====================================================================
    # Construcción de la interfaz
    # ====================================================================
    def _boton(self, texto, tip, slot, tipo=None, nombre=None):
        b = QPushButton(texto)
        b.setToolTip(tip)
        b.setFocusPolicy(Qt.TabFocus)
        b.clicked.connect(slot)
        if tipo:
            b.setProperty("tipo", tipo)
        if nombre:
            b.setObjectName(nombre)
        return b

    def _construir_ui(self):
        divisor = QSplitter(Qt.Horizontal)
        divisor.addWidget(self._panel_video())
        divisor.addWidget(self._panel_capitulos())
        divisor.setStretchFactor(0, 3)
        divisor.setStretchFactor(1, 2)
        divisor.setSizes([860, 540])
        divisor.setChildrenCollapsible(False)
        self.setCentralWidget(divisor)
        self.statusBar().showMessage("Arrastra un vídeo a la ventana o pulsa Ctrl+O.")

    def _panel_video(self):
        panel = QWidget()
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(14, 14, 8, 10)
        lay.setSpacing(8)

        self.pila = QStackedWidget()
        self.pila.setMinimumSize(480, 270)
        vacio = QLabel("Arrastra aquí un vídeo MP4\no pulsa Ctrl+O para abrirlo")
        vacio.setObjectName("vacio")
        vacio.setAlignment(Qt.AlignCenter)
        self.pantalla = QFrame()
        self.pantalla.setObjectName("pantalla")
        self.pantalla.setAttribute(Qt.WA_NativeWindow)
        self.pila.addWidget(vacio)
        self.pila.addWidget(self.pantalla)
        lay.addWidget(self.pila, 1)

        self.timeline = Timeline()
        self.timeline.seek_solicitado.connect(lambda ms: self.reproductor.set_tiempo(ms))
        lay.addWidget(self.timeline)

        fila = QHBoxLayout()
        fila.setSpacing(6)
        t = "transporte"
        fila.addWidget(self._boton("⏮", "Capítulo anterior (Ctrl+←)", self.capitulo_anterior, t))
        fila.addWidget(self._boton("−5 s", "Retroceder 5 s (←)", lambda: self.saltar(-5000), t))
        self.btn_play = self._boton("▶", "Reproducir / pausa (Espacio)", self.alternar, t, "reproducir")
        fila.addWidget(self.btn_play)
        fila.addWidget(self._boton("+5 s", "Avanzar 5 s (→)", lambda: self.saltar(5000), t))
        fila.addWidget(self._boton("⏭", "Capítulo siguiente (Ctrl+→)", self.capitulo_siguiente, t))
        fila.addSpacing(10)
        fila.addWidget(self._boton("‹ fotograma", "Fotograma anterior (,)", lambda: self.fotograma(False), t))
        fila.addWidget(self._boton("fotograma ›", "Fotograma siguiente (.)", lambda: self.fotograma(True), t))
        fila.addStretch(1)
        self.lbl_tiempo = QLabel(f"{fmt_tiempo(0)} / {fmt_tiempo(0)}")
        self.lbl_tiempo.setObjectName("tiempo")
        fila.addWidget(self.lbl_tiempo)
        lay.addLayout(fila)

        fila2 = QHBoxLayout()
        self.chk_osd = QCheckBox("Mostrar tiempo sobre el vídeo")
        self.chk_osd.setChecked(True)
        fila2.addWidget(self.chk_osd)
        fila2.addStretch(1)
        fila2.addWidget(QLabel("Velocidad"))
        self.cmb_vel = QComboBox()
        for v in VELOCIDADES:
            self.cmb_vel.addItem(f"{v:g}×", v)
        self.cmb_vel.setCurrentIndex(VELOCIDADES.index(1.0))
        self.cmb_vel.currentIndexChanged.connect(
            lambda: self.reproductor.velocidad(self.cmb_vel.currentData()))
        fila2.addWidget(self.cmb_vel)
        fila2.addSpacing(12)
        fila2.addWidget(QLabel("Volumen"))
        self.sld_vol = QSlider(Qt.Horizontal)
        self.sld_vol.setRange(0, 100)
        self.sld_vol.setValue(80)
        self.sld_vol.setFixedWidth(110)
        self.sld_vol.valueChanged.connect(lambda v: self.reproductor.volumen(v))
        fila2.addWidget(self.sld_vol)
        lay.addLayout(fila2)
        return panel

    def _panel_capitulos(self):
        panel = QWidget()
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(8, 14, 14, 14)
        lay.setSpacing(10)

        cabecera = QHBoxLayout()
        titulo = QLabel("Capítulos")
        titulo.setObjectName("titulo")
        self.lbl_contador = QLabel("")
        self.lbl_contador.setObjectName("contador")
        cabecera.addWidget(titulo)
        cabecera.addStretch(1)
        cabecera.addWidget(self.lbl_contador)
        lay.addLayout(cabecera)

        self.tabla = QTableView()
        self.tabla.setModel(self.modelo)
        self.tabla.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabla.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabla.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
        self.tabla.setAlternatingRowColors(True)
        self.tabla.setShowGrid(False)
        self.tabla.verticalHeader().hide()
        self.tabla.verticalHeader().setDefaultSectionSize(30)
        cab = self.tabla.horizontalHeader()
        cab.setSectionResizeMode(QHeaderView.ResizeToContents)
        cab.setSectionResizeMode(COL_TITULO, QHeaderView.Stretch)
        cab.setHighlightSections(False)
        self.tabla.doubleClicked.connect(self._doble_clic)
        lay.addWidget(self.tabla, 1)

        f1 = QHBoxLayout()
        f1.addWidget(self._boton("Añadir…", "Nuevo capítulo en la posición actual (Ctrl+N)", self.anadir))
        f1.addWidget(self._boton("Editar…", "Editar el capítulo seleccionado (Ctrl+E)", self.editar))
        f1.addWidget(self._boton("Eliminar", "Eliminar el capítulo seleccionado (Supr)", self.eliminar, "peligro"))
        lay.addLayout(f1)

        f2 = QHBoxLayout()
        f2.addWidget(self._boton("Inicio = ahora", "Usar la posición actual como inicio ( [ )", self.fijar_inicio))
        f2.addWidget(self._boton("Fin = ahora", "Usar la posición actual como fin ( ] )", self.fijar_fin))
        f2.addWidget(self._boton("Dividir aquí", "Divide el capítulo actual en dos (Ctrl+B)", self.dividir))
        lay.addLayout(f2)

        self.chk_saltar = QCheckBox("Ir al inicio al seleccionar un capítulo")
        self.chk_saltar.setChecked(True)
        lay.addWidget(self.chk_saltar)

        self.btn_guardar = self._boton(
            "Guardar y aplicar cambios", "Crea una copia del vídeo con estos capítulos (Ctrl+S)",
            self.exportar, "primario")
        lay.addWidget(self.btn_guardar)
        return panel

    def _construir_menus(self):
        def accion(menu, texto, atajo, slot):
            a = QAction(texto, self)
            if atajo:
                a.setShortcut(QKeySequence(atajo))
            a.triggered.connect(slot)
            menu.addAction(a)
            self.addAction(a)  # los atajos funcionan aunque el foco esté en otro widget
            return a

        m = self.menuBar().addMenu("&Archivo")
        accion(m, "Abrir vídeo…", "Ctrl+O", self.abrir_dialogo)
        accion(m, "Guardar y aplicar cambios…", "Ctrl+S", self.exportar)
        m.addSeparator()
        accion(m, "Salir", "Ctrl+Q", self.close)

        m = self.menuBar().addMenu("&Capítulos")
        accion(m, "Añadir en la posición actual…", "Ctrl+N", self.anadir)
        accion(m, "Editar seleccionado…", "Ctrl+E", self.editar)
        accion(m, "Eliminar seleccionado", "Delete", self.eliminar)
        m.addSeparator()
        accion(m, "Inicio = posición actual", "[", self.fijar_inicio)
        accion(m, "Fin = posición actual", "]", self.fijar_fin)
        accion(m, "Dividir capítulo aquí", "Ctrl+B", self.dividir)
        accion(m, "Ir al inicio del seleccionado", None, self.ir_al_inicio)

        m = self.menuBar().addMenu("&Reproducción")
        accion(m, "Reproducir / pausa", "Space", self.alternar)
        accion(m, "Retroceder 5 s", "Left", lambda: self.saltar(-5000))
        accion(m, "Avanzar 5 s", "Right", lambda: self.saltar(5000))
        accion(m, "Capítulo anterior", "Ctrl+Left", self.capitulo_anterior)
        accion(m, "Capítulo siguiente", "Ctrl+Right", self.capitulo_siguiente)
        accion(m, "Fotograma anterior", ",", lambda: self.fotograma(False))
        accion(m, "Fotograma siguiente", ".", lambda: self.fotograma(True))

    # ====================================================================
    # Abrir vídeo
    # ====================================================================
    def abrir_dialogo(self):
        inicio = str(Path(self.video).parent) if self.video else ""
        ruta, _ = QFileDialog.getOpenFileName(self, "Selecciona un vídeo", inicio, FILTRO_VIDEO)
        if ruta:
            self.abrir(ruta)

    def abrir(self, ruta):
        if not self._confirmar_descartar():
            return
        try:
            cap.comprobar_herramientas()
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                info = cap.sondear(ruta)
            finally:
                QApplication.restoreOverrideCursor()
        except FFmpegError as e:
            QMessageBox.critical(self, "No se pudo abrir el vídeo", str(e))
            return

        self.video, self.info = ruta, info
        self.modelo.cargar(info.capitulos, info.duracion_ms)
        self.timeline.set_duracion(info.duracion_ms)
        self.pila.setCurrentIndex(1)
        self.reproductor.cargar(ruta)
        self.reproductor.volumen(self.sld_vol.value())
        self.cmb_vel.setCurrentIndex(VELOCIDADES.index(1.0))
        self._set_modificado(False)
        self._refrescar()
        self.statusBar().showMessage(
            f"{Path(ruta).name} — {fmt_tiempo(info.duracion_ms)} — {len(info.capitulos)} capítulos")

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and any(
                Path(u.toLocalFile()).suffix.lower() in EXTENSIONES_VIDEO for u in e.mimeData().urls()):
            e.acceptProposedAction()

    def dropEvent(self, e):
        for u in e.mimeData().urls():
            ruta = u.toLocalFile()
            if Path(ruta).suffix.lower() in EXTENSIONES_VIDEO:
                self.abrir(ruta)
                break

    # ====================================================================
    # Reproducción
    # ====================================================================
    def _hay_video(self):
        if self.video is None:
            self.statusBar().showMessage("Abre un vídeo primero (Ctrl+O).", 4000)
            return False
        return True

    def alternar(self):
        if self._hay_video():
            self.reproductor.alternar()

    def saltar(self, delta):
        if self._hay_video():
            ms = min(max(self.reproductor.tiempo() + delta, 0), self.info.duracion_ms)
            self.reproductor.set_tiempo(ms)

    def fotograma(self, adelante):
        if self._hay_video():
            self.reproductor.paso_fotograma(adelante, self.info.fps)

    def capitulo_anterior(self):
        if self._hay_video():
            t = self.reproductor.tiempo()
            previo = self.modelo.inicio_anterior(t - 1000)
            self.reproductor.set_tiempo(previo if previo is not None else 0)

    def capitulo_siguiente(self):
        if self._hay_video():
            sig = self.modelo.siguiente_inicio(self.reproductor.tiempo() + 10)
            if sig is not None:
                self.reproductor.set_tiempo(sig)

    def _tick(self):
        if self.video is None:
            return
        ms = self.reproductor.tiempo()
        self.timeline.set_posicion(ms)
        self.lbl_tiempo.setText(f"{fmt_tiempo(ms)} / {fmt_tiempo(self.info.duracion_ms)}")
        self.btn_play.setText("⏸" if self.reproductor.reproduciendo() else "▶")
        self.reproductor.osd(self.chk_osd.isChecked(), f"{ms / 1000:.3f}")

    # ====================================================================
    # Edición de capítulos
    # ====================================================================
    def _fila(self):
        idx = self.tabla.currentIndex()
        return idx.row() if idx.isValid() else -1

    def _requiere_fila(self):
        fila = self._fila()
        if fila < 0:
            self.statusBar().showMessage("Selecciona primero un capítulo de la tabla.", 4000)
        return fila

    def _seleccionar(self, fila):
        self.tabla.selectRow(fila)
        self.tabla.setCurrentIndex(self.modelo.index(fila, COL_TITULO))

    def _doble_clic(self, indice):
        # Doble clic en '#' o 'Duración' (no editables) abre el diálogo completo
        if not (self.modelo.flags(indice) & Qt.ItemIsEditable):
            self.editar()

    def anadir(self):
        if not self._hay_video():
            return
        t = self.reproductor.tiempo()
        fin = self.modelo.siguiente_inicio(t)
        if fin is None:
            fin = self.info.duracion_ms
        if fin <= t:
            fin = min(t + 1000, self.info.duracion_ms)
        nuevo = Capitulo(t, fin, f"Capítulo {self.modelo.rowCount() + 1}")
        dlg = DialogoCapitulo(self.modelo, self.reproductor.tiempo, nuevo, nuevo=True, parent=self)
        if dlg.exec():
            self._seleccionar(self.modelo.agregar(dlg.resultado()))

    def editar(self):
        if not self._hay_video():
            return
        fila = self._requiere_fila()
        if fila < 0:
            return
        dlg = DialogoCapitulo(self.modelo, self.reproductor.tiempo,
                              self.modelo.capitulo(fila), nuevo=False, parent=self)
        if dlg.exec():
            self.modelo.reemplazar(fila, dlg.resultado())

    def eliminar(self):
        fila = self._requiere_fila()
        if fila < 0:
            return
        c = self.modelo.capitulo(fila)
        r = QMessageBox.question(
            self, "Eliminar capítulo", f"¿Eliminar «{c.titulo}»?\nEsta acción no se puede deshacer.")
        if r == QMessageBox.Yes:
            self.modelo.eliminar(fila)
            if self.modelo.rowCount():
                self._seleccionar(min(fila, self.modelo.rowCount() - 1))

    def _fijar(self, campo):
        if not self._hay_video():
            return
        fila = self._requiere_fila()
        if fila < 0:
            return
        msg = self.modelo.fijar(fila, campo, self.reproductor.tiempo())
        if msg:
            QMessageBox.warning(self, "No se puede aplicar", msg)

    def fijar_inicio(self):
        self._fijar("inicio")

    def fijar_fin(self):
        self._fijar("fin")

    def dividir(self):
        if not self._hay_video():
            return
        t = self.reproductor.tiempo()
        fila = self.modelo.capitulo_en(t)
        nueva = self.modelo.dividir(fila, t) if fila >= 0 else -1
        if nueva < 0:
            self.statusBar().showMessage(
                "Colócate dentro de un capítulo, no justo en su inicio, para dividirlo.", 5000)
        else:
            self._seleccionar(nueva)

    def ir_al_inicio(self):
        fila = self._fila()
        if self.video is not None and fila >= 0:
            self.reproductor.set_tiempo(self.modelo.capitulo(fila).inicio)

    def _al_cambiar_fila(self, actual, _previa):
        self._refrescar()
        if self.video is not None and self.chk_saltar.isChecked() and actual.isValid():
            self.reproductor.set_tiempo(self.modelo.capitulo(actual.row()).inicio)

    def _al_modificar_modelo(self):
        self._set_modificado(True)
        self._refrescar()

    def _refrescar(self):
        caps = [(c.inicio, c.fin, c.titulo) for c in self.modelo.caps()]
        self.timeline.set_capitulos(caps, self._fila())
        n = self.modelo.rowCount()
        self.lbl_contador.setText(f"{n} capítulo" + ("" if n == 1 else "s"))

    # ====================================================================
    # Guardar
    # ====================================================================
    def exportar(self):
        if not self._hay_video() or self.worker is not None:
            return
        if self.modelo.rowCount() == 0:
            r = QMessageBox.question(
                self, "Sin capítulos",
                "La lista está vacía: el vídeo resultante no tendrá capítulos.\n¿Continuar?")
            if r != QMessageBox.Yes:
                return
        if self.modelo.hay_graves():
            QMessageBox.warning(self, "Revisa los capítulos",
                                "Hay capítulos con el fin anterior al inicio (marcados en rojo).")
            return
        if self.modelo.hay_solapes():
            r = QMessageBox.question(
                self, "Capítulos solapados",
                "Hay capítulos que se solapan (marcados en rojo). ¿Aplicar de todos modos?")
            if r != QMessageBox.Yes:
                return

        origen = Path(self.video)
        OUTPUT_DIR.mkdir(exist_ok=True)
        sugerido = str(OUTPUT_DIR / f"{origen.stem}_editado{origen.suffix}")
        salida, _ = QFileDialog.getSaveFileName(self, "Guardar vídeo con capítulos", sugerido, FILTRO_VIDEO)
        if not salida:
            return
        if os.path.abspath(salida) == os.path.abspath(self.video):
            QMessageBox.warning(self, "Archivo no válido",
                                "No se puede sobrescribir el vídeo original. Elige otro nombre.")
            return

        self.progreso = QProgressDialog("Aplicando capítulos…", "Cancelar", 0, 100, self)
        self.progreso.setWindowTitle("Guardando")
        self.progreso.setWindowModality(Qt.WindowModal)
        self.progreso.setMinimumDuration(0)
        self.progreso.setAutoClose(False)
        self.progreso.setAutoReset(False)
        self.progreso.setValue(0)

        self.worker = ExportWorker(self.video, salida, self.modelo.ordenados(), self.info.duracion_ms, self)
        self.worker.progreso.connect(self.progreso.setValue)
        self.worker.terminado.connect(self._export_ok)
        self.worker.fallo.connect(self._export_fallo)
        self.worker.cancelado.connect(lambda: self._export_fin("Guardado cancelado.", 4000))
        self.progreso.canceled.connect(self.worker.cancelar)
        self.worker.start()

    def _export_fin(self, mensaje=None, ms=0):
        if self.progreso:
            self.progreso.close()
            self.progreso = None
        if self.worker:
            self.worker.wait()
            self.worker.deleteLater()
            self.worker = None
        if mensaje:
            self.statusBar().showMessage(mensaje, ms)

    def _export_ok(self, ruta):
        self._export_fin(f"Vídeo generado: {ruta}", 8000)
        self._set_modificado(False)
        caja = QMessageBox(self)
        caja.setWindowTitle("Listo")
        caja.setText("Vídeo generado correctamente.")
        caja.setInformativeText(ruta)
        abrir = caja.addButton("Abrir carpeta", QMessageBox.ActionRole)
        caja.addButton("Cerrar", QMessageBox.AcceptRole)
        caja.exec()
        if caja.clickedButton() is abrir:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(ruta).parent)))

    def _export_fallo(self, detalle):
        self._export_fin()
        QMessageBox.critical(self, "No se pudo generar el vídeo", detalle)

    # ====================================================================
    # Estado y cierre
    # ====================================================================
    def _set_modificado(self, valor):
        self.modificado = valor
        self._actualizar_titulo()

    def _actualizar_titulo(self):
        nombre = Path(self.video).name if self.video else None
        base = f"{nombre} — {TITULO_APP}" if nombre else TITULO_APP
        self.setWindowTitle(("● " if self.modificado else "") + base)

    def _confirmar_descartar(self):
        if not self.modificado:
            return True
        r = QMessageBox.question(
            self, "Cambios sin guardar",
            "Has modificado los capítulos y aún no los has aplicado a un vídeo.\n¿Descartar los cambios?")
        return r == QMessageBox.Yes

    def closeEvent(self, e):
        if self.worker is not None:
            QMessageBox.information(self, "Guardando", "Espera a que termine el guardado o cancélalo.")
            e.ignore()
            return
        if not self._confirmar_descartar():
            e.ignore()
            return
        self.reloj.stop()
        self.reproductor.liberar()
        e.accept()
