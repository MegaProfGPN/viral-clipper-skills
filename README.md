# Viral Clipper Skills Bundle (All-in-One)

Bundle terpadu berisi **84 AI Agent Skills** (`viral-video-clipper-suite`, launcher `clipper`, dan 82 sub-skill) untuk produksi **video clipper short-form 9:16 (TikTok, Instagram Reels, YouTube Shorts)** di Windows/PowerShell — lengkap dengan subtitle word-synced (`faster-whisper` + `sub_data.js`), B-roll asli, template HTML Canvas + `Rough.js`, renderer dengan validasi `--check` (`SUITE/scripts/render.mjs`), backsound & SFX *auto-ducking*, *color grading*, hingga integrasi CapCut.

---

## Struktur Bundle

- **`skills/viral-video-clipper-suite/`** — **Master Skill 1 Rangkap** yang menyatukan alur produksi 9:16 + indeks 82 sub-skill + panduan 5 engine clipper opsional (`claude-shorts`, `clipsai`, `AI-Youtube-Shorts-Generator`, `openshorts`, `MoneyPrinterTurbo`), dilengkapi:
  - `scripts/transcribe_clip.py` (transkripsi per kata via FFmpeg PCM pipe → `transcript.json`, `sub_phrases.json`, `sub_data.js`)
  - `scripts/fetch_broll_thumb.py` (pilih kandidat thumbnail/URL nyata + identifier JS aman → `broll_data.js`, `broll_meta.json`)
  - `scripts/render.mjs` (salinan lokal dengan lapisan subtitle di semua frame & validasi `--check` terhadap `FACE` dan batas frame)
  - `scripts/compress_reels.ps1` (kompresi H.264 High `bt709` + validasi `check.py --platform reels` via `.venv`)
  - `templates/subtitled.html` (template 9:16 siap pakai yang memuat `sub_data.js` & `assets/broll_data.js`)
  - `tests/test_suite_scripts.py` (unit test untuk script inti)
  - `references/` (`anti-ai-slop-playbook.md`, `audio-subtitle-specs.md`, `clipper-engines.md`, `skills-catalog.md`)
- **`skills/clipper/`** — Launcher `/clipper` untuk memasang & menjalankan suite di workspace baru.
- **`skills/*/`** — 82 sub-skill pendukung (FFmpeg, `faster-whisper`, `talking-head-b-roll`, `find-broll`, `no-slop-motion`, `motion-doctrine`, `cut-the-curve`, `seam-craft`, `hand-drawn-diagrams`, `soundtrack`, `add-sfx`, `openverse-sfx`, `audio-mixing-mastering`, `color-grading`, `capcut-edit`, Remotion Suite, HyperFrames Suite, Manim, Motion Canvas, dll).
- **`docs/`** — [MAP.md](./docs/MAP.md), [ARCHITECTURE.md](./docs/ARCHITECTURE.md), dan [ROADMAP.md](./docs/ROADMAP.md).

---

## Cara Install di Proyek Baru

### Opsi 1: Via `skills` CLI (Pin ke Tag Rilis)
```powershell
npx skills add MegaProfGPN/viral-clipper-skills#v1.0.0 -s '*' -a antigravity --copy
```
*(Untuk memasang hanya master skill-nya: ganti `-s '*'` menjadi `-s viral-video-clipper-suite`.)*

### Opsi 2: Clone Manual ke `.agents/skills`
```powershell
git clone --branch v1.0.0 --depth 1 https://github.com/MegaProfGPN/viral-clipper-skills.git .tmp-clipper-skills
Copy-Item -Recurse -Force .tmp-clipper-skills\skills\* .agents\skills\
Remove-Item -Recurse -Force .tmp-clipper-skills
```

---

## Prasyarat Lokal (Windows / PowerShell)

```powershell
# 1. FFmpeg full build (dengan libass)
winget install --id Gyan.FFmpeg -e

# 2. Node dependencies (untuk HTML Canvas + Rough.js renderer)
npm install

# 3. Python .venv untuk faster-whisper & yt-dlp
uv venv .venv --python 3.13
uv pip install --python .venv\Scripts\python.exe faster-whisper yt-dlp pysrt pyyaml
```
