# Doomsday Clock AutoStream

Docker-ready YouTube Live streamer for the countdown in this repository. It
captures the local clock page with Chromium, sends it through FFmpeg, retries
runtime failures, and closes the RTMP stream when the countdown reaches zero.

Quick start: copy `.env.example` to `.env`, add your YouTube stream key, then run:

```sh
docker compose up -d --build
docker compose logs -f autostream
```

The `.env` file is ignored by Git; never commit or share your stream key. See
[README_AUTOSTREAM.md](./README_AUTOSTREAM.md) for server setup, timezone,
operation, and shutdown details.