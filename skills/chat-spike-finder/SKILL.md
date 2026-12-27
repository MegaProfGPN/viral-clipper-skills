---
name: chat-spike-finder
description: >-
  Download YouTube Live, Twitch, or Zoom chat replays with zero authentication using xenova/chat-downloader (MIT) and detect high-activity chat spikes into ranked highlight timestamp windows using the bundled pure-Python stdlib helper scripts/find_chat_spikes.py. Use for finding viral moments, hype reactions, and funny peaks in gaming podcasts, livestreams, and VODs before downloading full HD footage.
---

# Chat Spike Finder (MIT Wrapper + Stdlib Analyzer)

Lightweight wrapper for **[xenova/chat-downloader](https://github.com/xenova/chat-downloader)** (verified **MIT** license, ~1.2k stars, zero auth/API key required) paired with a local pure-Python standard-library analyzer **[scripts/find_chat_spikes.py](./scripts/find_chat_spikes.py)** that supports:

- `chat-downloader` JSON output (YouTube Live, Twitch, Zoom)
- `TwitchDownloaderCLI` JSON output (`comments[].content_offset_seconds`)
- `yt-dlp` `.live_chat.json` (JSONL `replayChatItemAction` format)

- **Pinned upstream commit:** `94ed3fe9dd2af8f193ea5b25adc7509a8cbb0e63` (`master`)
- **Upstream LICENSE:** MIT (Copyright (c) 2021, xenova)

## Supported Sites (`chat-downloader`)

- **YouTube.com** — Livestreams, past broadcasts (VOD chat replay), and premieres
- **Twitch.tv** — Livestreams, past broadcasts, and clips
- **Zoom.us** — Past broadcasts

> **Kick note:** `chat-downloader` does not natively support Kick. For Kick VODs without chat logs, use **`ai-stream-clipper`** (audio loudness + transcript signals).

## On-Demand Install

Install `chat-downloader` only when you need to download chat replays directly (the bundled `find_chat_spikes.py` runs with Python 3.10+ stdlib alone):

```powershell
# Preferred inside workspace .venv
uv pip install --python .venv\Scripts\python.exe chat-downloader
# Or standard pip
pip install chat-downloader
```

## Workflow

### 1. Download chat replay (zero auth / no API key)
```powershell
chat_downloader "<YOUTUBE_OR_TWITCH_VOD_URL>" --output chat.json
```
Optional filters: `--start_time 0:00:00 --end_time 2:00:00` or `--message_groups "messages superchat"`.

*(For Twitch VODs with BTTV/FFZ/7TV emotes or overlay rendering, prefer **`twitch-downloader`** and pass its `chat.json` straight into step 2.)*

### 2. Detect chat spikes and rank highlight windows
```powershell
python .agents/skills/chat-spike-finder/scripts/find_chat_spikes.py chat.json --window 10 --pad-before 20 --pad-after 25 --top 10 --out spikes.json
```

What `find_chat_spikes.py` computes:
- Bins messages into fixed windows (`--window`, default `10s`).
- Calculates mean, sample stdev (with robust floor), and **z-score** per window.
- Counts hype/reaction keywords (configurable via `--keywords`, includes English + Indonesian gaming/reaction markers by default: `clip`, `pog`, `lmao`, `kekw`, `w`, `l`, `omg`, `wtf`, `ngakak`, `gila`, `anjir`, `wkwk`, `gg`).
- Merges adjacent hot windows within `--merge-gap` seconds and pads each window (`--pad-before` / `--pad-after`) so you capture the setup + reaction payoff.
- Prints a clean ranked table and optionally writes JSON (`--out spikes.json`).

Pass `--duration 3600` for a one-hour recording to cap proposed ranges. With an unknown duration, check the padded end against the actual recording before cutting.

### 3. Feed top windows into clipping
- Download only the top windows with **`twitch-downloader`** (`-b`/`-e`) or `yt-dlp --download-sections`.
- Then edit/reframe with **`ai-stream-clipper`**, **`reaction-video-composer`**, or **`viral-video-clipper-suite`**.
