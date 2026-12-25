# Viral Clipper Skills Bundle (All-in-One)

Bundle terpadu berisi **84 AI Agent Skills** (`viral-video-clipper-suite`, launcher `clipper`, dan 82 sub-skill) untuk produksi **video clipper short-form 9:16 (TikTok, Instagram Reels, YouTube Shorts)** di Windows/PowerShell — lengkap dengan subtitle word-synced (`faster-whisper` + `sub_data.js`), B-roll asli, template HTML Canvas + `Rough.js`, renderer dengan validasi `--check` (`SUITE/scripts/render.mjs`), backsound & SFX *auto-ducking*, *color grading*, hingga integrasi CapCut.

---

## Struktur Bundle

- **`tools/sync_skills.py`** — Penemuan, validasi (`--check`), indeks otomatis (`SUITE/references/skills-index.md`), dan penambahan skill baru yang aman (`add <folder-atau-url>`).
- **`skills/viral-video-clipper-suite/`** — **Master Skill 1 Rangkap** yang merujuk indeks otomatis `references/skills-index.md`, dilengkapi:
  - `scripts/transcribe_clip.py` (transkripsi per kata via FFmpeg PCM pipe → `transcript.json`, `sub_phrases.json`, `sub_data.js`)
  - `scripts/fetch_broll_thumb.py` (pilih kandidat thumbnail/URL nyata + identifier JS aman + anti-stale → `broll_data.js`, `broll_meta.json`)
  - `scripts/render.mjs` (salinan lokal dengan lapisan subtitle di semua frame, validasi `--check` terhadap `window.SUBS`, tabrakan subtitle vs teks B-roll / kartu overlay, `FACE`, dan batas frame; opsi `--no-subs`; `--stills --face` khusus rekaman + kotak `FACE`)
  - `scripts/compress_reels.ps1` (kompresi H.264 High `bt709` + validasi `check.py --platform reels` via `.venv`)
  - `templates/subtitled.html` (template 9:16 siap pakai yang memuat `sub_data.js`, `assets/broll_data.js`, dan `tone: 'light' | 'dark'` pada scene `cover`)
  - `tests/` (`test_suite_scripts.py`, `test_sync_skills.py`, `test_render.mjs`)
  - `references/` (`skills-index.md`, `anti-ai-slop-playbook.md`, `audio-subtitle-specs.md`, `clipper-engines.md`, `skills-catalog.md`)
- **`skills/clipper/`** — Launcher `/clipper` untuk memasang & menjalankan suite di workspace baru.
- **`skills/*/`** — 82 sub-skill pendukung (terdaftar otomatis di `skills/viral-video-clipper-suite/references/skills-index.md`).
- **`docs/`** — [MAP.md](./docs/MAP.md), [ARCHITECTURE.md](./docs/ARCHITECTURE.md), dan [ROADMAP.md](./docs/ROADMAP.md).
- **`.github/workflows/ci.yml`** — GitHub Actions yang menjalankan `tools/sync_skills.py --check` dan seluruh unit test Python.

---

## Cara Install di Proyek Baru

Minta konfirmasi pengguna terlebih dahulu sebelum menjalankan perintah instalasi (`git` / `npx` / `npm`).

### Opsi 1: Clone Branch `main` ke `.agents/skills` (Rekomendasi)
```powershell
git clone --branch main --depth 1 https://github.com/MegaProfGPN/viral-clipper-skills.git .tmp-clipper-skills
New-Item -ItemType Directory -Force -Path .agents\skills | Out-Null
Copy-Item -Recurse -Force .tmp-clipper-skills\skills\* .agents\skills\
Remove-Item -Recurse -Force .tmp-clipper-skills
```

### Opsi 2: Via `skills` CLI
```powershell
npx skills add MegaProfGPN/viral-clipper-skills -s '*' -a antigravity --copy
```
*(Untuk memasang hanya master skill-nya: ganti `-s '*'` menjadi `-s viral-video-clipper-suite`.)*

---

## Tambah Skill Baru & Sinkronisasi

```powershell
# Tambah skill dari folder lokal atau URL GitHub (tampilkan isi + script, minta konfirmasi, catat di skills-lock.json, auto-sync)
python tools/sync_skills.py add <folder-atau-url>

# Perbarui indeks otomatis SUITE/references/skills-index.md
python tools/sync_skills.py

# Validasi nama folder vs frontmatter, duplikat, deskripsi <= 1024 karakter, link relatif, dan kesegaran indeks
python tools/sync_skills.py --check
```

Jika `grill-me` tersedia, gunakan terlebih dahulu untuk mewawancarai pengguna mengenai tujuan, pemicu, dan dependensi skill baru sebelum menjalankan `add`.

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
