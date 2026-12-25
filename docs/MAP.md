# Peta Skill & Dependensi (`viral-clipper-skills`)

Repo ini berisi **84 direktori skill** di `skills/` (`viral-video-clipper-suite`, `clipper`, dan 82 sub-skill) serta root `SKILL.md` berupa pointer ringkas ke `skills/viral-video-clipper-suite/SKILL.md`.

## 1. Skill & Script Inti Alur `SUITE` (`skills/viral-video-clipper-suite`)

| Tahap | Skill / Script yang Dipakai | Peran |
| :--- | :--- | :--- |
| Launcher | `skills/clipper/SKILL.md` | Pemasang & entry point `/clipper` lintas workspace (minta konfirmasi sebelum `npx`/`npm`, pin ke tag rilis). |
| Orkestrasi | `SUITE/SKILL.md` + `SUITE/references/*` | Alur utama 9:16, aturan visual (`anti-ai-slop-playbook.md`), audio/subtitle (`audio-subtitle-specs.md`), engine opsional (`clipper-engines.md`), indeks (`skills-catalog.md`). |
| Ingest | `youtube-clipper` (konsep) + `yt-dlp` (CLI) | Ambil metadata, subtitle awal, dan unduh segmen 1080p (`--download-sections`). |
| Framing, Cut, Crop, Audio QC | `skills/ffmpeg-skill/scripts/` (`look.py`, `cut.py`, `fit.py --fit crop`, `loudness.py -I -14`, `check.py`) | Inspeksi frame, potong, reframe 9:16, normalisasi loudness, validasi platform (`--platform reels`). |
| Transkrip & Subtitle | `SUITE/scripts/transcribe_clip.py` | Transkripsi lokal per kata via `faster-whisper` + FFmpeg PCM pipe → `transcript.json`, `sub_phrases.json`, `sub_data.js` (`window.SUBS`). |
| B-Roll Asli | `SUITE/scripts/fetch_broll_thumb.py` + `find-broll` | Tampilkan kandidat (judul/channel/URL), unduh thumbnail nyata (`> 15000` byte, anti-stale), dan tulis `broll_data.js` (identifier JS aman). |
| Template & Render | `SUITE/templates/subtitled.html` + `SUITE/scripts/render.mjs` | Template 9:16 yang memuat `sub_data.js` & `broll_data.js`; renderer lokal dengan lapisan subtitle di semua frame + validasi `--check` (`FACE` & batas frame). |
| Kompresi & Ekspor | `SUITE/scripts/compress_reels.ps1` | Encode H.264 High `bt709` `+faststart` + jalankan `check.py --platform reels` via `.venv` & teruskan exit code kegagalan. |
| Unit Test | `SUITE/tests/test_suite_scripts.py` | Pengujian otomatis untuk `transcribe_clip.py` dan `fetch_broll_thumb.py`. |

## 2. Dependensi Eksternal (Windows / PowerShell)

- **FFmpeg + FFprobe** (mis. WinGet `Gyan.FFmpeg`): wajib untuk semua tahap video/audio, PCM pipe `transcribe_clip.py`, `render.mjs`, dan `compress_reels.ps1`.
- **Python 3.10+ (`.venv\Scripts\python.exe`)**: `faster-whisper`, `yt-dlp`, `numpy`, `pysrt`, `pyyaml`.
- **Node.js ≥ 18 (`package.json`)**: `playwright-core` (`^1.66.0`), `roughjs` (`^4.6.6`), serta browser Chrome/Chromium lokal.

## 3. Skill Opsional (Di Luar Alur Inti `SUITE`)

- **5 Engine Clipper Eksternal** (`shorts`, `clipsai`, `youtube-shorts-generator`, `openshorts`, `moneyprinterturbo-video`): bersifat **opsional** (`engines/` tidak disertakan di repo; lihat `SUITE/references/clipper-engines.md`).
- **Alternatif Motion / Video Engine (39 skill)**: Remotion Suite (14), HyperFrames Suite & blocks (15), Manim/Motion Canvas/JS Canvas/Explainer (10).
- **Gaya, Audio & Finishing Tambahan (19 skill)**: `no-slop-motion`, `motion-doctrine`, `cut-the-curve`, `seam-craft`, `hand-drawn-diagrams`, `motion-art-direction`, `animation-principles`, `animation-basics`, `video-motion-graphics`, `motion-effects`, `reference-to-motion`, `cinematic-camera`, `color-grading`, `color-grading-finishing`, `capcut-edit`, `soundtrack`, `add-sfx`, `openverse-sfx`, `audio-mixing-mastering`.
- **Talking-Head Alternatif / Lainnya (13 skill)**: `chengfeng-*` (7 skill), `video-editing`, `openchatcut`, `super-video-maker`, `tiktok-captions`, `lower-thirds`, `media-use`, `faster-whisper`, `remotion-captions`.
