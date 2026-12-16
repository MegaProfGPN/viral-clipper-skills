---
name: clipper
description: >-
  Global one-command launcher (`/clipper`) for the Viral Video Clipper Suite (`MegaProfGPN/viral-clipper-skills`, 83 unified skills). Use whenever the user types `/clipper` or asks to load/use their GitHub video clipper bundle in a new folder or new conversation to edit, clip, subtitle, add B-roll/motion graphics, or export 9:16 TikTok, Instagram Reels, or YouTube Shorts.
---

# `/clipper` — Global Viral Video Clipper Launcher

When triggered in **any folder or new conversation**, follow these exact steps (Zero-Scan, hemat token):

## Step 1 — Ensure Bundle Skills Are Present in Current Workspace
Check if `.agents/skills/viral-video-clipper-suite/SKILL.md` exists in the current working directory.

- **If it ALREADY exists:** skip directly to Step 2.
- **If NOT yet installed in this new folder:** install the user's public GitHub bundle in one command:
  ```powershell
  npx -y skills add MegaProfGPN/viral-clipper-skills -s '*' -a antigravity -y --copy
  ```
  *(If offline or npm is slow and `C:\Users\LENOVO\Documents\Project Clipper_Genta\.agents\skills` exists locally, copy that folder into `.agents\skills` instead).*

## Step 2 — Load ONLY the Zero-Scan Master `SKILL.md`
Read `.agents/skills/viral-video-clipper-suite/SKILL.md` (138 lines, lists all 82 sub-skills inline).
- **DO NOT** scan/list `.agents/skills/` with `ls`/`glob` — pick only the 1–3 sub-skills needed from the inline table inside `viral-video-clipper-suite/SKILL.md`.

## Step 3 — Resolve Shared Local Toolchain (No Re-Download Needed)
- **FFmpeg (Windows WinGet):**
  ```powershell
  $ffbin = (Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Filter "ffmpeg.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1).DirectoryName
  if ($ffbin) { $env:PATH = "$ffbin;" + $env:PATH }
  ```
- **Python (`faster-whisper`, `yt-dlp`, `pysrt`, `numpy`, `pyyaml`):**
  Use `.venv\Scripts\python.exe` if present in the current workspace; otherwise reuse the pre-installed shared venv at:
  `C:\Users\LENOVO\Documents\Project Clipper_Genta\.venv\Scripts\python.exe`
- **Node (`playwright-core`, `roughjs`):**
  If `node_modules\playwright-core` is missing in the new folder, run `npm init -y; npm install playwright-core roughjs`.

## Step 4 — Execute User's Video Clipping Task
Follow the 7-step Anti-AI-Slop workflow in `.agents/skills/viral-video-clipper-suite/SKILL.md` (YouTube/local ingest → viral timestamps → 9:16 30fps crop → 0ms `faster-whisper` continuous subtitles → real B-roll thumbnails → `Rough.js` hand-drawn graphics → lo-fi/SFX sidechain ducking `-14 LUFS` → visual QA → compact ~15–20 MB Reels export).
