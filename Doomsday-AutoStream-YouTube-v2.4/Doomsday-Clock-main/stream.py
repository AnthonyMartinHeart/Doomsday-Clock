#!/usr/bin/env python3
"""Doomsday AutoStream: reloj original -> Chromium -> FFmpeg -> YouTube Live."""

import getpass
import os
import signal
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
CLOCK_DIR = Path(os.environ.get("CLOCK_DIR", BASE_DIR))
HTML_FILE = CLOCK_DIR / "index.html"
configured_audio = os.environ.get("AUTOSTREAM_AUDIO")
AUDIO_FILE = (
    Path(configured_audio)
    if configured_audio
    else CLOCK_DIR / "sfx clock_3.mp3"
)
if not configured_audio and not AUDIO_FILE.exists():
    AUDIO_FILE = BASE_DIR / "SFX CLOCK_3.mp3"
LOG_FILE = Path(os.environ.get("AUTOSTREAM_LOG", BASE_DIR / "autostream_ffmpeg.log"))
TIMEZONE = os.environ.get("TIMEZONE", "America/Santiago")

# Perfil conservador para reducir carga de CPU y ancho de banda.
WIDTH, HEIGHT = 1280, 720
CAPTURE_FPS = 15
OUTPUT_FPS = 30
VIDEO_BITRATE = "2500k"
AUDIO_BITRATE = "128k"
END_HOLD_SECONDS = 10
shutdown_requested = threading.Event()


def parse_bool(value):
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "y", "s", "si"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    raise ValueError("STREAM_AUDIO debe ser true o false.")


def ask_settings():
    interactive = sys.stdin.isatty()
    if interactive:
        print("\n=== DOOMSDAY AUTOSTREAM ===")
        print("Transmite el reloj original a YouTube Live y termina al llegar a cero.")

    stream_key = os.environ.get("YOUTUBE_STREAM_KEY", "").strip()
    if not stream_key and interactive:
        if sys.platform == "win32":
            input("Copia la clave en YouTube Studio y luego presiona Enter aquí... ")
            try:
                result = subprocess.run(
                    ["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=True,
                )
                stream_key = result.stdout.strip()
            except (OSError, subprocess.SubprocessError):
                print("No pude leer el portapapeles automáticamente.")

        if not stream_key:
            stream_key = getpass.getpass("Pega la clave (no se mostrará): ").strip()

    if not stream_key:
        raise RuntimeError(
            "Falta YOUTUBE_STREAM_KEY. Configúrala como variable de entorno; "
            "en Docker, usa el archivo .env local."
        )
    if len(stream_key) < 10 or any(ch.isspace() for ch in stream_key):
        raise ValueError("YOUTUBE_STREAM_KEY parece incompleta o contiene espacios.")

    audio_setting = os.environ.get("STREAM_AUDIO")
    if audio_setting is None and interactive:
        answer = input("¿Incluir SFX CLOCK_3.mp3 en bucle? [S/n]: ").strip().lower()
        use_audio = answer not in ("n", "no")
    elif audio_setting is None:
        use_audio = True
    else:
        use_audio = parse_bool(audio_setting)

    rtmp_base = os.environ.get(
        "YOUTUBE_RTMP_URL", "rtmp://a.rtmp.youtube.com/live2"
    ).strip()
    if not rtmp_base:
        raise ValueError("YOUTUBE_RTMP_URL no puede estar vacía.")

    return f"{rtmp_base.rstrip('/')}/{quote(stream_key, safe='')}", use_audio


def make_ffmpeg_command(ffmpeg_path, rtmp_url, use_audio):
    cmd = [
        ffmpeg_path, "-hide_banner", "-loglevel", "warning",
        "-thread_queue_size", "256",
        "-f", "image2pipe", "-framerate", str(CAPTURE_FPS),
        "-vcodec", "mjpeg", "-i", "pipe:0",
    ]

    if use_audio and AUDIO_FILE.exists():
        # Leer el MP3 a velocidad real y repetirlo continuamente.
        cmd += [
            "-thread_queue_size", "256",
            "-re", "-stream_loop", "-1", "-i", str(AUDIO_FILE),
        ]

    cmd += ["-map", "0:v:0"]
    if use_audio and AUDIO_FILE.exists():
        cmd += ["-map", "1:a:0"]

    cmd += [
        "-vf", f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
               f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,"
               f"fps={OUTPUT_FPS},format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-tune", "zerolatency",
        "-b:v", VIDEO_BITRATE, "-maxrate", VIDEO_BITRATE, "-bufsize", "5000k",
        "-g", str(OUTPUT_FPS * 2), "-keyint_min", str(OUTPUT_FPS * 2),
        "-max_muxing_queue_size", "2048",
    ]

    if use_audio and AUDIO_FILE.exists():
        cmd += [
            "-af", "aresample=async=1:first_pts=0",
            "-c:a", "aac", "-b:a", AUDIO_BITRATE, "-ar", "44100", "-ac", "2",
        ]
    else:
        cmd += ["-an"]

    # No usar -shortest: el programa controla el final al llegar el contador a cero.
    cmd += [
        "-rw_timeout", "15000000",
        "-flvflags", "no_duration_filesize", "-f", "flv", rtmp_url,
    ]
    return cmd


def start_ffmpeg(ffmpeg_path, rtmp_url, use_audio):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    log_handle = open(LOG_FILE, "w", encoding="utf-8", errors="replace")
    try:
        process = subprocess.Popen(
            make_ffmpeg_command(ffmpeg_path, rtmp_url, use_audio),
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=log_handle,
            bufsize=0,
        )
    except Exception:
        log_handle.close()
        raise
    process._autostream_log_handle = log_handle
    return process


def close_log(ffmpeg):
    handle = getattr(ffmpeg, "_autostream_log_handle", None) if ffmpeg else None
    if handle and not handle.closed:
        handle.close()


def finish_ffmpeg(ffmpeg):
    if not ffmpeg:
        return
    if ffmpeg.poll() is None:
        try:
            if ffmpeg.stdin:
                ffmpeg.stdin.close()
            ffmpeg.wait(timeout=20)
        except (BrokenPipeError, OSError):
            pass
        except subprocess.TimeoutExpired:
            print("FFmpeg no cerró a tiempo; solicitando cierre...")
            ffmpeg.terminate()
            try:
                ffmpeg.wait(timeout=5)
            except subprocess.TimeoutExpired:
                ffmpeg.kill()
                ffmpeg.wait()
    close_log(ffmpeg)


def print_ffmpeg_log():
    if not LOG_FILE.exists():
        return
    print("\nÚltimos mensajes de FFmpeg:")
    try:
        lines = LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()
        for line in lines[-18:]:
            print(line)
    except OSError:
        print("No se pudo leer el registro de FFmpeg.")


def run_stream(rtmp_url, use_audio):
    ffmpeg_path = shutil.which("ffmpeg")
    if not ffmpeg_path:
        raise RuntimeError("No encuentro FFmpeg en PATH.")
    if not HTML_FILE.exists():
        raise RuntimeError(f"No encuentro {HTML_FILE.name}.")
    if use_audio and not AUDIO_FILE.exists():
        print("Aviso: no se encontró el MP3; la transmisión será silenciosa.")
        use_audio = False

    print("\nIniciando Chromium y FFmpeg...")
    print("Haz la primera prueba como emisión NO LISTADA en YouTube.")
    print("Captura: 720p / 15 fps; salida: 720p / 30 fps.")
    print("El reloj se mantendrá 10 segundos en cero y luego se cortará la señal.")
    print("Para detener manualmente antes: CTRL+C.\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--autoplay-policy=no-user-gesture-required",
                  "--disable-dev-shm-usage", "--no-sandbox"],
        )
        context = browser.new_context(
            viewport={"width": WIDTH, "height": HEIGHT},
            device_scale_factor=1,
            reduced_motion="no-preference",
            timezone_id=TIMEZONE,
        )
        page = context.new_page()
        ffmpeg = None
        zero_started_at = None
        target_hold_completed = False

        try:
            page.goto(HTML_FILE.as_uri(), wait_until="load", timeout=60000)
            if shutdown_requested.is_set():
                print("\nDetención manual solicitada...")
                return False
            page.add_style_tag(content="""
                #viewSettingsButton, #creditToggle, #pageCredit { display: none !important; }
                html, body { width: 100%; height: 100%; overflow: hidden !important; }
            """)
            page.wait_for_timeout(2500)
            if shutdown_requested.is_set():
                print("\nDetención manual solicitada...")
                return False
            target_text = page.evaluate("() => EFFECTIVE_TARGET.toLocaleString()")
            print(f"Fecha efectiva detectada en el reloj: {target_text}")
            print("Comprueba que coincida con la fecha/hora que esperas.\n")
            if page.evaluate("() => Date.now() >= EFFECTIVE_TARGET.getTime()"):
                print("La fecha objetivo ya pasó; no se iniciará una nueva transmisión.")
                return True

            ffmpeg = start_ffmpeg(ffmpeg_path, rtmp_url, use_audio)
            interval = 1.0 / CAPTURE_FPS
            next_frame = time.monotonic()
            frames = 0
            last_status = time.monotonic()

            while True:
                if shutdown_requested.is_set():
                    print("\nDetención manual solicitada...")
                    break
                if ffmpeg.poll() is not None:
                    raise RuntimeError(
                        f"FFmpeg terminó con código {ffmpeg.returncode}."
                    )

                reached_zero = page.evaluate(
                    "() => Date.now() >= EFFECTIVE_TARGET.getTime()"
                )
                if reached_zero and zero_started_at is None:
                    zero_started_at = time.monotonic()
                    print(f"\n¡EL CONTADOR LLEGÓ A CERO! Esperando {END_HOLD_SECONDS} segundos...")

                frame = page.screenshot(type="jpeg", quality=85, full_page=False)
                if shutdown_requested.is_set():
                    print("\nDetención manual solicitada...")
                    break
                try:
                    ffmpeg.stdin.write(frame)
                except (BrokenPipeError, OSError) as exc:
                    raise RuntimeError("Se perdió la entrada de video de FFmpeg.") from exc

                frames += 1
                now = time.monotonic()
                if now - last_status >= 30:
                    print(f"Transmitiendo... {frames} capturas enviadas.")
                    last_status = now

                if zero_started_at is not None and now - zero_started_at >= END_HOLD_SECONDS:
                    print("Tiempo cumplido. Cerrando la señal hacia YouTube...")
                    target_hold_completed = True
                    break

                next_frame += interval
                delay = next_frame - time.monotonic()
                if delay > 0:
                    time.sleep(delay)
                else:
                    next_frame = time.monotonic()

        except KeyboardInterrupt:
            shutdown_requested.set()
            print("\nDetención manual solicitada...")
        finally:
            finish_ffmpeg(ffmpeg)
            context.close()
            browser.close()
            if ffmpeg is not None:
                print("Transmisor detenido.")
                print("Revisa YouTube Studio; quizá debas pulsar 'Finalizar emisión'.")

        return target_hold_completed


def handle_termination(signum, frame):
    shutdown_requested.set()


def main():
    shutdown_requested.clear()
    signal.signal(signal.SIGINT, handle_termination)
    signal.signal(signal.SIGTERM, handle_termination)
    try:
        rtmp_url, use_audio = ask_settings()
        finished_at_target = run_stream(rtmp_url, use_audio)
        if finished_at_target and parse_bool(
            os.environ.get("KEEP_CONTAINER_ALIVE", "false")
        ):
            print("Fecha objetivo cumplida. El contenedor quedará inactivo hasta detenerlo.")
            while not shutdown_requested.wait(3600):
                pass
    except KeyboardInterrupt:
        print("\nDetención solicitada.")
    except Exception as exc:
        print(f"\nLa transmisión se detuvo: {exc}")
        print_ffmpeg_log()
        print("\nEl contenedor volverá a intentarlo automáticamente.")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
