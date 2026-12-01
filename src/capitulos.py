"""Lectura de capítulos (ffprobe) y escritura del vídeo final (ffmpeg)."""
import json
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field

from PySide6.QtCore import QThread, Signal

from .utilidades import CREATE_NO_WINDOW


class FFmpegError(Exception):
    pass


@dataclass
class Capitulo:
    inicio: int  # milisegundos
    fin: int     # milisegundos
    titulo: str


@dataclass
class InfoVideo:
    duracion_ms: int = 0
    fps: float = 25.0
    capitulos: list = field(default_factory=list)


def comprobar_herramientas() -> None:
    faltan = [n for n in ("ffmpeg", "ffprobe") if shutil.which(n) is None]
    if faltan:
        raise FFmpegError(
            f"No se encuentra {' ni '.join(faltan)} en el PATH.\n"
            "Instala FFmpeg y asegúrate de que se puede ejecutar desde la terminal."
        )


def _fps(texto: str) -> float:
    try:
        num, den = texto.split("/")
        valor = float(num) / float(den)
        return valor if valor > 0 else 25.0
    except (ValueError, ZeroDivisionError, AttributeError):
        return 25.0


def sondear(video: str) -> InfoVideo:
    """Devuelve duración, fps y capítulos del vídeo en una sola llamada."""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json",
         "-show_chapters", "-show_format", "-show_streams", video],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        creationflags=CREATE_NO_WINDOW,
    )
    if r.returncode != 0 or not r.stdout:
        raise FFmpegError(f"ffprobe no pudo leer el archivo.\n{r.stderr.strip()}")
    datos = json.loads(r.stdout)

    duracion = 0.0
    try:
        duracion = float(datos.get("format", {}).get("duration", 0))
    except (TypeError, ValueError):
        pass

    fps = 25.0
    for s in datos.get("streams", []):
        if s.get("codec_type") == "video":
            fps = _fps(s.get("avg_frame_rate", "")) if s.get("avg_frame_rate", "0/0") != "0/0" \
                else _fps(s.get("r_frame_rate", ""))
            if not duracion:
                try:
                    duracion = float(s.get("duration", 0))
                except (TypeError, ValueError):
                    pass
            break

    capitulos = [
        Capitulo(
            inicio=round(float(ch.get("start_time", 0)) * 1000),
            fin=round(float(ch.get("end_time", 0)) * 1000),
            titulo=ch.get("tags", {}).get("title", ""),
        )
        for ch in datos.get("chapters", [])
    ]
    return InfoVideo(round(duracion * 1000), fps, capitulos)


def _escapar(titulo: str) -> str:
    """Escapa los caracteres especiales del formato FFMETADATA."""
    una_linea = " ".join(titulo.split())
    return re.sub(r"([=;#\\])", r"\\\1", una_linea)


def escribir_ffmetadata(ruta: str, capitulos) -> None:
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(";FFMETADATA1\n")
        for c in capitulos:
            f.write("[CHAPTER]\nTIMEBASE=1/1000\n")
            f.write(f"START={c.inicio}\nEND={c.fin}\n")
            f.write(f"title={_escapar(c.titulo)}\n")


_RE_PROGRESO = re.compile(r"^\w+=\S*$")


class ExportWorker(QThread):
    """Aplica los capítulos con ffmpeg en un solo paso, sin recodificar."""

    progreso = Signal(int)      # 0-100
    terminado = Signal(str)     # ruta del archivo generado
    fallo = Signal(str)
    cancelado = Signal()

    def __init__(self, video, salida, capitulos, duracion_ms, parent=None):
        super().__init__(parent)
        self.video, self.salida = video, salida
        self.capitulos = sorted(capitulos, key=lambda c: c.inicio)
        self.duracion_ms = max(1, duracion_ms)
        self._cancelar = False

    def cancelar(self):
        self._cancelar = True

    def run(self):
        fd, meta = tempfile.mkstemp(prefix="capitulos_", suffix=".txt")
        os.close(fd)
        proc = None
        try:
            escribir_ffmetadata(meta, self.capitulos)
            cmd = [
                "ffmpeg", "-y", "-i", self.video, "-i", meta,
                "-map", "0:v", "-map", "0:a?", "-map", "0:s?",
                "-map_metadata", "0",      # conserva los metadatos del original
                "-map_chapters", "1",      # capítulos nuevos (sustituyen a los viejos)
                "-c", "copy", "-movflags", "+faststart",
                "-progress", "pipe:1", "-nostats", "-loglevel", "error",
                self.salida,
            ]
            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                creationflags=CREATE_NO_WINDOW,
            )
            log = []
            for linea in proc.stdout:
                if self._cancelar:
                    proc.terminate()
                    break
                linea = linea.strip()
                if linea.startswith(("out_time_us=", "out_time_ms=")):
                    try:
                        # out_time_ms de ffmpeg está en realidad en microsegundos
                        us = int(linea.split("=", 1)[1])
                        self.progreso.emit(min(99, int(us / 1000 * 100 / self.duracion_ms)))
                    except ValueError:
                        pass
                elif linea and not _RE_PROGRESO.match(linea):
                    log.append(linea)
            proc.wait()

            if self._cancelar:
                self._borrar_salida()
                self.cancelado.emit()
            elif proc.returncode != 0:
                self._borrar_salida()
                self.fallo.emit("\n".join(log[-8:]) or f"ffmpeg terminó con código {proc.returncode}")
            else:
                self.progreso.emit(100)
                self.terminado.emit(self.salida)
        except Exception as e:  # noqa: BLE001
            self.fallo.emit(str(e))
        finally:
            try:
                os.remove(meta)
            except OSError:
                pass

    def _borrar_salida(self):
        try:
            os.remove(self.salida)
        except OSError:
            pass
