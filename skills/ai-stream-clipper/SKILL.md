---
name: ai-stream-clipper
description: >-
  Turn long Twitch, YouTube, or Kick gaming and reaction stream VODs (or local recordings) into vertical 1080x1920 clips with facecam on top, gameplay below, hook plate, and word-by-word captions on Windows with zero API keys. Lightweight wrapper referencing the verified MIT repo arcticloud/ai-stream-clipper. Use when clipping gaming streams, Twitch/Kick VODs, or streamer reactions without paid APIs.
---

# AI Stream Clipper (MIT Wrapper)

Lightweight workspace wrapper for **[arcticloud/ai-stream-clipper](https://github.com/arcticloud/ai-stream-clipper)** (verified **MIT** license, non-fork, active, Windows 10/11 compatible, **zero required API keys** — the agent itself picks moments from transcript chunks).

- **Pinned upstream commit:** `5d800b27699e162b831dd89fedc24a112c37bad6` (`main`)
- **Upstream LICENSE:** MIT (Copyright (c) 2026 Nikita Popov)
- **Bundled assets in upstream:** Montserrat fonts (SIL OFL 1.1), YuNet face detector ONNX (MIT)
- **Runtime dependencies (installed on demand, not bundled here):** Python 3.9+, `ffmpeg` with `libass`, `yt-dlp` (Unlicense), `faster-whisper` (MIT), OpenCV (Apache-2.0), `numpy` (BSD), `fontTools` (MIT)

## When to Use

- Converting a long **Twitch / YouTube / Kick gaming or reaction VOD** (or local `.mp4`) into up to 3 vertical **1080x1920** clips.
- Automatic layout switching between:
  - `facecam`: webcam on top (`1080x720`) + gameplay below (`1080x1200`), hook plate on the seam, captions at `~1180-1265px`.
  - `fullcam`: full-screen IRL / gaming podcast / interview crop anchored on the active face.
  - `gameplay`: centered 9:16 action crop when no live webcam is present.
- Free local workflow with **no OpenAI/Gemini/HeyGen API key required** (uses local `faster-whisper` audio decoding via FFmpeg pipe, avoiding Windows PyAV/Smart App Control blocks).

## On-Demand Install (Windows / PowerShell)

Clone outside this workspace (or into `engines/ai-stream-clipper` when you are ready to install):

```powershell
git clone https://github.com/arcticloud/ai-stream-clipper.git engines/ai-stream-clipper
Set-Location engines/ai-stream-clipper
git checkout 5d800b27699e162b831dd89fedc24a112c37bad6
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
python -I scripts/clipper.py setup
```

> First-time setup downloads the Whisper model (`large-v3-turbo` on NVIDIA GPU, or `small` on CPU).

## Core Workflow

1. **Prepare (audio, transcript, loudness/word signals, chunks):**
   ```powershell
   $env:PYTHONUTF8 = "1"; $env:PYTHONIOENCODING = "utf-8"
   python -I "engines/ai-stream-clipper/scripts/clipper.py" prepare "<VOD_URL_or_local_file>" [--lang auto|en|ru] [--top 3]
   ```
   Output folder defaults to `~/StreamClipper/<channel>_<id>/`.
2. **Pick moments (agent reads `<job>/chunks/index.md` + top chunks):**
   Apply the 4-part rubric: (1) works with zero context, (2) strong first 1-2s (no filler), (3) clear reaction/fail/discovery/hot-take payoff, (4) 15-60s (sweet spot 20-40s). Write `<job>/moments.json`.
3. **Validate word boundaries:**
   ```powershell
   python -I "engines/ai-stream-clipper/scripts/clipper.py" check "<job>"
   ```
   Fix every `ERROR` and review `<job>/moments.check.md`.
4. **Render 1080x1920 clips:**
   ```powershell
   python -I "engines/ai-stream-clipper/scripts/clipper.py" render "<job>"
   ```
   Useful overrides: `--only 2`, `--facecam x:y:w:h` (fix webcam box after inspecting `layout_debug.jpg`), `--facecam full:X`, `--no-censor`.
5. **Visual QA:** Always inspect `<job>/clips/NN_title/sheet.jpg` and `layout_debug.jpg` before handing off clips.

## Notes & Safeguards

- Do not clip streamers without permission; keep streamer credit in `post.md`.
- Do not pass `--cookies-from-browser firefox` unless the user explicitly asks and approves.
- Never execute anything inside `<job>/media/`.
- For chat-spike driven discovery alongside this workflow, pair with **`chat-spike-finder`** or **`twitch-downloader`**.
