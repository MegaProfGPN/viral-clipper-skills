---
name: opensource-clipping
description: >-
  Auto-clipper supporting Gaming Mode (--layout gaming-split with webcam-over-gameplay), YouTube replay heatmap weighting, multi-speaker Podcast Split-Screen (--split-screen / --dynamic-split), and active-speaker Camera Switch, with English and Bahasa Indonesia docs. Lightweight wrapper referencing the verified MIT repo NaufalRizqullah/opensource-clipping. Use for gaming split-screen VOD clips or multi-speaker gaming podcasts.
---

# OpenSource Clipping (MIT Wrapper)

Lightweight workspace wrapper for **[NaufalRizqullah/opensource-clipping](https://github.com/NaufalRizqullah/opensource-clipping)** (verified **MIT** license, ~677 stars, actively maintained, includes Bahasa Indonesia documentation at `docs/README_ID.md`).

- **Pinned upstream commit:** `d85b7f3bea39e1b24f3003a4f7d4f950bda011d8` (`main`)
- **Upstream LICENSE:** MIT

## Why It Fits Gaming Podcasts & Reactions

- **Gaming Mode (`--layout gaming-split`):** Stacks the full webcam above a centered gameplay crop (`--facecam-roi auto` or `x:y:width:height`, `--top-ratio 0.35`, `--auto-facecam-height`, `--game-crop 1:1|3:4`).
- **YouTube Replay Heatmap:** Uses viewer-replayed heatmap peaks alongside Whisper/captions to spot hype moments.
- **Podcast Split-Screen (`--split-screen`, `--dynamic-split`):** Top/bottom 9:16 framing for multi-speaker gaming podcasts (supports 3+ speakers; trigger via `diarization` or `face`).
- **Camera Switch (`--camera-switch`):** Full 9:16 crop switching to the active speaker with blurred pillarbox fallback on simultaneous speech.
- **Karaoke `.ASS` subtitles, kinetic typography, auto-BGM ducking, auto-thumbnail.**

## API & Local Cost Transparency

- **Local / free core:** `ffmpeg`, `faster-whisper`, MediaPipe BlazeFace, YOLO face tracking.
- **AI highlight curator:** Defaults to Gemini API (`GOOGLE_API_KEY`, BYOK), **OR** supports self-hosted local `vLLM` / `LiteLLM` / NVIDIA NIM (see upstream `docs/providers.md`). You can also bypass the API with `--load-gemini-json` to reuse saved `gemini_response.json`.
- **Optional `HF_TOKEN`:** Required only when enabling Pyannote speaker diarization (`--split-screen` / `--camera-switch` with `diarization` trigger).

## On-Demand Install (Windows / PowerShell)

```powershell
git clone https://github.com/NaufalRizqullah/opensource-clipping.git engines/opensource-clipping
Set-Location engines/opensource-clipping
git checkout d85b7f3bea39e1b24f3003a4f7d4f950bda011d8
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Requires Python 3.10+ and `ffmpeg` on `PATH`. GPU (CUDA) is recommended for `faster-whisper`; CPU fallback is available (`--whisper-device cpu --whisper-compute-type int8`).

## Key CLI Flags (Gaming & Podcast Splits)

```powershell
# Gaming Mode (facecam top, gameplay bottom)
python main.py --url "<YOUTUBE_URL>" --ratio 9:16 --layout gaming-split --facecam-roi auto --top-ratio 0.35 --game-crop 1:1

# Exact webcam box + dynamic panel height
python main.py --url "<URL>" --ratio 9:16 --layout gaming-split --facecam-roi 1400:720:480:300 --auto-facecam-height

# Multi-speaker gaming podcast split-screen (requires HF_TOKEN for diarization)
python main.py --url "<URL>" --ratio 9:16 --split-screen --dynamic-split --split-trigger face
```

## Notes

- For **zero-API-key** gaming VOD clipping on Windows without configuring any LLM provider or Colab backend, prefer **`ai-stream-clipper`** first.
- Upstream also offers optional YouTube/Facebook Reels auto-uploaders; never enable upload flags unless the user explicitly asks to publish.
