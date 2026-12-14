# Viral Clipper Skills Bundle (All-in-One)

Bundle terpadu berisi **83 AI Agent Skills** untuk produksi **video clipper short-form (TikTok, Instagram Reels, YouTube Shorts)** yang terasa seperti editan editor manusia (*Anti-AI-Slop*), lengkap dengan subtitle 0 ms (`faster-whisper`), B-roll asli, grafik animasi (`Rough.js`, `Remotion`, `HyperFrames`, `Manim`, `Motion Canvas`), backsound & SFX *auto-ducking*, *color grading*, hingga integrasi CapCut.

---

## Struktur Bundle

- **`skills/viral-video-clipper-suite/`** — **Master Skill 1 Rangkap** yang menyatukan seluruh alur 9 tahap produksi + 82 sub-skill + routing 5 engine clipper (`claude-shorts`, `clipsai`, `AI-Youtube-Shorts-Generator`, `openshorts`, `MoneyPrinterTurbo`), dilengkapi:
  - `references/skills-catalog.md` (indeks lengkap 82/82 sub-skill)
  - `references/clipper-engines.md` (panduan routing 5 engine clipper)
  - `references/anti-ai-slop-playbook.md` (aturan visual & ritme Anti-AI-Slop)
  - `references/audio-subtitle-specs.md` (spesifikasi `faster-whisper` 0 ms, `-14 LUFS`, kompresi Reels)
  - `scripts/transcribe_clip.py`, `scripts/fetch_broll_thumb.py`, `scripts/compress_reels.ps1`
- **`skills/*/`** — Seluruh 82 sub-skill pendukung (FFmpeg, `faster-whisper`, `talking-head-b-roll`, `find-broll`, `no-slop-motion`, `motion-doctrine`, `cut-the-curve`, `seam-craft`, `hand-drawn-diagrams`, `soundtrack`, `add-sfx`, `openverse-sfx`, `audio-mixing-mastering`, `color-grading`, `capcut-edit`, Remotion Suite, HyperFrames Suite, Manim, Motion Canvas, `shorts`, `clipsai`, `youtube-shorts-generator`, `openshorts`, `moneyprinterturbo-video`, dll).

---

## Cara Install di Proyek Baru

### Opsi 1: Langsung via `skills` CLI (Rekomendasi)
```bash
npx -y skills add MegaProfGPN/viral-clipper-skills -s '*' -a antigravity -y --copy
```
*(Untuk memasang hanya master skill-nya: ganti `-s '*'` menjadi `-s viral-video-clipper-suite`).*

### Opsi 2: Clone Manual ke `.agents/skills`
```bash
git clone https://github.com/MegaProfGPN/viral-clipper-skills.git
# Lalu salin isi folder skills/ ke .agents/skills/ di proyek kamu
```

---

## Prasyarat Lokal (Windows)

```powershell
# 1. FFmpeg full build (dengan libass)
winget install --id Gyan.FFmpeg -e

# 2. Node dependencies (untuk HTML Canvas + Rough.js renderer)
npm install

# 3. Python .venv untuk faster-whisper 0ms & yt-dlp
uv venv .venv --python 3.13
uv pip install --python .venv\Scripts\python.exe faster-whisper yt-dlp pysrt pyyaml
```
