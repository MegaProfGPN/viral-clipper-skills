# Optional External GitHub Clipper Engines (`engines/`)

> **Catatan:** Folder `engines/` **tidak disertakan** di dalam repo `viral-clipper-skills`. Kelima engine di bawah ini bersifat **opsional** dan hanya perlu di-clone secara terpisah oleh pengguna jika ingin memakai pipeline eksternal di luar alur inti `viral-video-clipper-suite`.

---

## Optional Setup & Engine Routing Table

| # | Engine Repo | Suggested Local Clone Path | Installed Sub-Skill | Best Used For |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `AgriciDaniel/claude-shorts` | `engines/claude-shorts/` | [`shorts`](../../shorts/SKILL.md) | Interactive longform-to-shortform scoring + Remotion animated captions (Bold/Bounce/Clean) + FFmpeg export |
| 2 | `ClipsAI/clipsai` | `engines/clipsai/` | [`clipsai`](../../clipsai/SKILL.md) | NLP topic segmentation (TextTiling + BERT) & Pyannote active-speaker 9:16 reframing for multi-speaker podcasts |
| 3 | `Anil-matcha/AI-Youtube-Shorts-Generator` | `engines/AI-Youtube-Shorts-Generator/` | [`youtube-shorts-generator`](../../youtube-shorts-generator/SKILL.md) | Rapid YouTube URL → top-N viral highlight ranking (0–100 virality framework) + vertical auto-crop |
| 4 | `mutonby/openshorts` | `engines/openshorts/` | [`openshorts`](../../openshorts/SKILL.md) | Full-stack Docker/API/MCP clipper with face-tracking, caption restyling, re-cutting & multi-platform auto-publishing |
| 5 | `harry0703/MoneyPrinterTurbo` | `engines/MoneyPrinterTurbo/` | [`moneyprinterturbo-video`](../../moneyprinterturbo-video/SKILL.md) | End-to-end topic/script → faceless short video with auto stock-footage B-roll (Pexels/Pixabay), TTS, music & subtitles |

---

## Cara Pasang Opsional (Jika Diperlukan)

Jalankan hanya untuk engine yang memang ingin dipakai:

```powershell
New-Item -ItemType Directory -Force -Path engines | Out-Null
# Contoh:
git clone https://github.com/AgriciDaniel/claude-shorts.git engines/claude-shorts
```

## Decision Guide: Which Engine to Pick?

- **Editorial / Anti-AI-Slop Podcast Clipper (Default, Tanpa `engines/`):** Gunakan alur inti `viral-video-clipper-suite` (`faster-whisper` + `ffmpeg-skill` + `SUITE/scripts/render.mjs` + `SUITE/templates/subtitled.html` + `Rough.js` + `find-broll`).
- **Interactive Clip Picker + Remotion Captions:** Opsional via `shorts` (`engines/claude-shorts`).
- **Multi-Speaker Podcast Active-Speaker Face Tracking:** Opsional via `openshorts` (`engines/openshorts`, Docker/MCP) atau `clipsai` (`engines/clipsai`, Pyannote).
- **Fast Top-N Viral Scoring from YouTube Link:** Opsional via `youtube-shorts-generator` (`engines/AI-Youtube-Shorts-Generator`).
- **Faceless / Automated Stock B-Roll Shorts:** Opsional via `moneyprinterturbo-video` (`engines/MoneyPrinterTurbo`).
