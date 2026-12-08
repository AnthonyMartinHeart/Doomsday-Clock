FROM python:3.12-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=America/Santiago

WORKDIR /app

COPY ["Doomsday-AutoStream-YouTube-v2.4/Doomsday-Clock-main/requirements.txt", "./requirements.txt"]

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg tzdata \
    && python -m pip install --no-cache-dir -r requirements.txt \
    && python -m playwright install --with-deps chromium \
    && ln -snf "/usr/share/zoneinfo/$TZ" /etc/localtime \
    && echo "$TZ" > /etc/timezone \
    && rm -rf /var/lib/apt/lists/*

COPY ["Doomsday-AutoStream-YouTube-v2.4/Doomsday-Clock-main/stream.py", "./stream.py"]
COPY ["index.html", "script.js", "styles.css", "doomsdaybg.mp4", "chatgpt image 22 jul 2026, 01_36_46 a.m..png", "hankengrotesk-semibold.otf", "mobile.jpeg", "sfprodisplaybold.otf", "sfx clock_3.mp3", "/app/clock/"]

CMD ["python", "-u", "stream.py"]
