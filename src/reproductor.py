"""Reproductor VLC incrustado en un widget de Qt."""
import platform

from PySide6.QtCore import QTimer


class Reproductor:
    def __init__(self, vlc, widget):
        self.vlc = vlc
        self.widget = widget
        self.instancia = vlc.Instance("--quiet", "--no-video-title-show")
        self.player = self.instancia.media_player_new()
        # Que el ratón y el teclado los gestione Qt, no VLC
        self.player.video_set_mouse_input(False)
        self.player.video_set_key_input(False)
        self._osd_activo = False
        self._osd_texto = None

    def _enlazar(self):
        wid = int(self.widget.winId())
        sistema = platform.system()
        if sistema == "Windows":
            self.player.set_hwnd(wid)
        elif sistema == "Darwin":
            self.player.set_nsobject(wid)
        else:
            self.player.set_xwindow(wid)

    def cargar(self, ruta):
        """Carga el vídeo y deja mostrado el primer fotograma, en pausa."""
        self.player.stop()
        self._osd_activo = False
        self._osd_texto = None
        self.player.set_media(self.instancia.media_new(ruta))
        self._enlazar()
        self.player.audio_set_mute(True)
        self.player.play()
        self._esperar_y_pausar(40)

    def _esperar_y_pausar(self, intentos):
        if self.player.get_state() == self.vlc.State.Playing:
            self.player.set_pause(1)
            self.player.audio_set_mute(False)
        elif intentos > 0:
            QTimer.singleShot(50, lambda: self._esperar_y_pausar(intentos - 1))
        else:
            self.player.audio_set_mute(False)

    # ---- Control --------------------------------------------------------
    def reproduciendo(self):
        return bool(self.player.is_playing())

    def alternar(self):
        if self.reproduciendo():
            self.player.pause()
        else:
            self.player.play()

    def tiempo(self):
        return max(0, self.player.get_time())

    def set_tiempo(self, ms):
        self.player.set_time(max(0, int(ms)))

    def paso_fotograma(self, adelante, fps):
        if self.reproduciendo():
            self.player.pause()
        if adelante:
            self.player.next_frame()
        else:
            self.set_tiempo(self.tiempo() - round(1000 / max(fps, 1)))

    def velocidad(self, factor):
        self.player.set_rate(factor)

    def volumen(self, valor):
        self.player.audio_set_volume(int(valor))

    def osd(self, activo, texto):
        """Superpone el tiempo actual sobre el vídeo (marquee de VLC)."""
        M = self.vlc.VideoMarqueeOption
        try:
            if activo:
                if not self._osd_activo:
                    self.player.video_set_marquee_int(M.Color, 0xFFFFFF)
                    self.player.video_set_marquee_int(M.Opacity, 220)
                    self.player.video_set_marquee_int(M.Size, 26)
                    self.player.video_set_marquee_int(M.Position, 5)  # arriba-izquierda
                    self.player.video_set_marquee_int(M.Timeout, 0)
                    self.player.video_set_marquee_int(M.Enable, 1)
                    self._osd_activo = True
                if texto != self._osd_texto:
                    self.player.video_set_marquee_string(M.Text, texto)
                    self._osd_texto = texto
            elif self._osd_activo:
                self.player.video_set_marquee_int(M.Enable, 0)
                self._osd_activo = False
                self._osd_texto = None
        except Exception:  # noqa: BLE001 - el OSD es opcional
            pass

    def liberar(self):
        try:
            self.player.stop()
            self.player.release()
            self.instancia.release()
        except Exception:  # noqa: BLE001
            pass
