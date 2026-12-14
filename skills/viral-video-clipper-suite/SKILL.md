---
name: viral-video-clipper-suite
description: >-
  All-in-one master video clipper & editorial motion-graphics suite that unifies all 82 installed workspace skills plus 5 cloned GitHub clipper engines (claude-shorts, clipsai, AI-Youtube-Shorts-Generator, openshorts, MoneyPrinterTurbo) into one end-to-end workflow. Use this skill whenever the user wants to clip a YouTube/podcast/long-form video into viral 9:16 TikTok, Instagram Reels, or YouTube Shorts; pick viral timestamps; add 0ms word-synced subtitles, authentic B-roll, hand-drawn Rough.js/Remotion/HyperFrames/Manim/Motion-Canvas animations, faceless stock-footage shorts, active-speaker reframing, copyright-free backsound + SFX with auto-ducking, color grading, CapCut draft export, or mobile-friendly compression — even if they only paste a YouTube URL or say "edit/clip/perbaiki video ini".
---

# Viral Video Clipper Suite (All-in-One Master Skill)

This master skill unifies **all 82 workspace skills** installed in `.agents/skills/` and **5 cloned GitHub clipper engines** in `engines/` (`claude-shorts`, `clipsai`, `AI-Youtube-Shorts-Generator`, `openshorts`, `MoneyPrinterTurbo`) into a single, deterministic, Anti-AI-Slop production pipeline for turning long-form videos or scripts into viral, human-edited **9:16 short-form videos** for TikTok, Instagram Reels, and YouTube Shorts.

## Progressive Disclosure Map

Read only what the current task needs:
- **Full 82-Skill Routing Index:** [references/skills-catalog.md](./references/skills-catalog.md) — exact map to every installed skill across 9 production stages.
- **5 Integrated GitHub Clipper Engines:** [references/clipper-engines.md](./references/clipper-engines.md) — routing & setup for `claude-shorts`, `clipsai`, `AI-Youtube-Shorts-Generator`, `openshorts`, and `MoneyPrinterTurbo` in `engines/`.
- **Anti-AI-Slop Visual & Motion Craft:** [references/anti-ai-slop-playbook.md](./references/anti-ai-slop-playbook.md) — editorial art direction, `Rough.js` hand-drawn aesthetics, real B-roll receipts, `motion-doctrine`, `cut-the-curve`, and safe-zone layout.
- **0ms Subtitles, Backsound, SFX & Delivery Specs:** [references/audio-subtitle-specs.md](./references/audio-subtitle-specs.md) — `faster-whisper` word alignment, zero-blank-frame subtitle rendering, lo-fi/SFX sidechain ducking, `-14 LUFS`, and compact Reels export.

Reusable helper scripts in this package:
- [scripts/transcribe_clip.py](./scripts/transcribe_clip.py) — local `faster-whisper` word-level transcription via FFmpeg PCM pipe (avoids Windows PyAV bug) + continuous zero-gap phrase builder.
- [scripts/fetch_broll_thumb.py](./scripts/fetch_broll_thumb.py) — fetches real official YouTube thumbnails + metadata via `yt-dlp` and generates `broll_data.js` base64 data URIs (prevents `file://` canvas taint).
- [scripts/compress_reels.ps1](./scripts/compress_reels.ps1) — compresses master 1080×1920 MP4 to mobile-friendly ~15–20 MB (`-crf 24 -maxrate 3500k`) and runs `ffmpeg-skill/scripts/check.py --platform reels`.

---

## Local Environment Contract (Windows)

Before running commands, ensure the local tools are resolved cleanly:
- **FFmpeg (Gyan full build with `libass`):** prepend the installed WinGet `ffmpeg.exe` directory to `$env:PATH`:
  ```powershell
  $ffbin = (Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Filter "ffmpeg.exe" -Recurse | Select-Object -First 1).DirectoryName
  $env:PATH = "$ffbin;" + $env:PATH
  ```
- **Python Environment:** always invoke `.venv\Scripts\python.exe` (contains `faster-whisper`, `yt-dlp`, `pysrt`, `numpy`, `pyyaml`).
- **Node & Browser Renderer:** `node` (v24+), `playwright-core`, `roughjs`, and system Google Chrome are installed in the workspace.

---

## Master 9-Stage Clipper Workflow

Execute stages in order. Never skip visual QA (`look.py` / `--stills`) before final delivery.

### Stage 1 — Ingest & Viral Timestamp Discovery (`youtube-clipper`)
1. Fetch metadata & subtitles first (`yt-dlp --skip-download --write-auto-subs`) instead of downloading multi-hour 1080p files upfront.
2. Parse the full transcript into minute blocks and identify **Top 5 viral timestamp candidates** (45–75s each) ranked by: opening hook strength, concrete numbers/escalations, emotional or counter-intuitive payoff, and visual B-roll potential.
3. Download only the chosen clip window in 1080p MP4 using `yt-dlp --js-runtimes node --download-sections "*MM:SS-MM:SS" --force-keyframes-at-cuts`.

### Stage 2 — Framing Inspection, 9:16 Crop & 30fps Polish (`ffmpeg-skill`, `color-grading`)
1. Run `look.py raw.mp4 --tiles 4x3` and visually inspect the contact sheet to measure exact speaker horizontal centers before cropping.
2. Chain `ffmpeg-skill` tools: `cut.py` → `crop.py --rect 608:1080:X:0` → `fit.py --aspect 9:16 --width 1080` → `loudness.py --target -14`.
3. Conform to **30 fps CFR** with subtle editorial contrast/warmth (`eq=contrast=1.05:saturation=1.06:brightness=0.01`) and light temporal film grain (`noise=alls=4:allf=t+u`).
4. Inspect `talk_sheet.png` to record the exact `FACE = [left, top, right, bottom]` bounding box.

### Stage 3 — 0ms Word-Accurate Transcription (`faster-whisper`)
1. Never rely on YouTube auto-caption timing for final subtitles (typically 150–400 ms off).
2. Run `.venv\Scripts\python.exe .agents\skills\viral-video-clipper-suite\scripts\transcribe_clip.py <talk.mp4> <out_dir>` to produce exact word-level `transcript.json` and continuous zero-gap `sub_phrases.json`.
3. Include **100% of spoken words** (never summarize into bullet points); connect phrase `end` timestamps seamlessly so subtitles never blink blank between sentences.

### Stage 4 — Authentic B-Roll Sourcing (`find-broll`)
1. Prefer **real artifacts** (actual YouTube thumbnails, verified screenshots, official headlines, archival media) over synthetic AI-drawn cards.
2. Run [scripts/fetch_broll_thumb.py](./scripts/fetch_broll_thumb.py) to fetch real 1280×720 thumbnails + real view counts/titles and embed them into `assets/broll_data.js` (zero CORS/canvas taint).
3. Apply gentle Ken Burns drift (~1.5%/s) and physical editorial framing (taped photo print, subtle paper shadow, concise source credit).

### Stage 5 — Audio Design: Backsound, SFX & Sidechain Ducking (`soundtrack`, `add-sfx`, `openverse-sfx`, `audio-mixing-mastering`)
1. Layer a warm, copyright-free instrumental bed (low-passed ≤ 1800 Hz so it never fights vocal clarity) plus subtle organic SFX (*paper-whoosh* on B-roll cuts, warm *pop* on key numbers/beats) aligned to `faster-whisper` timestamps.
2. Apply FFmpeg `sidechaincompress` so the music bed automatically ducks beneath speech and breathes naturally in pauses, mastered to **`-14.0 ± 0.5 LUFS`** and **`TP <= -1.0 dBTP`**.

### Stage 6 — Anti-AI-Slop Motion Graphics & Subtitles (`no-slop-motion`, `motion-doctrine`, `cut-the-curve`, `hand-drawn-diagrams`, `talking-head-b-roll`)
1. Follow [references/anti-ai-slop-playbook.md](./references/anti-ai-slop-playbook.md):
   - No generic neon-on-black or heavy white SaaS cards over the speaker's chest.
   - Use archival paper textures (`#F4EFE6`), `Rough.js` hand-drawn marker strokes/circles/hachure bars with 6 Hz line-boil, and mirrored `power4` easing.
   - Over studio video: render floating bold editorial subtitles with tight charcoal outline + warm gold (`#FFD43B`) active word highlight (no clunky black modal box). Over light paper covers: switch to dark ink with a yellow highlighter swipe behind the active word.
2. Keep all overlays outside `FACE` and all subtitles inside the mobile safe zone (`y = 1380–1520`, `x = 80–960`).

### Stage 7 — Automated Validation & Visual QA (`talking-head-b-roll`, `ffmpeg-skill`)
1. Run `render.mjs page.html --check` with `SHOW_SUBS = false` first — must pass with **0 problems** (opaque covers, zero face collision, speech anchors in word gaps, zero text clipping).
2. Enable `SHOW_SUBS = true` AND override `window.SCENES = [{ from: 0, to: DURATION, kind: 'overlay' }]` so `render.mjs` renders **100% of frames** (never skipping speaker-only stretches!).
3. Generate `--stills` for every key beat and inspect them visually before rendering the full MP4. Fix any margin, contrast, or spacing flaw immediately.

### Stage 8 — Final Render, Mobile Compression & Compliance Check (`ffmpeg-skill`, `capcut-edit`)
1. Render the 1080×1920 30fps master MP4 via `render.mjs`.
2. Run [scripts/compress_reels.ps1](./scripts/compress_reels.ps1) to produce a crisp ~15–20 MB upload-ready MP4 while preserving the master file.
3. Verify the final MP4 with `ffmpeg-skill/scripts/check.py --platform reels` (0 FAIL) and `look.py --tiles 4x3` (visually confirm all 12 frames carry live subtitles and clean framing).
4. Optional NLE handoff: use `capcut-edit` (works with CapCut Desktop Free) or `ffmpeg-skill` `render.py --export-timeline` if the user wants to tweak manually in CapCut/Premiere/Resolve.

### Stage 9 — Delivery Format
Always hand over:
- Clickable links to the compact upload-ready MP4, contact sheet PNG, and interactive `page.html` preview.
- Verified technical summary (`Done / Steps / Check / Look`).
- Ready-to-post social caption & hashtags (and remaining viral timestamp picks if from a long video).
