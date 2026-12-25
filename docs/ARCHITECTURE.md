# Arsitektur Alur Data (`viral-video-clipper-suite`)

## 1. Alur Pipeline End-to-End (Hasil Akhir v1.0.0)

```text
YouTube / Lokal
  │  (yt-dlp --download-sections)
  ▼
raw_clip.mp4
  │  (ffmpeg-skill: look.py -> cut.py -> fit.py --aspect 9:16 --fit crop -> loudness.py -I -14 -> 30fps)
  ▼
talk_30fps.mp4 ──────────────────────┬──────────────────────────┐
  │                                  │                          │
  │ (SUITE/scripts/transcribe_clip.py) │ (fetch_broll_thumb.py) │ (ffmpeg sidechaincompress
  ▼                                  ▼                          │  + bgm.wav + sfx.wav)
transcript.json                assets/<key>.jpg                 ▼
sub_phrases.json               assets/broll_meta.json [MANUAL] talk_mixed.mp4
sub_data.js (window.SUBS)      assets/broll_data.js             │
  │                                  │                          │
  └──────────────────┬───────────────┴──────────────────────────┘
                     ▼
        page.html (dari SUITE/templates/subtitled.html)
                     │  (SUITE/scripts/render.mjs --check -> --stills -> render)
                     ▼
             film_master.mp4
                     │  (SUITE/scripts/compress_reels.ps1)
                     ▼
             film_reels.mp4 ──► ffmpeg-skill/scripts/check.py --platform reels
```

## 2. Inventaris File Perantara

| File Perantara | Pembuat | Pembaca di Repo | Format | Status |
| :--- | :--- | :--- | :--- | :--- |
| `raw_clip.mp4` | `yt-dlp` / sumber lokal | `ffmpeg-skill` (`look.py`, `cut.py`, `fit.py`) | MP4 (H.264/VP9 + AAC) | Terhubung |
| `look` contact sheet (`.png`) | `ffmpeg-skill/scripts/look.py` | Manusia / AI agent (inspeksi visual) | PNG | Manual |
| `talk_30fps.mp4` | `ffmpeg-skill` (`fit.py --fit crop`, `loudness.py -I -14`) + 30fps | `transcribe_clip.py`, FFmpeg audio mix | MP4 (1080×1920, 30fps) | Terhubung |
| `transcript.json` | `SUITE/scripts/transcribe_clip.py` | `SUITE/scripts/render.mjs --check` | JSON (`duration`, `fps`, `engine`, `words[]`) | Terhubung |
| `sub_phrases.json` | `SUITE/scripts/transcribe_clip.py` | Referensi inspeksi / edit manual frasa | JSON array `{start, end, words[]}` | Opsional (manual) |
| `sub_data.js` | `SUITE/scripts/transcribe_clip.py` | `SUITE/templates/subtitled.html` (`window.SUBS`) | JS (`window.SUBS = [...]`) | **Terhubung** |
| `assets/<key>.jpg` | `SUITE/scripts/fetch_broll_thumb.py` | `fetch_broll_thumb.py` (encode base64, atomik via `.tmp`) | JPEG (`> 15000` byte) | Internal |
| `assets/broll_meta.json` | `SUITE/scripts/fetch_broll_thumb.py` | **TIDAK ADA PEMBACA OTOMATIS** (referensi kredit/judul/URL/views) | JSON dict per `key` | Manual (kredit) |
| `assets/broll_data.js` | `SUITE/scripts/fetch_broll_thumb.py` | `SUITE/templates/subtitled.html` (`<script src>`) | JS (`window.BROLL_<KEY> = "data:..."`) | **Terhubung** |
| `bgm.wav`, `sfx.wav` | `soundtrack` / `openverse-sfx` / lokal | FFmpeg `sidechaincompress` mix | WAV stereo | Opsional |
| `talk_mixed.mp4` | FFmpeg mix (`audio-subtitle-specs.md`) | `page.html` (`window.VIDEO`) & `SUITE/scripts/render.mjs` | MP4 (1080×1920, AAC) | Terhubung |
| `page.html` | Dibuat dari `SUITE/templates/subtitled.html` | `SUITE/scripts/render.mjs` (Playwright `file://`) | HTML + Canvas 2D + `Rough.js` | **Terhubung** |
| `film_master.mp4` | `SUITE/scripts/render.mjs` | `SUITE/scripts/compress_reels.ps1` | MP4 (CRF 18 + audio copy) | Terhubung |
| `film_reels.mp4` | `SUITE/scripts/compress_reels.ps1` | `ffmpeg-skill/scripts/check.py` (`.venv`) & `look.py` | MP4 (H.264 High, `bt709`, `+faststart`) | Output akhir |
