# Arsitektur Alur Data (`viral-video-clipper-suite`)

## 1. Alur Pipeline End-to-End (Saat Ini)

```text
YouTube / Lokal
  │  (yt-dlp --download-sections)
  ▼
raw_clip.mp4
  │  (ffmpeg-skill: look.py -> cut.py -> crop.py/fit.py -> loudness.py -> 30fps)
  ▼
talk_30fps.mp4 ──────────────────────┬──────────────────────────┐
  │                                  │                          │
  │ (transcribe_clip.py)             │ (fetch_broll_thumb.py)   │ (ffmpeg sidechaincompress
  ▼                                  ▼                          │  + bgm.wav + sfx.wav)
transcript.json                assets/<key>.jpg                 ▼
sub_phrases.json [NO READER]   assets/broll_meta.json [NO RDR] talk_mixed.mp4
                               assets/broll_data.js             │
                                      │                         │
                                      └──────────┬──────────────┘
                                                 ▼
                                         page.html (manual)
                                                 │  (talking-head-b-roll/scripts/render.mjs)
                                                 ▼
                                         film_master.mp4
                                                 │  (SUITE/scripts/compress_reels.ps1)
                                                 ▼
                                         film_reels.mp4 ──► ffmpeg-skill/scripts/check.py
```

## 2. Inventaris File Perantara

| File Perantara | Pembuat | Pembaca di Repo | Format | Status |
| :--- | :--- | :--- | :--- | :--- |
| `raw_clip.mp4` | `yt-dlp` / sumber lokal | `ffmpeg-skill` (`look.py`, `cut.py`, `fit.py`) | MP4 (H.264/VP9 + AAC) | Terhubung |
| `look` contact sheet (`.png`) | `ffmpeg-skill/scripts/look.py` | Manusia / AI agent (inspeksi visual) | PNG | Manual |
| `talk_30fps.mp4` | `ffmpeg-skill` + FFmpeg 30fps conform | `transcribe_clip.py`, FFmpeg audio mix | MP4 (1080×1920, 30fps) | Terhubung |
| `transcript.json` | `SUITE/scripts/transcribe_clip.py` | `render.mjs --check` (opsional, jika diletakkan di sebelah `page.html`) | JSON (`duration`, `fps`, `engine`, `words[]`) | Terhubung sebagian (path output sering terpisah dari `page.html`) |
| `sub_phrases.json` | `SUITE/scripts/transcribe_clip.py` | **TIDAK ADA PEMBACA OTOMATIS** (disalin manual ke `page.html`) | JSON array `{start, end, words[]}` | **TANPA PEMBACA** |
| `assets/<key>.jpg` | `SUITE/scripts/fetch_broll_thumb.py` | `fetch_broll_thumb.py` sendiri (untuk encode base64) | JPEG | Internal |
| `assets/broll_meta.json` | `SUITE/scripts/fetch_broll_thumb.py` | **TIDAK ADA PEMBACA OTOMATIS** (referensi manual judul/channel/views) | JSON dict per `key` | **TANPA PEMBACA** |
| `assets/broll_data.js` | `SUITE/scripts/fetch_broll_thumb.py` | `page.html` via `<script src>` (belum ada di template upstream) | JS (`window.BROLL_<KEY> = "data:..."`) | Perlu template |
| `bgm.wav`, `sfx.wav` | `soundtrack` / `openverse-sfx` / lokal | FFmpeg `sidechaincompress` mix | WAV stereo | Opsional |
| `talk_mixed.mp4` | FFmpeg mix (`audio-subtitle-specs.md`) | `page.html` (`window.VIDEO`) & `render.mjs` | MP4 (1080×1920, AAC) | Terhubung |
| `page.html` | Dibuat dari `talking-head-b-roll/templates/b-roll.html` | `render.mjs` (Playwright `file://`) | HTML + Canvas 2D + `Rough.js` | Belum terhubung ke `sub_data.js` |
| `film_master.mp4` | `render.mjs` | `SUITE/scripts/compress_reels.ps1` | MP4 (CRF tinggi + audio copy) | Terhubung |
| `film_reels.mp4` | `SUITE/scripts/compress_reels.ps1` | `ffmpeg-skill/scripts/check.py` & `look.py` | MP4 (H.264 High, `bt709`, `+faststart`) | Output akhir |

## 3. Celah Arsitektur Utama

1. **Subtitle terputus:** `transcribe_clip.py` hanya menghasilkan `sub_phrases.json` tanpa `sub_data.js` (`window.SUBS`) dan tanpa template HTML yang memuatnya.
2. **Konflik `render.mjs` vs Subtitle:** `talking-head-b-roll/scripts/render.mjs` melewati pemanggilan `window.draw(f)` pada rentang *speaker-only*, sehingga dokumentasi saat ini memaksa trik `window.SCENES` palsu yang merusak validasi `--check`.
3. **Urutan mix vs render:** Di `SUITE/SKILL.md`, mixing audio dilakukan sebelum render (`talk_mixed.mp4`), tetapi urutan langkah & flag `ffmpeg-skill` (`loudness.py --target`, `fit.py` tanpa `--fit crop`) tidak cocok dengan `--help` script sebenarnya.
