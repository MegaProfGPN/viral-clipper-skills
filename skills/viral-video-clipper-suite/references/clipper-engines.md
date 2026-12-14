# Integrated GitHub Clipper Engines (`engines/`)

All 5 requested standalone GitHub video-clipping engines are cloned into `engines/` at the workspace root and wired into `.agents/skills/` as native sub-skills under `viral-video-clipper-suite`.

---

## Engine Routing Table

| # | Engine Repo | Local Clone Path | Installed Sub-Skill | Best Used For |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `AgriciDaniel/claude-shorts` | `engines/claude-shorts/` | [`shorts`](../../shorts/SKILL.md) | Interactive longform-to-shortform scoring + Remotion animated captions (Bold/Bounce/Clean) + FFmpeg export |
| 2 | `ClipsAI/clipsai` | `engines/clipsai/` | [`clipsai`](../../clipsai/SKILL.md) | NLP topic segmentation (TextTiling + BERT) & Pyannote active-speaker 9:16 reframing for multi-speaker podcasts |
| 3 | `Anil-matcha/AI-Youtube-Shorts-Generator` | `engines/AI-Youtube-Shorts-Generator/` | [`youtube-shorts-generator`](../../youtube-shorts-generator/SKILL.md) | Rapid YouTube URL → top-N viral highlight ranking (0–100 virality framework) + vertical auto-crop |
| 4 | `mutonby/openshorts` | `engines/openshorts/` | [`openshorts`](../../openshorts/SKILL.md) | Full-stack Docker/API/MCP clipper with face-tracking, caption restyling, re-cutting & multi-platform auto-publishing |
| 5 | `harry0703/MoneyPrinterTurbo` | `engines/MoneyPrinterTurbo/` | [`moneyprinterturbo-video`](../../moneyprinterturbo-video/SKILL.md) | End-to-end topic/script → faceless short video with auto stock-footage B-roll (Pexels/Pixabay), TTS, music & subtitles |

---

## Decision Guide: Which Engine to Pick?

- **Editorial / Anti-AI-Slop Podcast Clipper (Highest Quality, Local CPU):** Use `viral-video-clipper-suite` core (`faster-whisper` + `ffmpeg-skill` + `talking-head-b-roll` + `Rough.js` + real `find-broll` thumbnails).
- **Interactive Clip Picker + Remotion Captions:** Delegate to `shorts` (`engines/claude-shorts`).
- **Multi-Speaker Podcast Active-Speaker Face Tracking:** Use `openshorts` (`engines/openshorts`, Docker/MCP) or `clipsai` (`engines/clipsai`, Pyannote).
- **Fast Top-N Viral Scoring from YouTube Link:** Use `youtube-shorts-generator` (`engines/AI-Youtube-Shorts-Generator`) virality rubric (hook / emotional peak / opinion bomb / revelation / conflict / quotable / story peak / practical value).
- **Faceless / Automated Stock B-Roll Shorts from Topic or Script:** Use `moneyprinterturbo-video` (`engines/MoneyPrinterTurbo`, managed with `uv`).
