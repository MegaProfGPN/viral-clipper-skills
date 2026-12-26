---
name: obs-replay-control
description: >-
  Automate OBS Studio locally via WebSocket v5 using Elektordi/obs-websocket-py (MIT) to save Replay Buffer clips, switch gaming/reaction/podcast scenes, toggle webcam overlays, and log recording timecodes. Zero paid APIs. Use when automating live capture workflows for gaming podcasts or reaction recordings on Windows.
---

# OBS Replay Control (MIT Wrapper)

Lightweight workspace wrapper for **[Elektordi/obs-websocket-py](https://github.com/Elektordi/obs-websocket-py)** (verified **MIT** license, ~275 stars, official author repo, zero paid API keys).

- **Pinned upstream commit:** `5099bbd6930d204000cbb12e7e290e087d138206` (`master`)
- **Upstream LICENSE:** MIT (Copyright (c) 2017 Guillaume "Elektordi" Genty)
- **Why this repo instead of `obsws-python`?** `obsws-python` is licensed under **GPL-3.0**. `obs-websocket-py` is strictly **MIT**.

## Prerequisites

- OBS Studio 28+ (ships built-in **WebSocket Server v5**).
- Enable in OBS: **Tools -> WebSocket Server Settings -> Enable WebSocket server** (default port `4455`, set a local password).
- Enable **Settings -> Output -> Replay Buffer** if using instant highlight saves.

## On-Demand Install

```powershell
uv pip install --python .venv\Scripts\python.exe obs-websocket-py
# or: pip install obs-websocket-py
```

Dependency: `websocket-client`.

## Quick Usage Patterns (Python, v5 API)

Store the OBS WebSocket password in an environment variable (`$env:OBS_WS_PASSWORD`), never hardcoded in scripts or committed files.

```python
import os
from obswebsocket import obsws, requests

client = obsws("localhost", 4455, os.environ["OBS_WS_PASSWORD"])
client.connect()
try:
    # Check OBS version & active recording timecode
    ver = client.call(requests.GetVersion()).getObsVersion()
    rec = client.call(requests.GetRecordStatus())
    print("OBS:", ver, "Recording:", rec.getOutputActive(), rec.getOutputTimecode())

    # Save instant Replay Buffer highlight clip (gaming/reaction peak)
    # client.call(requests.SaveReplayBuffer())

    # Switch scene (e.g., "Gameplay + Cam" <-> "Full Facecam Podcast" <-> "Reaction PiP")
    # client.call(requests.SetCurrentProgramScene(sceneName="Full Facecam Podcast"))
finally:
    client.disconnect()
```

## Typical Automation Ideas

- **Hotkey/Chat-Trigger Replay Save:** Save OBS Replay Buffer automatically when chat spikes (`chat-spike-finder`) or when a host hits a local trigger.
- **Podcast / Reaction Scene Logging:** Subscribe to `obswebsocket.events` to log exact timestamped scene switches (intro -> reaction -> debate) for faster post-production cutting.
- **Dual-Track Audio Capture:** Keep mic (track 1) and game/source audio (track 2) separated in OBS MKV recordings so **`reaction-video-composer`** and **`laughter-peak-detector`** can analyze clean isolated voice audio.
