# Changelog

Todos los cambios relevantes de GZWave se documentan aquí.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el versionado [SemVer](https://semver.org/lang/es/).

## [0.2.0] - 2026-12-10

### Añadido

- Rediseño completo de la interfaz con el sistema **Dark Liquid Glass**:
  fondo carbón con blobs y grano, contenedores de vidrio, tipografía Inter +
  IBM Plex Mono, acento acromático y color reservado a los estados.
- Módulo propio de iconos SVG dibujados a mano (sin librerías de iconos).
- Componentes compartidos `StatusBadge` y `ProgressBar`.
- Lógica pura del frontend extraída a `lib/` (URLs, estados, formato, cola)
  con tests unitarios en Vitest.
- `CHANGELOG.md` y documentación actualizada del proyecto.

### Cambiado

- Backend: modelos unificados en `app/models/job.py`; se elimina la
  duplicación de enums de `models/download.py`.
- Backend: los workers de descarga construyen las opciones de yt-dlp con un
  único constructor compartido.
- Backend: el consolidador de playlists sólo escribe campos de progreso y no
  puede revertir un estado terminal ni borrar el título o la ruta de salida.
- Backend: el rate limiter sólo se aplica a `/api`, sin penalizar assets.
- Frontend: un único hook de WebSocket, con reconexión limpia y sin logs de
  depuración.

### Corregido

- **Seguridad:** la subcarpeta de descarga se sanea; ya no es posible escapar
  del directorio de descargas con `..` (path traversal).
- **Seguridad:** sólo se aceptan URLs `http(s)` de YouTube o sus subdominios;
  se rechazan esquemas como `ftp://` y dominios parecidos como
  `evilyoutube.com`.
- La descarga de un job redirige al ZIP sólo cuando existen archivos, no
  cuando la lista está vacía.
- El mensaje de error del API se muestra al usuario en lugar de un texto
  genérico.

### Eliminado

- Código y assets muertos: `models/download.py`, `JobParams`, `PlaylistView`,
  el hook WebSocket duplicado, `styles.css`, la configuración `tailwind.config`,
  la especificación de diseño anterior y los scripts de UI obsoletos.
- Dependencias de iconos (`@phosphor-icons/react`, `lucide-react`) y
  `autoprefixer`.
- Logs de depuración (`console.log`/`console.error`) del frontend.
