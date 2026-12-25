---
name: clipper
description: >-
  Global one-command launcher (`/clipper`) for the Viral Video Clipper Suite (`MegaProfGPN/viral-clipper-skills`, 84 skills in `skills/`). Use whenever the user types `/clipper` or asks to load/use this video clipper bundle in a new workspace to edit, clip, subtitle, add B-roll/motion graphics, or export 9:16 TikTok, Instagram Reels, or YouTube Shorts.
---

# `/clipper` — Global Viral Video Clipper Launcher

When triggered in **any workspace or new conversation**, follow these exact steps (Zero-Scan, hemat token):

## Step 1 — Ensure Bundle Skills Are Present in Current Workspace
Check if `.agents/skills/viral-video-clipper-suite/SKILL.md` exists in the current working directory.

- **If it ALREADY exists:** skip directly to Step 2.
- **If NOT yet installed in this workspace:** **ask the user for confirmation first** before running any `git` / `npx` / `npm` installation command. Once approved, clone the `main` branch and create `.agents\skills` before copying:
  ```powershell
  # Option A (shallow clone of branch main — ask user before running):
  git clone --branch main --depth 1 https://github.com/MegaProfGPN/viral-clipper-skills.git .tmp-clipper-skills
  New-Item -ItemType Directory -Force -Path .agents\skills | Out-Null
  Copy-Item -Recurse -Force .tmp-clipper-skills\skills\* .agents\skills\
  Remove-Item -Recurse -Force .tmp-clipper-skills

  # Option B (skills CLI — ask user before running npx):
  npx skills add MegaProfGPN/viral-clipper-skills -s '*' -a antigravity --copy
  ```
  *(If offline and a local mirror directory is set via `$env:CLIPPER_SKILLS_DIR`, run `New-Item -ItemType Directory -Force -Path .agents\skills | Out-Null` and copy from `$env:CLIPPER_SKILLS_DIR` into `.agents\skills\` instead.)*

## Step 2 — Load ONLY the Zero-Scan Master `SKILL.md`
Read `.agents/skills/viral-video-clipper-suite/SKILL.md`, which routes to the auto-generated `.agents/skills/viral-video-clipper-suite/references/skills-index.md`.
- **DO NOT** scan/list `.agents/skills/` with `ls`/`glob` — read `skills-index.md` and pick only the 1–3 sub-skills needed.

## Step 3 — Resolve Local Toolchain (Ask Before Installing)
- **FFmpeg (Windows WinGet):**
  ```powershell
  $ffbin = (Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Filter "ffmpeg.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1).DirectoryName
  if ($ffbin) { $env:PATH = "$ffbin;" + $env:PATH }
  ```
- **Python (`faster-whisper`, `yt-dlp`, `pysrt`, `numpy`, `pyyaml`):**
  Prefer `.venv\Scripts\python.exe` in the current workspace (or `$env:CLIPPER_PYTHON` if configured by the user). If missing, ask the user before creating `.venv` and installing packages.
- **Node (`playwright-core`, `roughjs`):**
  Check if `node_modules\playwright-core` exists. If missing, **ask the user for confirmation** before running `npm init -y; npm install playwright-core roughjs`.

## Step 4 — Execute User's Video Clipping Task
Follow the 7-step Anti-AI-Slop workflow in `.agents/skills/viral-video-clipper-suite/SKILL.md` (YouTube/local ingest → cut → `fit.py --aspect 9:16 --fit crop` → `faster-whisper` `sub_data.js` → vetted B-roll thumbnails → `templates/subtitled.html` + `scripts/render.mjs` → sidechain-ducked `-14 LUFS` audio → visual QA → compact Reels export via `compress_reels.ps1`).
