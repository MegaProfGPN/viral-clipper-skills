# Arsitektur, Peta Komponen & Alur Data (`viral-clipper-skills`)

Dokumen ini menjadi rujukan tunggal arsitektur bundler, peta komponen inti, dependensi, jalur repositori vs instalasi Antigravity, validasi, serta mekanisme backup dan pemulihan.

Daftar lengkap seluruh skill (inti maupun opsional) tidak diduplikasi di sini; sumber tunggalnya adalah **[skills/viral-video-clipper-suite/references/skills-index.md](../skills/viral-video-clipper-suite/references/skills-index.md)** yang dihasilkan otomatis oleh `tools/sync_skills.py`. Untuk panduan 5 engine clipper opsional (`shorts`, `clipsai`, `youtube-shorts-generator`, `openshorts`, `moneyprinterturbo-video`), lihat **[clipper-engines.md](../skills/viral-video-clipper-suite/references/clipper-engines.md)**. Untuk atribusi sumber dan lisensi, lihat **[docs/CREDITS.md](./CREDITS.md)**.

---

## 1. Peta Komponen Inti dan Dependensi

### 1.1 Komponen Inti Alur `SUITE` (`skills/viral-video-clipper-suite`)

| Tahap | Komponen / Script | Peran |
| :--- | :--- | :--- |
| Auto-Registry & Dokumentasi | `tools/sync_skills.py` + `.github/workflows/ci.yml` | Memindai frontmatter skill tingkat atas (`skills/` atau `.agents/skills/`), menghasilkan `SUITE/references/skills-index.md` dan bagian otomatis `docs/CREDITS.md` (di checkout repo), memvalidasi `--check`, serta menambah skill baru secara aman (`add`). |
| Launcher & Installer | `skills/clipper/SKILL.md` + `skills/clipper/scripts/install.ps1` | Entry point `/clipper` lintas workspace serta installer lokal (`-SourceSkills`) maupun Git (`-Revision <40-char SHA>`) dengan perlindungan sub-skill dan backup `-UpdateCore`. |
| Orkestrasi | `SUITE/SKILL.md` + `SUITE/references/*` | Alur utama 9:16 Zero-Scan, indeks otomatis (`skills-index.md`), aturan visual (`anti-ai-slop-playbook.md`), audio/subtitle (`audio-subtitle-specs.md`), dan engine opsional (`clipper-engines.md`). |
| Ingest | `youtube-clipper` (konsep) + `yt-dlp` (CLI) | Mengambil metadata, subtitle awal, dan mengunduh segmen 1080p (`--download-sections`). |
| Framing, Cut, Crop, Audio QC | `skills/ffmpeg-skill/scripts/` (`look.py`, `cut.py`, `fit.py`, `loudness.py`, `check.py`) | Inspeksi contact sheet, pemotongan presisi, reframe 9:16 (`--aspect 9:16 --fit crop`), normalisasi loudness (`-I -14`), dan validasi platform (`--platform reels`). |
| Transkrip & Subtitle | `SUITE/scripts/transcribe_clip.py` | Transkripsi lokal per kata via `faster-whisper` + FFmpeg PCM pipe → `transcript.json`, `sub_phrases.json`, dan `sub_data.js` (`window.SUBS`) secara atomik. |
| B-Roll Asli | `SUITE/scripts/fetch_broll_thumb.py` + `find-broll` | Menampilkan kandidat (judul/channel/URL), mode pratinjau (`--preview`), mengunduh thumbnail nyata (`> 15000` byte, dekode Pillow), dan menulis `assets/broll_meta.json` + `assets/broll_data.js`. |
| Template & Render | `SUITE/templates/subtitled.html` + `SUITE/scripts/render.mjs` | Template Canvas 2D 9:16 (`sub_data.js`, `broll_data.js`, `cover` `tone: 'light' \| 'dark'`) dan renderer Playwright lokal dengan lapisan subtitle di semua frame serta preflight QC (`--check`, `--stills`, `--sheet`). |
| Kompresi & Ekspor | `SUITE/scripts/compress_reels.ps1` | Encode H.264 High `yuv420p` `bt709` `+faststart` serta validasi wajib via `ffmpeg-skill/scripts/check.py --platform reels` (kecuali `-SkipCheck`). |
| Pengujian | `SUITE/tests/` (`test_suite_scripts.py`, `test_sync_skills.py`, `test_render.mjs`, `integration.py`) | Unit test Python (`unittest`), uji E2E renderer Node (`node --test`), dan uji integrasi offline Windows (termasuk installer PS 5.1 & PS 7). |

### 1.2 Dependensi Eksternal (Windows / PowerShell)

| Dependensi | Status | Kegunaan |
| :--- | :--- | :--- |
| **FFmpeg + FFprobe** (mis. WinGet `Gyan.FFmpeg`) | Wajib | Semua tahap video/audio, PCM pipe `transcribe_clip.py`, `render.mjs`, dan `compress_reels.ps1`. |
| **Python 3.10+** (`.venv\Scripts\python.exe`) | Wajib | Menjalankan `transcribe_clip.py`, `fetch_broll_thumb.py`, `tools/sync_skills.py`, `ffmpeg-skill/scripts/*`, dan unit/integration tests. |
| Paket Python inti (`faster-whisper`, `yt-dlp`, `pysrt`, `numpy`, `Pillow`) | Wajib (pipeline media) | Transkripsi lokal, ingest YouTube, verifikasi/konversi gambar B-roll (`Pillow`). |
| Paket Python `pyyaml` | Direkomendasikan / Wajib untuk CI | Parser YAML frontmatter penuh di `tools/sync_skills.py` (termasuk deskripsi multiline). Tanpa `pyyaml`, parser fallback stdlib aktif untuk frontmatter sederhana. |
| **uv** | Opsional (direkomendasikan) | Membuat `.venv` dan memasang dependensi Python dengan cepat. |
| **Node.js ≥ 18** + `playwright-core` (`^1.66.0`) | Wajib (render HTML) | Menjalankan `SUITE/scripts/render.mjs` dan `npm run test:render`. |
| **Google Chrome / Chromium** | Wajib (render HTML) | Browser headless yang dipakai Playwright untuk menangkap frame Canvas 2D. |
| `roughjs` (`^4.6.6`) | Opsional | Tersedia di `package.json` bila ingin menambah grafis bergaya goresan tangan pada halaman HTML kustom (`templates/subtitled.html` tidak memuatnya secara bawaan). |
| **Git** | Wajib (repo / instalasi Git) | Clone/fetch bundle (`install.ps1 -Revision`), `sync_skills.py add <url>`, dan deteksi file ter-ignore (`git check-ignore`). |
| **PowerShell 5.1 (`powershell.exe`) / PowerShell 7 (`pwsh`)** | Wajib (Windows) | Menjalankan `install.ps1` dan `compress_reels.ps1`. CI Windows menguji keduanya. |

---

## 2. Jalur Repositori vs Instalasi Workspace Antigravity

Prinsip **Zero-Scan** memastikan agent yang terpasang di workspace hanya perlu membaca `skills/clipper/SKILL.md` → `skills/viral-video-clipper-suite/SKILL.md` → `references/skills-index.md`, lalu memuat 1–3 sub-skill relevan. Workspace terpasang **tidak** bergantung pada folder `docs/` milik checkout repositori dan **tidak** mewajibkan `docs/CREDITS.md` maupun `skills-lock.json` repo.

| Peran | Jalur di Checkout Repositori (`viral-clipper-skills`) | Jalur di Workspace Antigravity (setelah `install.ps1`) |
| :--- | :--- | :--- |
| Direktori skill | `skills/<nama>/SKILL.md` | `.agents/skills/<nama>/SKILL.md` |
| Master skill | `skills/viral-video-clipper-suite/SKILL.md` | `.agents/skills/viral-video-clipper-suite/SKILL.md` |
| Indeks otomatis | `skills/viral-video-clipper-suite/references/skills-index.md` | `.agents/skills/viral-video-clipper-suite/references/skills-index.md` |
| Alat sinkronisasi | `tools/sync_skills.py` | `.agents/tools/sync_skills.py` |
| Lockfile default | `<repo-root>/skills-lock.json` | `<workspace-root>/skills-lock.json` (hanya dibuat saat `add`) |
| Dokumen `docs/CREDITS.md` | Diperbarui & dicek otomatis oleh `tools/sync_skills.py` | Tidak dipakai dan tidak diwajibkan |
| Cadangan `-UpdateCore` | Tidak ada (sumber bundle) | `.agents/clipper-backups/<guid>/` |

---

## 3. Alur Pipeline Data End-to-End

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

---

## 4. Detail Teknis Script, Validasi, Backup & Pemulihan

### 4.1 `tools/sync_skills.py` (Indeks, Validasi, Kredit & Onboarding)
- **Penemuan skill**: Hanya memindai direktori tingkat atas `<skills-dir>/<nama>/SKILL.md` (tidak menghitung `SKILL.md` bersarang), mendukung UTF-8 BOM, memakai `PyYAML` jika terpasang dengan fallback stdlib untuk frontmatter sederhana.
- **Perintah utama**:
  - `python tools/sync_skills.py [--skills-dir PATH] [--index-path PATH] [--lock-file PATH] [--credits-path PATH]`: Menulis ulang `skills-index.md` (dan bagian otomatis `docs/CREDITS.md` bila dijalankan dari checkout repo yang memiliki `docs/CREDITS.md` tanpa `--skills-dir` kustom). Saat `skills-index.md` belum ada (bootstrap), hanya tautan ke indeks hasil generator yang ditunda sementara tautan relatif lain tetap divalidasi.
  - `python tools/sync_skills.py --check [...]`: Gagal (tanpa menulis file) jika ada ketidakcocokan nama folder vs frontmatter `name`, duplikasi nama, `description` kosong / `> 1024` karakter, tautan relatif rusak di `SKILL.md`, artefak debug/rahasia (`.env` case-insensitive kecuali `.env.example`/`.sample`/`.template`, `.log`, `.tmp`, `.bak`, `.pytest_cache`, dll.), aset distribusi yang akan tersembunyi oleh `.gitignore`, indeks usang/hilang, atau `docs/CREDITS.md` usang/hilang/penanda rusak (di checkout repo).
  - `python tools/sync_skills.py credits [--check] [--credits-path PATH]`: Memperbarui atau memeriksa khusus bagian otomatis (`<!-- AUTO-GENERATED:CREDITS:START -->` … `<!-- AUTO-GENERATED:CREDITS:END -->`) di `docs/CREDITS.md` dari direktori aktual `skills/`, `skills-lock.json`, dan bukti lisensi lokal tanpa menimpa catatan manual di luar penanda.
  - `python tools/sync_skills.py add <folder-atau-url> [--yes]`: Menampilkan daftar file dan script, meminta konfirmasi, menyaring artefak debug/cache/rahasia, menolak menimpa skill yang sudah ada, memvalidasi tautan relatif dan `.gitignore`, menyalin ke `skills/<nama>/`, memperbarui `skills-lock.json` (sumber lokal dicatat sebagai `local:<nama>` tanpa path absolut), menyinkronkan `skills-index.md`, serta memperbarui `docs/CREDITS.md` (di checkout repo).
- **Pemulihan (`add` rollback)**: Seluruh penulisan (`skills/<nama>/`, `skills-lock.json`, `skills-index.md`, dan `docs/CREDITS.md` bila aktif) dijalankan secara transaksional; jika validasi atau penulisan gagal di tahap mana pun, direktori kandidat, lockfile, indeks, dan kredit dipulihkan ke kondisi sebelumnya.

### 4.2 `skills/clipper/scripts/install.ps1` (Instalasi, Backup & Pemulihan)
- **Parameter**: `-Workspace` (default direktori kerja saat ini), `-SourceSkills` (mode `Local`, default `..\..` relatif terhadap script), `-Revision <40-char SHA>` (mode `Git`), dan `-UpdateCore`.
- **Keamanan & pembersihan**: Mode Git membuat folder sementara unik di direktori temp sistem dan membersihkannya di blok `finally` (aman untuk path 8.3 di PS 5.1 dan tidak pernah menghapus path pengguna). `Copy-CleanSkillTree` menyaring `.env*` pribadi, log, cache, dan direktori vendor (tetap menyalin `.env.example`/`.sample`/`.template`).
- **Perlindungan & backup `-UpdateCore`**: Instalasi default tidak menimpa skill yang sudah terpasang. Dengan `-UpdateCore`, hanya dua skill inti (`clipper`, `viral-video-clipper-suite`) dan `.agents/tools/sync_skills.py` (jika hash berubah) yang diperbarui, setelah salinan lama dicadangkan ke `.agents/clipper-backups/<guid>/`. Konfigurasi pribadi seperti `.env` di tujuan tetap dipertahankan. Untuk memulihkan kustomisasi lokal, salin kembali file yang dibutuhkan dari folder backup tersebut lalu verifikasi dengan `python .agents/tools/sync_skills.py --check`.

### 4.3 `SUITE/scripts/transcribe_clip.py`
- **Opsi**: `input_video output_dir [language] [model_size] [initial_prompt] [--max-gap 0.7] [--tail-pad 0.2]`.
- **Mekanisme**: Menjalankan `faster-whisper` melalui FFmpeg PCM pipe (memakai `-select_streams V:0` agar melewati `attached_pic` dan menghindari bug PyAV di Windows), menyelaraskan awal PCM dengan frame pertama video, menjaga angka negatif terpisah, membandingkan jeda dalam milidetik, menggabungkan token lanjutan (`-`, `.`, `,`, `%`, `nya`), serta menyambung jeda antarfrasa bila `<= --max-gap` (selain itu berhenti di `word_end + --tail-pad`).
- **Batch atomik & pemulihan**: Menulis `transcript.json`, `sub_phrases.json`, dan `sub_data.js` sebagai satu batch atomik dengan penanda `.subs-failed` sebelum dimulai dan dihapus hanya setelah sukses. Jika gagal atau terinterupsi, cadangan sebelumnya dipulihkan atau disimpan di `.subs-recovery-*/previous`; render bersubtitle otomatis diblokir selama `.subs-failed` masih ada (`--no-subs` tetap berjalan).

### 4.4 `SUITE/scripts/fetch_broll_thumb.py`
- **Opsi**: `assets_dir items... [--pick N] [--interactive] [--preview]`.
- **Mekanisme**: Menampilkan kandidat (judul, channel, URL), mendukung pemilihan `key#idx`, menyanitasi key ke identifier JS aman (`BROLL_<KEY>`), dan menolak bentrok nama. Pillow memverifikasi dan mendekode JPEG/PNG/WebP (mengompositkan alpha RGBA/palette ke latar putih sebelum konversi JPEG dan memeriksa ulang batas `> 15000` byte pasca-konversi). Diagnostik ditulis ke `stderr` termasuk pada Python 3.10.
- **Pratinjau & pemulihan**: `--preview` menyimpan kandidat ke `assets/.broll-preview/` tanpa mengubah manifest live (`broll_data.js` / `broll_meta.json`). Refresh live membuat `assets/.broll-failed` sebelum unduhan pertama dan menghapusnya hanya setelah publikasi berhasil; pembatalan (termasuk Ctrl+C) mempertahankan penanda tersebut. Bila pemulihan gagal karena file terkunci, cadangan valid tetap tersedia di `assets/.broll-recovery-*/previous`.

### 4.5 `SUITE/templates/subtitled.html` & `SUITE/scripts/render.mjs`
- **Template**: Canvas 2D 9:16 yang memuat `sub_data.js` dan `assets/broll_data.js` secara opsional, mendukung `tone: 'light' | 'dark'` pada scene `cover`, penyesuaian `safeBottom` proporsional (auto-lift/shrink), dan tidak memuat `Rough.js` secara bawaan.
- **Mode `render.mjs`**:
  - `node render.mjs page.html --check [--no-subs]`
  - `node render.mjs page.html <prefix> --stills 5s,12s [--face] [--no-subs]`
  - `node render.mjs page.html <prefix> --sheet N [--from s --to s]`
  - `node render.mjs page.html <film.mp4|b-roll.webm|b-roll.mov> [--no-subs | --require-subtitles]`
- **Validasi QC**: Merender subtitle (`window.drawSubtitles`) di semua frame pada clock `frame / FPS`, menolak `.subs-failed` (kecuali `--no-subs`) dan `assets/.broll-failed`, memeriksa kecocokan `DURATION` (toleransi 1 frame), validitas waktu setiap frasa dan kata pada `window.SUBS` (tiap frasa wajib terlihat minimal 1 frame), puncak opasitas cover pendek, tabrakan subtitle vs teks B-roll / kartu overlay (`cover` diizinkan), area `FACE`, batas frame (termasuk teks terrotasi), serta memeriksa `nb_frames` MP4 keluaran. `--no-subs` hanya menonaktifkan lapisan subtitle; QC B-roll dan `FACE` tetap berjalan.

### 4.6 `SUITE/scripts/compress_reels.ps1`
- **Parameter**: `-InputPath`, `-OutputPath`, `-Crf` (default `24`), `-MaxRate` (default `3500k`), `-CheckScript`, `-SkipCheck`, `-UntaggedColor` (`bt709` | `smpte170m` | `bt470bg`).
- **Mekanisme**: Memilih stream video `V:0`, menolak input Dolby Vision (`dv_profile`/`DOVI`), HDR, serta matriks BT.2020 parsial sebelum asumsi warna, menambahkan pad untuk dimensi ganjil sebelum filter `colorspace`, mengonversi piksel SDR ke `bt709` (`yuv420p`, H.264 High, `+faststart`), dan memprioritaskan `$env:CLIPPER_PYTHON` lalu `.venv\Scripts\python.exe` saat menjalankan `ffmpeg-skill/scripts/check.py --platform reels`. Validator wajib tersedia sebelum encoding kecuali `-SkipCheck` diberikan.

### 4.7 CI & Suite Pengujian
- **`.github/workflows/ci.yml`**: Pada setiap push/PR ke `main` dan `fix/**`, menjalankan `python tools/sync_skills.py --check` dan Python `unittest` di Ubuntu (Python 3.10 & 3.13), serta pemeriksaan syntax PowerShell 5.1 (`install.ps1`, `compress_reels.ps1`), `npm run test:render`, verifikasi ketersediaan `powershell.exe` + `pwsh`, dan `npm run test:integration` di Windows.
- **Riwayat perbaikan historis**: Catatan batch perbaikan dan audit sebelumnya tersimpan di riwayat Git (`git log`).

---

## 5. Inventaris File Perantara

| File Perantara | Pembuat | Pembaca di Repo | Format | Status |
| :--- | :--- | :--- | :--- | :--- |
| `raw_clip.mp4` | `yt-dlp` / sumber lokal | `ffmpeg-skill` (`look.py`, `cut.py`, `fit.py`) | MP4 (H.264/VP9 + AAC) | Terhubung |
| `look` contact sheet (`.png`) | `ffmpeg-skill/scripts/look.py` | Manusia / AI agent (inspeksi visual) | PNG | Manual |
| `talk_30fps.mp4` | `ffmpeg-skill` (`fit.py --fit crop`, `loudness.py -I -14`) + 30fps | `transcribe_clip.py`, FFmpeg audio mix | MP4 (1080×1920, 30fps) | Terhubung |
| `transcript.json` | `SUITE/scripts/transcribe_clip.py` | `SUITE/scripts/render.mjs --check` | JSON (`duration`, `fps`, `engine`, `words[]`) | Terhubung |
| `sub_phrases.json` | `SUITE/scripts/transcribe_clip.py` | Referensi inspeksi / edit manual frasa | JSON array `{start, end, words[]}` | Opsional (manual) |
| `sub_data.js` | `SUITE/scripts/transcribe_clip.py` | `SUITE/templates/subtitled.html` (`window.SUBS`) | JS (`window.SUBS = [...]`) | **Terhubung** |
| `.subs-failed`, `.subs-recovery-*/previous` | `SUITE/scripts/transcribe_clip.py` | `SUITE/scripts/render.mjs` (penjaga & pemulihan) | Marker / cadangan batch | Internal (sementara) |
| `assets/<key>.jpg` | `SUITE/scripts/fetch_broll_thumb.py` | `fetch_broll_thumb.py` (encode base64 atomik) | JPEG (`> 15000` byte) | Internal |
| `assets/.broll-preview/` | `SUITE/scripts/fetch_broll_thumb.py --preview` | Inspeksi visual sebelum publikasi live | JPEG kandidat | Opsional (pratinjau) |
| `assets/.broll-failed`, `assets/.broll-recovery-*/previous` | `SUITE/scripts/fetch_broll_thumb.py` | `SUITE/scripts/render.mjs` (penjaga & pemulihan) | Marker / cadangan batch | Internal (sementara) |
| `assets/broll_meta.json` | `SUITE/scripts/fetch_broll_thumb.py` | Referensi kredit/judul/URL/views (manual) | JSON dict per `key` | Manual (kredit) |
| `assets/broll_data.js` | `SUITE/scripts/fetch_broll_thumb.py` | `SUITE/templates/subtitled.html` (`<script src>`) | JS (`window.BROLL_<KEY> = "data:..."`) | **Terhubung** |
| `bgm.wav`, `sfx.wav` | `soundtrack` / `openverse-sfx` / lokal | FFmpeg `sidechaincompress` mix | WAV stereo | Opsional |
| `talk_mixed.mp4` | FFmpeg mix (`audio-subtitle-specs.md`) | `page.html` (`window.VIDEO`) & `SUITE/scripts/render.mjs` | MP4 (1080×1920, AAC) | Terhubung |
| `page.html` | Dibuat dari `SUITE/templates/subtitled.html` | `SUITE/scripts/render.mjs` (Playwright `file://`) | HTML + Canvas 2D | **Terhubung** |
| `film_master.mp4` | `SUITE/scripts/render.mjs` | `SUITE/scripts/compress_reels.ps1` | MP4 (CRF 18 + audio copy) | Terhubung |
| `film_reels.mp4` | `SUITE/scripts/compress_reels.ps1` | `ffmpeg-skill/scripts/check.py` (`.venv`) & `look.py` | MP4 (H.264 High, `bt709`, `+faststart`) | Output akhir |
