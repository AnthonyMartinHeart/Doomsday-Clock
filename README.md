# Doomsday Clock — YouTube AutoStream

El directo usa la página principal de este repositorio (`index.html`,
`script.js`, `styles.css` y sus recursos), incluyendo el contador corregido y el
aviso rojo de las últimas cinco horas. El programa de captura de
`Doomsday-AutoStream-YouTube-v2.4/Doomsday-Clock-main/stream.py` solo automatiza
Chromium y FFmpeg; no usa la copia de la web que está dentro de esa carpeta.

## Ejecutar en un VPS Linux con Termius y Docker

1. Clona el repositorio en el servidor y entra a su carpeta raíz:

   ```sh
   git clone <URL_DEL_REPOSITORIO>
   cd <CARPETA_DEL_REPOSITORIO>
   ```

2. Crea el archivo local con tu clave de YouTube:

   ```sh
   cp .env.example .env
   nano .env
   chmod 600 .env
   ```

   `.env` está excluido de Git. No pegues la clave en el código ni la compartas.

3. En YouTube Studio inicia primero una emisión de prueba **No listada**. Luego
   construye e inicia el stream desde la raíz del repo:

   ```sh
   docker compose up -d --build
   docker compose logs -f autostream
   ```

   Confirma en el registro `Fecha efectiva detectada` (18 de diciembre de 2026,
   01:02 en `America/Santiago`) y revisa la vista previa de YouTube.

4. Para detenerlo manualmente:

   ```sh
   docker compose down
   ```

El servidor VPS debe permanecer encendido y Docker activo; Termius solo es la
conexión SSH, no el servidor. Docker reinicia el proceso ante fallos y vuelve a
iniciarlo después de un reinicio del VPS. Al llegar el contador a cero, FFmpeg
corta el RTMP y el contenedor queda inactivo, sin volver a iniciar el directo.
Comprueba en YouTube Studio si además debes pulsar **Finalizar emisión**.

Los registros están en `logs/autostream_ffmpeg.log` y la salida del proceso se
consulta con `docker compose logs`. Para actualizar en el VPS:

```sh
git pull
docker compose up -d --build
```

Consulta [la guía detallada de AutoStream](./Doomsday-AutoStream-YouTube-v2.4/Doomsday-Clock-main/README_AUTOSTREAM.md).