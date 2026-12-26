---
name: clipper
description: >-
  Global one-command launcher (`/clipper`) for the Viral Video Clipper Suite (`MegaProfGPN/viral-clipper-skills`, indexed automatically in `skills-index.md`). Use whenever the user types `/clipper` or asks to load/use this video clipper bundle in a new workspace to edit, clip, subtitle, add B-roll/motion graphics, or export 9:16 TikTok, Instagram Reels, or YouTube Shorts.
---

# `/clipper` — Global Viral Video Clipper Launcher

When triggered in **any workspace or new conversation**, follow these exact steps (Zero-Scan, token-efficient):

## Step 1 — Ensure Bundle Skills Are Present in Current Workspace
Check for the master SKILL.md, scripts/render.mjs, ffmpeg-skill/scripts/check.py and the installed registry tool at .agents/tools/sync_skills.py. If they exist, continue to Step 2.

Otherwise ask the user for confirmation before installing. Use [scripts/install.ps1](./scripts/install.ps1) from a complete local bundle with the project as the working directory. For an offline mirror pass -SourceSkills $env:CLIPPER_SKILLS_DIR pointing at skills/ with tools/ next to it. To install from GitHub, supply -Revision with a published 40-character commit SHA. An existing skill is preserved by default. Only if the user approves updating the launcher and master, pass -UpdateCore. This backs up the old core before replacing files and leaves other installed skills alone. Stop on any error.

## Step 2 — Load ONLY the Zero-Scan Master `SKILL.md`
Read `.agents/skills/viral-video-clipper-suite/SKILL.md`, which routes to the auto-generated `.agents/skills/viral-video-clipper-suite/references/skills-index.md`.
- **DO NOT** scan/list `.agents/skills/` with `ls`/`glob` — read `skills-index.md` and pick only the 1–3 sub-skills needed.

## Step 3 — Resolve Local Toolchain (Ask Before Installing)
- **FFmpeg (Windows WinGet):**
  ```powershell
  $ffbin = (Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Filter "ffmpeg.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1).DirectoryName
  if ($ffbin) { $env:PATH = "$ffbin;" + $env:PATH }
  ```
- **Python (`faster-whisper`, `yt-dlp`, `pysrt`, `numpy`, `pyyaml`, Pillow):**
  Prefer `.venv\Scripts\python.exe` in the current workspace (or `$env:CLIPPER_PYTHON` if configured by the user). If missing, ask the user before creating `.venv` and installing packages.
- **Node (`playwright-core`, `roughjs`):**
  Check if `node_modules\playwright-core` exists. If missing, **ask the user for confirmation** before running `npm init -y; npm install playwright-core roughjs`.

## Step 4 — Execute User's Video Clipping Task
Follow the 7-step Anti-AI-Slop workflow in `.agents/skills/viral-video-clipper-suite/SKILL.md` (YouTube/local ingest → cut → `fit.py --aspect 9:16 --fit crop` → `faster-whisper` `sub_data.js` → vetted B-roll thumbnails → `templates/subtitled.html` + `scripts/render.mjs` → sidechain-ducked `-14 LUFS` audio → visual QA → compact Reels export via `compress_reels.ps1`).
