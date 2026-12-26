---
name: reaction-video-composer
description: >-
  Compose dual-source reaction videos locally on Windows using native FFmpeg filtergraphs or the official MIT library Zulko/moviepy (PiP corner webcam, 50/50 split-screen, 35/65 stacked facecam-over-source, audio offset sync, ducking/amix commentary balancing, and safe-zone layout). Use when editing reaction videos, duets, co-streams, or side-by-side commentary clips without paid APIs.
---

# Reaction Video Composer (FFmpeg + MIT MoviePy)

Zero-API-key local workflow for **dual-source reaction videos** (reactor webcam + source video/trailer/gameplay) on Windows/PowerShell, built around:

- **Native system `ffmpeg`** called directly (avoids non-MIT wrappers like `ffmpeg-python` which is Apache-2.0).
- **[Zulko/moviepy](https://github.com/Zulko/moviepy)** (verified **MIT** license, official repo, ~15.4k stars, pinned commit `211e4b15f6ce4f34a6a9efbfff40590e43a68f77`) for Python programmatic compositing when complex timelines, dynamic masks, or rounded webcam corners are needed.

> **Why no external "reaction auto-editor" skill?** Most reaction-style agent skills on GitHub either require paid APIs (e.g., HeyGen/Apify in `open-edits`), non-Windows/GPL cutouts (`claude-editing-skills`), or lack an MIT license. Combining native FFmpeg + MIT MoviePy keeps this 100% local, free, Windows-native, and strictly MIT.

## Layout Presets (9:16 `1080x1920` & 16:9 `1920x1080`)

### 1. Vertical 9:16 Stacked Reaction (35% reactor top / 65% source bottom)
Ideal for TikTok, Reels, and Shorts (matches `ai-stream-clipper` framing):
- Top panel (reactor): `1080x672`
- Bottom panel (source): `1080x1248`
- Keep captions on or slightly below the seam (`y ~ 670-1260px`, avoiding bottom UI buttons).

```powershell
ffmpeg -i reactor.mp4 -i source.mp4 -filter_complex `
  "[0:v]scale=1080:672:force_original_aspect_ratio=increase,crop=1080:672,setsar=1[top];`
   [1:v]scale=1080:1248:force_original_aspect_ratio=increase,crop=1080:1248,setsar=1[bot];`
   [top][bot]vstack=inputs=2[v];`
   [1:a]volume=0.45[sa];[0:a][sa]amix=inputs=2:duration=longest:dropout_transition=2,loudnorm=I=-14:TP=-1.0[a]" `
  -map "[v]" -map "[a]" -c:v libx264 -preset fast -crf 20 -r 30 -c:a aac -b:a 192k reaction_9x16.mp4
```

### 2. Vertical 9:16 Equal Split (50/50)
Swap panel heights to `1080:960` each for equal visual weight (duet / commentary debates).

### 3. Horizontal 16:9 PiP Reaction (Source fullscreen + Reactor webcam corner)
Place reactor webcam in the bottom-right corner with clean padding:

```powershell
ffmpeg -i source.mp4 -i reactor.mp4 -filter_complex `
  "[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080[bg];`
   [1:v]scale=480:-1[cam];`
   [bg][cam]overlay=W-w-36:H-h-36[v];`
   [0:a]volume=0.35[sa];[1:a][sa]amix=inputs=2:duration=first,loudnorm=I=-14:TP=-1.0[a]" `
  -map "[v]" -map "[a]" -c:v libx264 -preset fast -crf 20 -c:a aac -b:a 192k reaction_pip_16x9.mp4
```

### 4. Auto-Ducking Source Audio Behind Reactor Commentary
Use `sidechaincompress` instead of static volume so the source video dips naturally whenever the reactor speaks:

```powershell
ffmpeg -i reactor.mp4 -i source.mp4 -filter_complex `
  "[0:a]asplit=2[ra][ra_sc];`
   [1:a]volume=0.75[sa];`
   [sa][ra_sc]sidechaincompress=threshold=0.04:ratio=6:attack=25:release=300[sa_duck];`
   [ra][sa_duck]amix=inputs=2:duration=first,loudnorm=I=-14:TP=-1.0[a]" `
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k reaction_ducked.mp4
```

### 5. Syncing Audio Offset
If the reactor recording started `2.4` seconds before the source clip, shift source input with `-itsoffset 2.4 -i source.mp4` (or trim the reactor with `-ss 2.4 -i reactor.mp4`). Always verify sync visually on a clap, button click, or spoken cue.

### 6. Programmatic Python Option (`Zulko/moviepy`, MIT)
Install on demand only when needed: `pip install moviepy` (MoviePy v2 API).

```python
from moviepy import VideoFileClip, CompositeVideoClip

source = VideoFileClip("source.mp4")
reactor = VideoFileClip("reactor.mp4").resized(width=420).with_position(("right", "bottom"))
final = CompositeVideoClip([source, reactor])
final.write_videofile("reaction_moviepy.mp4", fps=30, codec="libx264", audio_codec="aac")
```

## Pairing With Other Verified MIT Skills

- **Find funny reaction peaks automatically:** run **`laughter-peak-detector`** on `reactor.mp4` audio.
- **Find chat-driven hype moments (VOD reactions):** run **`chat-spike-finder`** or **`twitch-downloader`**.
- **Add word-synced captions & final Reels check:** pass output into **`viral-video-clipper-suite`** / `ffmpeg-skill`.
- **Quality gate:** visually inspect 12-frame contact sheet with `ffmpeg-skill/scripts/look.py` before export.
- **Rights check:** Only react to/repost content within fair-use/transformative guidelines or with creator permission; keep audio commentary clearly prominent above source audio.
