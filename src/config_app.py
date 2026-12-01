"""Configuración de la aplicación y localización de VLC."""
import json
import os
import platform

from .utilidades import BASE_DIR

CONFIG_FILE = BASE_DIR / "config.json"

RUTAS_TIPICAS = [
    r"C:\Program Files\VideoLAN\VLC",
    r"C:\Program Files (x86)\VideoLAN\VLC",
    "/usr/lib/vlc",
    "/usr/local/lib/vlc",
    "/Applications/VLC.app/Contents/MacOS/lib",
]
LIBRERIAS = ("libvlc.dll", "libvlc.dylib", "libvlc.so")


class ConfigError(Exception):
    """Error de configuración que se muestra al usuario."""


def cargar_config() -> dict:
    """Lee config.json. Si no existe, usa valores por defecto."""
    if not CONFIG_FILE.exists():
        return {}
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        raise ConfigError(f"No se pudo leer {CONFIG_FILE.name}: {e}")


def _tiene_libvlc(ruta: str) -> bool:
    return os.path.isdir(ruta) and any(
        os.path.exists(os.path.join(ruta, lib)) for lib in LIBRERIAS
    )


def _registrar_ruta(ruta: str) -> None:
    """Hace visible la carpeta de VLC para este proceso."""
    sistema = platform.system()
    if sistema == "Windows":
        os.environ["PATH"] = ruta + os.pathsep + os.environ.get("PATH", "")
        if hasattr(os, "add_dll_directory"):
            os.add_dll_directory(ruta)
    else:
        var = "LD_LIBRARY_PATH" if sistema == "Linux" else "DYLD_LIBRARY_PATH"
        os.environ[var] = ruta + os.pathsep + os.environ.get(var, "")
    plugins = os.path.join(ruta, "plugins")
    if os.path.isdir(plugins):
        os.environ.setdefault("VLC_PLUGIN_PATH", plugins)


def preparar_vlc():
    """Localiza VLC, importa python-vlc y devuelve el módulo."""
    vlc_path = str(cargar_config().get("vlc_path", "")).strip()

    if vlc_path:
        if not _tiene_libvlc(vlc_path):
            raise ConfigError(
                f"La ruta '{vlc_path}' no contiene libvlc.\n"
                f"Revisa 'vlc_path' en {CONFIG_FILE.name}."
            )
        _registrar_ruta(vlc_path)
    else:
        for ruta in RUTAS_TIPICAS:
            if _tiene_libvlc(ruta):
                _registrar_ruta(ruta)
                break

    try:
        import vlc  # noqa: PLC0415 (se importa tarde a propósito)
    except Exception as e:
        raise ConfigError(
            "No se pudo cargar VLC.\n"
            f"Instala VLC (misma arquitectura que Python) o indica su carpeta en "
            f"'vlc_path' de {CONFIG_FILE.name}.\n\nDetalle: {e}"
        )
    return vlc
