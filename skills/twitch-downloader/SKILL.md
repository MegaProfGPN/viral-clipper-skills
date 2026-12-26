---
name: twitch-downloader
description: >-
  Download Twitch VODs, clips, and chat logs (JSON/HTML/TXT with BTTV, FFZ, and 7TV emotes) and render transparent or masked chat overlay videos on Windows using TwitchDownloaderCLI. Lightweight wrapper referencing the verified MIT repo lay295/TwitchDownloader. Use for Twitch gaming podcasts, stream VOD ingestion, offline chat archiving, or chat-overlay reaction edits.
---

# TwitchDownloaderCLI (MIT Wrapper)

Lightweight workspace wrapper for **[lay295/TwitchDownloader](https://github.com/lay295/TwitchDownloader)** (verified **MIT** license, official author repo, ~4.2k stars, actively maintained, cross-platform including native **Windows CLI**, zero paid API keys).

- **Pinned upstream commit:** `1c89b320fdc5abf7d5089ae74121aa2538592560` (`master`)
- **Upstream LICENSE:** MIT (Copyright (c) lay295)
- **CLI docs reference:** `TwitchDownloaderCLI/README.md` in upstream repo

## When to Use

- Downloading a **Twitch VOD or time-trimmed segment** (`-b` / `-e`) in MP4 or audio-only M4A.
- Downloading **Twitch Clips** directly with FFmpeg metadata.
- Exporting **Twitch VOD/clip chat logs** as `.json` (ideal input for **`chat-spike-finder`** to locate hype moments!), `.html`, or `.txt`.
- Rendering **Twitch chat replay overlays** (with BTTV/FFZ/7TV emotes, badges, avatars, and `--generate-mask` alpha matte) to composite onto gaming podcast or reaction clips.

## On-Demand Install (Windows / PowerShell)

Download the official `TwitchDownloaderCLI` Windows zip from GitHub Releases (`https://github.com/lay295/TwitchDownloader/releases`) and place `TwitchDownloaderCLI.exe` on your `PATH` (or inside `engines/twitch-downloader/`). Verify with:

```powershell
TwitchDownloaderCLI.exe --version
```

Requires `ffmpeg` on `PATH` (or pass `--ffmpeg-path <path>` / run `TwitchDownloaderCLI.exe ffmpeg -d`).

## Common Commands (Windows / PowerShell)

### 1. Inspect VOD/clip metadata
```powershell
TwitchDownloaderCLI.exe info --id <VOD_OR_CLIP_ID_OR_URL> --format Table
```

### 2. Download a trimmed Twitch VOD segment (fast ingest)
```powershell
TwitchDownloaderCLI.exe videodownload --id <VOD_ID> -q 1080p60 -b 00:45:00 -e 00:50:00 --trim-mode Safe -o vod_segment.mp4
```
Use `-o vod_audio.m4a` to fetch audio only for fast transcription.

### 3. Download Twitch Clip
```powershell
TwitchDownloaderCLI.exe clipdownload --id <CLIP_ID_OR_URL> -q 1080p60 -o clip.mp4
```

### 4. Download chat JSON (for spike analysis or offline rendering)
```powershell
# Lightweight JSON for chat-spike-finder
TwitchDownloaderCLI.exe chatdownload --id <VOD_ID> -o chat.json

# Embedded emotes (BTTV/FFZ/7TV) for offline chat overlay rendering
TwitchDownloaderCLI.exe chatdownload --id <VOD_ID> -E --bttv=true --ffz=true --stv=true -o chat_embedded.json
```

### 5. Render chat overlay (+ optional alpha mask for reaction/gaming edits)
```powershell
TwitchDownloaderCLI.exe chatrender -i chat_embedded.json -h 1080 -w 420 --framerate 30 --update-rate 0.2 --generate-mask --dispersion --offline -o chat_overlay.mp4
```
Add `--ignore-users`, `--ban-words`, `--highlight-users`, or `--alternate-backgrounds` as needed.

### 6. Merge `.ts` segments
```powershell
TwitchDownloaderCLI.exe tsmerge -i parts.txt -o merged.mp4
```

## Notes & Safeguards

- Never commit or share `--oauth` tokens (only needed for subscriber-only VODs the user owns/has rights to).
- Set `--collision Overwrite|Rename|Exit` in automated scripts to avoid interactive prompts.
- Pair exported `chat.json` with **`chat-spike-finder`** to automatically find top hype windows before downloading full HD video segments.
