# Doomsday AutoStream — YouTube Live

Esta carpeta contiene el proceso Python que automatiza Chromium y FFmpeg. En
producción, el sitio transmitido es el `index.html`, `script.js`, `styles.css` y
los recursos de la raíz del repositorio (la carpeta padre de
`Doomsday-AutoStream-YouTube-v2.4`). La configuración Docker está en esa raíz;
no ejecutar Docker Compose desde esta subcarpeta.

## Qué hace

- Abre el `index.html` original en Chromium mediante Playwright.
- Captura la página a 15 cuadros por segundo y la codifica a 30 fps con FFmpeg.
- Envía la señal a YouTube Live por RTMP.
- Puede incluir el archivo de audio original en bucle (opcional).
- Detecta la fecha efectiva desde el propio `script.js`, sin duplicar la fecha en Python.
- Cuando el reloj alcanza su fecha objetivo y muestra cero, mantiene `00` en pantalla durante 10 segundos y cierra ordenadamente la señal FFmpeg/RTMP.
- En Docker, reinicia el proceso si falla y queda inactivo después de terminar la emisión.

## Requisitos

- Un VPS/servidor Linux que permanezca encendido, con Docker Engine y el complemento `docker compose`.
- Internet estable, recursos suficientes para Chromium/FFmpeg y transmisión en directo habilitada en YouTube.
- Termius sirve para conectarse por SSH al servidor; no es el servidor ni aloja el proceso.

## Despliegue Linux con Docker

La guía canónica está en el [README de la raíz](../../README.md). Conéctate
al VPS con Termius, clona el repositorio y ejecuta estos comandos desde su raíz
(no desde esta subcarpeta):

```sh
cp .env.example .env
nano .env
chmod 600 .env
docker compose up -d --build
docker compose logs -f autostream
```

La imagen copia el sitio de la raíz al contenedor. La fecha usa
`America/Santiago` por defecto; confirma la hora efectiva en los registros.
Prueba primero como emisión no listada. `.env` está excluido de Git; no
compartas la clave de transmisión.

## Ejecución local en Windows

Se mantiene disponible `INICIAR_AUTOSTREAM.bat` para pruebas locales. Requiere
Python 3.10 o superior y FFmpeg en PATH; instala Playwright y Chromium en `.venv`.
La clave puede leerse desde el portapapeles o escribirse de forma oculta.

## Detención automática

El programa consulta `EFFECTIVE_TARGET` directamente en el JavaScript original. Cuando el navegador llega a esa fecha/hora, deja el reloj en cero durante 10 segundos y cierra FFmpeg para cortar RTMP.

**Importante sobre la fecha y zona horaria:** el reloj crea su fecha con
`new Date(2026, 11, 18, 1, 33, 0, 0)` y luego resta 31 minutos. Docker fija
Chromium en `America/Santiago` por defecto; el objetivo efectivo es el 18 de
diciembre de 2026 a la 01:02 hora de Chile. Revisa la fecha que imprime al
iniciar y cambia `TIMEZONE` en `.env` si necesitas otra zona horaria.

## Límites de esta versión

- El VPS debe seguir encendido, con Docker activo y conexión a Internet. GitHub solo aloja el código; no ejecuta la transmisión.
- Docker reinicia el proceso si FFmpeg falla, pero no puede evitar cortes del proveedor, límites de cuenta o problemas de YouTube.
- Al cerrar FFmpeg se corta la señal RTMP. Según la configuración de YouTube Live Control Room, puede ser necesario pulsar **Finalizar emisión**. Compruébalo durante la prueba no listada; cerrar RTMP no garantiza por sí solo que YouTube marque el directo como finalizado.
- El MP3 `sfx clock_3.mp3` de la raíz se reproduce en bucle. Para desactivarlo en Docker, configura `STREAM_AUDIO=false` en `.env`.
- Para actualizar el código en el servidor, ejecuta `git pull` y luego `docker compose up -d --build`.

## Seguridad

La clave RTMP es secreta. No la publiques en GitHub ni la compartas en capturas.
El archivo `.env` local está ignorado por Git; si la clave se expone, restablécela
desde YouTube Studio.


## v2.2: lectura segura de la clave en Windows

Antes de ejecutar, copia la clave desde YouTube Studio. Cuando el programa lo pida,
vuelve a la consola y pulsa Enter: leerá la clave directamente del portapapeles
sin mostrarla ni guardarla.
No compartas capturas donde aparezca la clave.


## v2.3: sincronización de audio

- La lectura del MP3 ahora usa `-re` para reproducirse a velocidad real en lugar de ser consumido tan rápido como FFmpeg pueda leerlo.
- Se aumentan las colas de entrada para manejar mejor el flujo de capturas y audio.
- En Windows, la clave se lee desde el portapapeles con PowerShell para evitar el aviso de Tkinter sobre `application has been destroyed`.
- La clave sigue sin guardarse ni mostrarse.

Si vuelve a aparecer `No space left on device`, prueba primero con audio desactivado. Si sin audio funciona de forma estable, comparte el nuevo registro de FFmpeg (sin clave RTMP).


## v2.4: perfil conservador y registro de diagnóstico

- Captura 1280x720 a 15 fps y codifica a 30 fps para reducir carga de CPU y ancho de banda.
- Reduce el bitrate de video a 2500 kb/s.
- Añade `aresample=async=1` y una cola de multiplexación mayor.
- Guarda los mensajes de FFmpeg en `autostream_ffmpeg.log` y muestra las últimas líneas si se detiene.
- No usa `-shortest`: el programa controla el cierre al llegar el contador a cero.
- Comprueba que la pista `SFX CLOCK_3.mp3` es de unos 8 segundos y se repite en bucle; no está sincronizada con cada segundo del reloj.
