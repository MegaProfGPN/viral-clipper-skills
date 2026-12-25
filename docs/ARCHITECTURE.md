# Arsitektur Alur Data (`viral-video-clipper-suite`)

## 1. Alur Pipeline End-to-End

```text
YouTube / Lokal
  │  (yt-dlp --download-sections)
  ▼
raw_clip.mp4
  │  (ffmpeg-skill: look.py -> cut.py -> fit.py --aspect 9:16 --fit crop -> loudness.py -I -14 -> 30fps)
  ▼
talk_30fps.mp4 ────────────────────────┬──────────────────────────┐
  │                                    │                          │
  │ (SUITE/scripts/transcribe_clip.py) │ (fetch_broll_thumb.py)   │ (ffmpeg sidechaincompress
  ▼                                    ▼                          │  + bgm.wav + sfx.wav)
transcript.json                  assets/<key>.jpg                 ▼
sub_phrases.json                 assets/broll_meta.json [MANUAL] talk_mixed.mp4
sub_data.js (window.SUBS)        assets/broll_data.js             │
  │                                    │                          │
  └──────────────────┬─────────────────┴──────────────────────────┘
                     ▼
        page.html (dari SUITE/templates/subtitled.html)
                     │  (SUITE/scripts/render.mjs --check -> --stills -> render)
                     ▼
             film_master.mp4
                     │  (SUITE/scripts/compress_reels.ps1)
                     ▼
             film_reels.mp4 ──► ffmpeg-skill/scripts/check.py --platform reels
```

## 2. Detail Teknis Script & Tool

- **`tools/sync_skills.py`**: Memindai frontmatter (`name`, `description`) dari `skills/` atau `.agents/skills/` (memakai PyYAML jika ada, fallback parser stdlib jika tidak), mendukung UTF-8 BOM, dan menghasilkan `SUITE/references/skills-index.md`. Mode `--check` gagal jika nama beda folder, duplikat, deskripsi kosong / `> 1024` karakter, ada link relatif rusak, atau indeks usang. Mode `add <folder-atau-url>` menampilkan daftar file dan script, meminta konfirmasi, menolak menimpa skill yang ada, menyalin ke `skills/`, memperbarui `skills-lock.json`, lalu menyinkronkan indeks. Validasi yang gagal membatalkan penambahan. Jika penulisan indeks gagal, alat memulihkan lockfile dan melepas kandidat. Installer menyertakan alat di .agents/tools/sync_skills.py.
- **`SUITE/scripts/transcribe_clip.py`**: Menjalankan `faster-whisper` melalui FFmpeg PCM pipe (menghindari bug PyAV di Windows) dan menghasilkan `transcript.json`, `sub_phrases.json`, serta `sub_data.js` (`window.SUBS`). Menyelaraskan awal PCM dengan frame pertama video. Menjaga angka negatif tetap terpisah dan membandingkan jeda dalam milidetik. Menggabungkan token lanjutan berulang (`-`, `.`, `,`, `%`, `nya`) dan menyambung jeda antarfrasa hanya jika `<= --max-gap` (default `0.7` detik), selain itu berakhir di `word_end + 0.2`.
- **`SUITE/scripts/fetch_broll_thumb.py`**: Menampilkan daftar kandidat (judul, channel, URL), mendukung pemilihan (`key#idx`, `--pick`, `--interactive`), menyanitasi key ke identifier JS aman (`BROLL_<KEY>`), dan menolak bentrok nama. Pillow memeriksa dan mendekode JPEG, PNG, dan WebP berukuran di atas 15.000 byte sebelum publikasi. Penanda .broll-failed dibuat sebelum ekstraksi dan dihapus setelah publikasi berhasil. Jika pemulihan gagal, cadangan yang diperlukan tetap tersedia di .broll-recovery-*/previous. Diagnostik ditulis ke stderr termasuk pada Python 3.10.
- **`SUITE/templates/subtitled.html`**: Template HTML Canvas 2D 9:16 yang memuat `sub_data.js` dan `assets/broll_data.js` secara opsional, serta mendukung `tone: 'light' | 'dark'` pada scene `cover`. Template ini **tidak** memuat `Rough.js` secara bawaan; `roughjs` tetap tersedia di `package.json` bila ingin menambah gambar bergaya goresan tangan sendiri.
- **`SUITE/scripts/render.mjs`**: Salinan lokal di `SUITE/scripts/` yang merender lapisan subtitle (`window.drawSubtitles`) di semua frame memakai clock `frame / FPS` (tanpa `VISUAL_LEAD_FRAMES`). Mode `--check` memeriksa `window.SUBS` (kecuali `--no-subs`), tabrakan subtitle dengan teks B-roll atau kartu overlay (`cover` diizinkan), area `FACE`, dan batas frame; `--stills --face` hanya menampilkan rekaman dan kotak FACE. Renderer menolak scene tidak valid, subtitle wajib tanpa frame terlihat, dan selisih durasi lebih dari satu frame. Opsi --no-subs hanya menonaktifkan subtitle. Ekspor langsung tetap memeriksa B-roll. Setiap frasa wajib terlihat pada setidaknya satu frame, termasuk saat batas dua frasa berimpit.
- **`SUITE/scripts/compress_reels.ps1`**: Melakukan encode H.264 High `yuv420p` `bt709` `+faststart` dan mengutamakan CLIPPER_PYTHON lalu Python di .venv saat menjalankan `ffmpeg-skill/scripts/check.py --platform reels`, lalu meneruskan exit code kegagalannya. Validator wajib tersedia sebelum encode kecuali ada -SkipCheck. Piksel SDR dikonversi ke BT.709 dan tag video disamakan. Matriks BT.2020 yang tidak lengkap ditolak sebelum asumsi warna diterapkan.
- **`.github/workflows/ci.yml`**: Menjalankan `python tools/sync_skills.py --check` dan `python -m unittest discover -s skills/viral-video-clipper-suite/tests -p "test_*.py" -v` serta tes renderer dan integrasi di Windows pada setiap push/PR ke `main` dan `fix/**`.
- **`SUITE/tests/`**: Berisi `test_suite_scripts.py`, `test_sync_skills.py` (Python `unittest`), dan `test_render.mjs` (Node `node --test`).

## 3. Inventaris File Perantara

| File Perantara | Pembuat | Pembaca di Repo | Format | Status |
| :--- | :--- | :--- | :--- | :--- |
| `raw_clip.mp4` | `yt-dlp` / sumber lokal | `ffmpeg-skill` (`look.py`, `cut.py`, `fit.py`) | MP4 (H.264/VP9 + AAC) | Terhubung |
| `look` contact sheet (`.png`) | `ffmpeg-skill/scripts/look.py` | Manusia / AI agent (inspeksi visual) | PNG | Manual |
| `talk_30fps.mp4` | `ffmpeg-skill` (`fit.py --fit crop`, `loudness.py -I -14`) + 30fps | `transcribe_clip.py`, FFmpeg audio mix | MP4 (1080×1920, 30fps) | Terhubung |
| `transcript.json` | `SUITE/scripts/transcribe_clip.py` | `SUITE/scripts/render.mjs --check` | JSON (`duration`, `fps`, `engine`, `words[]`) | Terhubung |
| `sub_phrases.json` | `SUITE/scripts/transcribe_clip.py` | Referensi inspeksi / edit manual frasa | JSON array `{start, end, words[]}` | Opsional (manual) |
| `sub_data.js` | `SUITE/scripts/transcribe_clip.py` | `SUITE/templates/subtitled.html` (`window.SUBS`) | JS (`window.SUBS = [...]`) | **Terhubung** |
| `assets/<key>.jpg` | `SUITE/scripts/fetch_broll_thumb.py` | `fetch_broll_thumb.py` (encode base64, atomik via `.tmp`) | JPEG (`> 15000` byte) | Internal |
| `assets/broll_meta.json` | `SUITE/scripts/fetch_broll_thumb.py` | Referensi kredit/judul/URL/views (manual) | JSON dict per `key` | Manual (kredit) |
| `assets/broll_data.js` | `SUITE/scripts/fetch_broll_thumb.py` | `SUITE/templates/subtitled.html` (`<script src>`) | JS (`window.BROLL_<KEY> = "data:..."`) | **Terhubung** |
| `bgm.wav`, `sfx.wav` | `soundtrack` / `openverse-sfx` / lokal | FFmpeg `sidechaincompress` mix | WAV stereo | Opsional |
| `talk_mixed.mp4` | FFmpeg mix (`audio-subtitle-specs.md`) | `page.html` (`window.VIDEO`) & `SUITE/scripts/render.mjs` | MP4 (1080×1920, AAC) | Terhubung |
| `page.html` | Dibuat dari `SUITE/templates/subtitled.html` | `SUITE/scripts/render.mjs` (Playwright `file://`) | HTML + Canvas 2D | **Terhubung** |
| `film_master.mp4` | `SUITE/scripts/render.mjs` | `SUITE/scripts/compress_reels.ps1` | MP4 (CRF 18 + audio copy) | Terhubung |
| `film_reels.mp4` | `SUITE/scripts/compress_reels.ps1` | `ffmpeg-skill/scripts/check.py` (`.venv`) & `look.py` | MP4 (H.264 High, `bt709`, `+faststart`) | Output akhir |
