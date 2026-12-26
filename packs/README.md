# Modular Skill Packs (`packs/`)

This repository keeps **`skills/<name>/SKILL.md` flat** so Antigravity, `tools/sync_skills.py`, `install.ps1`, relative cross-skill links, and CI all continue working without breakage.

At the same time, every single skill (**416 total**) is organized into **8 browsable modular packs** below. Click any pack folder to view its curated skills, upstream repos, licenses, and companion skills — or install just one pack with `install.ps1 -Pack <name>`.

## Pack Overview

| Pack | Folder | Primary Skills | Companion Skills | Focus |
| :--- | :--- | :---: | :---: | :--- |
| 🎬 **Core Pipeline & Clipper Suite** | [`packs/core/`](./core/README.md) | 36 | 0 | Launcher, master Zero-Scan orchestrator, FFmpeg cutting/reframing/QC, faster-whisper subtitles, cut-as-code pipeline, authentic B-roll, audio mixing, color grading, CapCut editing, and optional clipper engines. |
| 🎙️ **Podcast & Multi-Speaker** | [`packs/podcast/`](./podcast/README.md) | 18 | 11 | Podcast production, talking-head recuts, active-speaker 9:16 reframing, transcription/ASR providers, stem separation, noise cleanup, ADR/dialogue editing, dubbing, and accessible captions. |
| 🎮 **Gaming & Livestream VODs** | [`packs/gaming/`](./gaming/README.md) | 10 | 10 | Twitch, YouTube Live, and Kick VOD clipping, facecam/gameplay split layouts, chat replay download & spike detection, OBS replay buffer automation, livestream production, and game trailers/design. |
| 😮 **Reaction & Commentary** | [`packs/reaction/`](./reaction/README.md) | 7 | 11 | Dual-source reaction compositing (PiP, 50/50 split, 35/65 stacked), audio offset sync, laughter peak detection, performance direction, and video understanding/reference analysis. |
| ✨ **Motion Graphics, 3D & Code Video** | [`packs/motion-graphics/`](./motion-graphics/README.md) | 60 | 0 | HyperFrames HTML-to-video blocks, Remotion compositions, Manim explainers, Motion Canvas scenes, Three.js/WebGL/GLSL shaders, charts, lower-thirds, kinetic typography, and hand-drawn diagrams. |
| 🎞️ **Animation Principles & UI Motion** | [`packs/animation-principles/`](./animation-principles/README.md) | 141 | 0 | Structured reference guides for Disney's 12 animation principles across timing, easing, staging, emotion, roles, skill levels, web/CSS/GSAP/Framer Motion, and industry patterns. |
| 🤖 **Generative Media & AI Providers** | [`packs/generative-media/`](./generative-media/README.md) | 127 | 0 | Production workflows and provider guides for AI video, image, voice/TTS, music, SFX, avatars, lip-sync, 3D assets, editing/montage craft, cinematography, and QA/provenance. |
| 📈 **Growth, Hooks & YouTube Packaging** | [`packs/growth-youtube/`](./growth-youtube/README.md) | 17 | 4 | Viral short-form hooks, TikTok/Reels/Shorts scripts & captions, CTAs, YouTube titles/descriptions/thumbnails, content planning, audience insights, channel optimization, and repurposing. |

**Total unique skills across all 8 packs:** `416` (zero unmapped, zero duplicate primary entries).

## Installing a Single Pack (Windows / PowerShell)

```powershell
# Install all 416 skills (default)
.\skills\clipper\scripts\install.ps1 -Workspace $project

# Install only one modular pack (always includes core launcher + suite + ffmpeg-skill + companions)
.\skills\clipper\scripts\install.ps1 -Workspace $project -Pack podcast
.\skills\clipper\scripts\install.ps1 -Workspace $project -Pack gaming
.\skills\clipper\scripts\install.ps1 -Workspace $project -Pack reaction
```

Available `-Pack` values: `all`, `core`, `podcast`, `gaming`, `reaction`, `motion-graphics`, `animation-principles`, `generative-media`, `growth-youtube`.

## Regenerating & Validating Packs

```powershell
python tools/build_packs.py
python tools/build_packs.py --check
```

Source of truth for license evidence and pinned upstream commits: **[docs/CREDITS.md](../docs/CREDITS.md)** and **[skills-lock.json](../skills-lock.json)**.
