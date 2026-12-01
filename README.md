# Editor de capítulos MP4

Herramienta de escritorio para ver, editar y aplicar los capítulos de un vídeo MP4.
Interfaz en PySide6 (Qt) con tema oscuro, reproductor VLC incrustado y FFmpeg/FFprobe.

## Qué hay de nuevo respecto a la versión FreeSimpleGUI

* Tema oscuro moderno y diseño redimensionable con panel dividido.
* **Línea de tiempo con los capítulos dibujados** (clic/arrastre para moverse, tooltip con título).
* Edición en línea en la tabla (doble clic) y diálogo único para añadir/editar.
* Tiempos en formato `hh:mm:ss.mmm` (también acepta segundos: `83.5`).
* Filas con errores o solapes marcadas en rojo.
* Nuevas acciones: dividir capítulo, «Inicio/Fin = ahora», saltar entre capítulos, fotograma a fotograma, velocidad y volumen.
* Atajos de teclado y arrastrar/soltar un vídeo en la ventana.
* Guardado en un solo paso de FFmpeg, en segundo plano, con barra de progreso y cancelación.
* Se **conservan los metadatos originales** del vídeo (antes se borraban) y todos los títulos admiten comillas y símbolos.
* Aviso al cerrar o abrir otro vídeo con cambios sin aplicar.

## Requisitos

* Python 3.9+
* `pip install -r requirements.txt` (PySide6, python-vlc)
* VLC Media Player (misma arquitectura que Python: 64 bits con 64 bits)
* FFmpeg y FFprobe accesibles desde la terminal

## Uso

```
python app.py                 # abre un selector de archivos
python app.py mi_video.mp4    # abre directamente un vídeo
```

`config.json` es opcional; solo hace falta si VLC no se detecta solo:

```
{ "vlc_path": "C:\\Program Files\\VideoLAN\\VLC" }
```

### Atajos

| Acción | Atajo |
|---|---|
| Abrir / Guardar | Ctrl+O / Ctrl+S |
| Reproducir/pausa | Espacio |
| ±5 s | ← / → |
| Capítulo anterior/siguiente | Ctrl+← / Ctrl+→ |
| Fotograma anterior/siguiente | , / . |
| Añadir / Editar / Eliminar | Ctrl+N / Ctrl+E / Supr |
| Inicio = ahora / Fin = ahora | [ / ] |
| Dividir capítulo aquí | Ctrl+B |

## Estructura

* `app.py`: punto de entrada.
* `src/ventana.py`: ventana principal y lógica de interacción.
* `src/modelo.py`: modelo de la tabla (validación y avisos).
* `src/capitulos.py`: ffprobe, ffmetadata y exportación con ffmpeg.
* `src/reproductor.py`: VLC incrustado.
* `src/widgets.py`: línea de tiempo.
* `src/dialogos.py`: diálogo de capítulo.
* `src/estilos.py`: tema.
* `src/config_app.py`, `src/utilidades.py`: configuración y ayudas.

Sustituyen a `layouts.py`, `tabla.py`, `eventos.py` y `validacion.py` de la versión anterior.

## Licencia

MIT.
