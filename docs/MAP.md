# Peta Skill & Dependensi (`viral-clipper-skills`)

Repo ini berisi **84 direktori skill** di `skills/` (`viral-video-clipper-suite`, `clipper`, dan 82 sub-skill) yang terdaftar otomatis di `skills/viral-video-clipper-suite/references/skills-index.md` oleh `tools/sync_skills.py`.

## 1. Skill & Script Inti Alur `SUITE` (`skills/viral-video-clipper-suite`)

| Tahap | Skill / Script yang Dipakai | Peran |
| :--- | :--- | :--- |
| Auto-Registry & CI | `tools/sync_skills.py` + `.github/workflows/ci.yml` | Scan frontmatter (`skills/` atau `.agents/skills/`), buat `SUITE/references/skills-index.md`, validasi `--check` (nama, duplikat, deskripsi ≤1024, link relatif, indeks segar), dan tambah skill baru dengan aman (`add`). |
| Launcher | `skills/clipper/SKILL.md` | Pemasang & entry point `/clipper` lintas workspace (konfirmasi sebelum `git`/`npx`/`npm`, installer lokal atau SHA Git dengan cadangan -UpdateCore). |
| Orkestrasi | `SUITE/SKILL.md` + `SUITE/references/*` | Alur utama 9:16, indeks otomatis (`skills-index.md`), aturan visual (`anti-ai-slop-playbook.md`), audio/subtitle (`audio-subtitle-specs.md`), engine opsional (`clipper-engines.md`). |
| Ingest | `youtube-clipper` (konsep) + `yt-dlp` (CLI) | Ambil metadata, subtitle awal, dan unduh segmen 1080p (`--download-sections`). |
| Framing, Cut, Crop, Audio QC | `skills/ffmpeg-skill/scripts/` (`look.py`, `cut.py`, `fit.py --fit crop`, `loudness.py -I -14`, `check.py`) | Inspeksi frame, potong, reframe 9:16, normalisasi loudness, validasi platform (`--platform reels`). |
| Transkrip & Subtitle | `SUITE/scripts/transcribe_clip.py` | Transkripsi lokal per kata via `faster-whisper` + FFmpeg PCM pipe → `transcript.json`, `sub_phrases.json`, `sub_data.js` (`window.SUBS`); gabung token `-`, `.`, `,`, `%`, dan sufiks `nya`. |
| B-Roll Asli | `SUITE/scripts/fetch_broll_thumb.py` + `find-broll` | Tampilkan kandidat (judul/channel/URL), unduh thumbnail nyata (`> 15000` byte, dekode Pillow dan lindungi hasil sebelumnya bila gagal), dan tulis `broll_data.js` (identifier JS aman). |
| Template & Render | `SUITE/templates/subtitled.html` + `SUITE/scripts/render.mjs` | Template 9:16 dengan `sub_data.js`, `broll_data.js`, dan `cover` `tone: 'light' \| 'dark'`; renderer lokal dengan lapisan subtitle di semua frame, validasi `--check` (`window.SUBS` atau `--no-subs`, tabrakan teks B-roll/kartu overlay, `FACE`, batas frame), dan `--stills --face` murni rekaman + kotak `FACE`. |
| Kompresi & Ekspor | `SUITE/scripts/compress_reels.ps1` | Encode H.264 High `bt709` `+faststart` + jalankan `check.py --platform reels` via `.venv` & teruskan exit code kegagalan. |
| Pengujian | `SUITE/tests/` (`test_suite_scripts.py`, `test_sync_skills.py`, `test_render.mjs`) | Unit test Python (`unittest`) serta uji integrasi Windows dan E2E Node (`node --test`) untuk script inti, `sync_skills.py`, dan `render.mjs`. |

## 2. Dependensi Eksternal (Windows / PowerShell)

- **FFmpeg + FFprobe** (mis. WinGet `Gyan.FFmpeg`): wajib untuk semua tahap video/audio, PCM pipe `transcribe_clip.py`, `render.mjs`, dan `compress_reels.ps1`.
- **Python 3.10+ (`.venv\Scripts\python.exe`)**: `faster-whisper`, `yt-dlp`, `numpy`, `pysrt`, Pillow, `pyyaml` (`tools/sync_skills.py` juga punya fallback stdlib tanpa `pyyaml`).
- **Node.js ≥ 18 (`package.json`)**: `playwright-core` (`^1.66.0`), `roughjs` (`^4.6.6`), serta browser Chrome/Chromium lokal.

## 3. Daftar Skill Lengkap

Seluruh skill (inti maupun opsional) terdaftar otomatis di **[skills/viral-video-clipper-suite/references/skills-index.md](../skills/viral-video-clipper-suite/references/skills-index.md)** — termasuk 5 engine clipper opsional (`shorts`, `clipsai`, `youtube-shorts-generator`, `openshorts`, `moneyprinterturbo-video`, lihat `clipper-engines.md`).
