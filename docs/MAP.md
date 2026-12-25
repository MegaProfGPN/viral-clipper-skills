# Peta Skill & Dependensi (`viral-clipper-skills`)

Repo ini berisi **84 direktori skill** di `skills/` (`viral-video-clipper-suite`, `clipper`, dan 82 sub-skill) serta salinan root `SKILL.md` (identik dengan `skills/viral-video-clipper-suite/SKILL.md`).

## 1. Skill & Script Inti Alur `SUITE` (`skills/viral-video-clipper-suite`)

| Tahap | Skill / Script yang Dipakai | Peran |
| :--- | :--- | :--- |
| Launcher | `skills/clipper/SKILL.md` | Pemasang & entry point `/clipper` lintas workspace. |
| Orkestrasi | `SUITE/SKILL.md` + `SUITE/references/*` | Alur utama 9:16, aturan visual (`anti-ai-slop-playbook.md`), audio/subtitle (`audio-subtitle-specs.md`), engine (`clipper-engines.md`), indeks (`skills-catalog.md`). |
| Ingest | `youtube-clipper` (konsep) + `yt-dlp` (CLI) | Ambil metadata, subtitle awal, dan unduh segmen 1080p (`--download-sections`). |
| Framing, Cut, Crop, Audio QC | `skills/ffmpeg-skill/scripts/` (`look.py`, `cut.py`, `crop.py`, `fit.py`, `loudness.py`, `check.py`) | Inspeksi frame, potong, reframe 9:16, normalisasi loudness, validasi platform (`--platform reels`). |
| Transkrip & Subtitle | `SUITE/scripts/transcribe_clip.py` | Transkripsi lokal per kata via `faster-whisper` + FFmpeg PCM pipe (hindari bug PyAV Windows). |
| B-Roll Asli | `SUITE/scripts/fetch_broll_thumb.py` + `find-broll` | Unduh thumbnail/metadata YouTube asli & konversi base64 (`broll_data.js`) agar bebas *canvas taint*. |
| Render Overlay/Cover | `skills/talking-head-b-roll/scripts/render.mjs` + `templates/b-roll.html` | Render HTML Canvas + `Rough.js` via Playwright → FFmpeg; validasi `--check` & `--stills`. |
| Kompresi & Ekspor | `SUITE/scripts/compress_reels.ps1` | Encode H.264 High `bt709` `+faststart` untuk mobile + panggil `ffmpeg-skill/scripts/check.py`. |

## 2. Dependensi Eksternal (Windows / PowerShell)

- **FFmpeg + FFprobe** (mis. WinGet `Gyan.FFmpeg`): wajib untuk semua tahap video/audio, PCM pipe `transcribe_clip.py`, `render.mjs`, dan `compress_reels.ps1`.
- **Python 3.10+ (`.venv\Scripts\python.exe`)**: `faster-whisper`, `yt-dlp`, `numpy`, `pysrt`, `pyyaml`.
- **Node.js ≥ 18 (`package.json`)**: `playwright-core` (`^1.66.0`), `roughjs` (`^4.6.6`), serta browser Chrome/Chromium lokal.

## 3. Skill Opsional (Di Luar Alur Inti `SUITE`)

- **5 Engine Clipper Eksternal** (`shorts`, `clipsai`, `youtube-shorts-generator`, `openshorts`, `moneyprinterturbo-video`): dokumentasi menunjuk `engines/`, tetapi folder `engines/` **tidak ada** di repo ini (setup opsional terpisah).
- **Alternatif Motion / Video Engine (39 skill)**: Remotion Suite (14), HyperFrames Suite & blocks (15), Manim/Motion Canvas/JS Canvas/Explainer (10).
- **Gaya, Audio & Finishing Tambahan (19 skill)**: `no-slop-motion`, `motion-doctrine`, `cut-the-curve`, `seam-craft`, `hand-drawn-diagrams`, `motion-art-direction`, `animation-principles`, `animation-basics`, `video-motion-graphics`, `motion-effects`, `reference-to-motion`, `cinematic-camera`, `color-grading`, `color-grading-finishing`, `capcut-edit`, `soundtrack`, `add-sfx`, `openverse-sfx`, `audio-mixing-mastering`.
- **Talking-Head Alternatif / Lainnya (13 skill)**: `chengfeng-*` (7 skill), `video-editing`, `openchatcut`, `super-video-maker`, `tiktok-captions`, `lower-thirds`, `media-use`, `faster-whisper`, `remotion-captions`.
