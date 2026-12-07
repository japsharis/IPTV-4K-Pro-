# V82 buffered movie dubbing beta

This replaces the V81 prepared video dialog. The app uses the current movie source and playback position automatically, after explicit permission. This is an experimental, untested scene-buffered integration, not zero-delay translation.

## Private server (Ubuntu Linux, preferably NVIDIA GPU)
Install Python 3.10/3.11, FFmpeg with libx264 and AAC, then create a Python virtual environment and install compatible PyTorch/torchaudio builds for your GPU (see pytorch.org). Install flask, requests, numpy<2, soundfile and demucs. The first Demucs run downloads the htdemucs model. Keep the service private.

Set these environment variables locally, never in Git:
- SARVAM_API_KEY: your paid/eligible Sarvam account key with speech-to-text, Mayura translation and voice cloning beta access.
- JAPZ_DUB_TOKEN: generate a random 32+ character server access token, e.g. python -c "import secrets;print(secrets.token_urlsafe(32))"
- JAPZ_SOURCE_ORIGINS: exact comma-separated permitted source origins, including scheme/port, e.g. https://your-authorized-media.example (no trailing path). Only direct progressive files on trusted hosts are accepted. HTTP source addresses can expose credentials on the server-to-provider network; use HTTPS where possible.
- JAPZ_DUB_DEVICE: cuda or cpu. CPU may be much too slow.
- JAPZ_MAX_DUB_SECONDS: default 600 seconds per session, capped at 14400; this is a cost/disk safety limit. Raise only after testing.
- JAPZ_DUB_PORT: optional, default 8765.

Run python live_server.py. It listens on 127.0.0.1. Place a TLS reverse proxy with a trusted certificate in front, route only /v1/session and /media/ to it, block /internal/ from external clients. Disable access logging of session/media URLs, restrict access to your devices (VPN/firewall), use a dedicated non-root service account, and restrict outbound network access to approved source origins, Sarvam and model downloads. Do not expose Flask's development server directly to the internet. Use a single process with threads; state is local. The server forwards Range requests to the approved origin with redirects disabled. No arbitrary playlist manifests or nested protocols. Source URLs may contain subscription credentials; they stay within your private server and are not sent to the AI API. Speech clips and transcripts are sent to Sarvam, so check permission and privacy terms. Model downloads, GPU power, API billing and temporary disk use apply.

## Android
Settings > AI Live Dubbing (beta) > Server setup: enter private HTTPS server origin and access token once (stored encrypted). Start an authorized progressive MP4/MKV movie/episode, open player settings > AI Live Dubbing, select Tamil, confirm permission, Start dubbing. No manually pasted movie link. The server prepares two 12-second sections before playback, then processes more as the player reads them. Cancel/Original audio restores the original source and position. Failure or configured duration limit also returns to original audio. Keep the normal APK installation and signing unchanged.

## Limits
This is not production-ready or validated on actual hardware. It uses Demucs vocal separation, Sarvam phrase timestamps and modern-colloquial translation, then a speech-reference clone and remixes with the residual background. No guaranteed speaker diarization, original sound separation, precise lip sync or emotion matching. Short/overlapping dialogue may fail. Already-target-language or silent sections are unchanged. Source video is re-encoded to at most 1280 pixels wide for this beta. Seek only within generated sections; session position mapping is approximate. Live TV, DRM, HLS input, local files and redirects are not supported. Multiple simultaneous provider connections may be restricted. Server processing may be slower than playback and cause buffering. No end-to-end provider or Android test has been performed; do not claim zero latency. First test with a short video you own, monitor billable requests, and review the resulting audio. Stop service when not in use; clean orphaned japz-dub-* temp folders after a crash.
