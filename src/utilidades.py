"""Rutas y funciones auxiliares compartidas."""
import math
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"

# Evita que se abra una ventana de consola al lanzar ffmpeg/ffprobe en Windows
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

EXTENSIONES_VIDEO = {".mp4", ".m4v", ".m4b", ".mov"}


def fmt_tiempo(ms) -> str:
    """Milisegundos -> 'HH:MM:SS.mmm'."""
    ms = max(0, int(round(ms)))
    h, resto = divmod(ms, 3_600_000)
    m, resto = divmod(resto, 60_000)
    s, milis = divmod(resto, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{milis:03d}"


def parse_tiempo(texto: str) -> int:
    """Acepta '83.5', '1:23.5' o '01:23:45.678' y devuelve milisegundos.

    Lanza ValueError si el texto no es un tiempo válido.
    """
    t = texto.strip().replace(",", ".")
    if not t:
        raise ValueError("vacío")
    partes = t.split(":")
    if len(partes) > 3:
        raise ValueError("demasiados bloques")
    segundos = 0.0
    for p in partes:
        valor = float(p)
        if not math.isfinite(valor) or valor < 0:
            raise ValueError("valor no válido")
        segundos = segundos * 60 + valor
    return round(segundos * 1000)
