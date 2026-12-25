---
name: viral-video-clipper-suite
description: >-
  Master skill 1 rangkap (Zero-Scan & hemat token) yang mengarahkan ke indeks otomatis `references/skills-index.md` (dibuat oleh `tools/sync_skills.py`) untuk produksi video pendek 9:16 (TikTok / IG Reels / YouTube Shorts) dengan subtitle word-synced (`faster-whisper`), B-roll asli, template HTML Canvas + `Rough.js`, validasi `--check` (`scripts/render.mjs`), backsound + SFX auto-ducking, color grading, ekspor CapCut, dan kompresi Reels.
---

# Viral Video Clipper Suite — Master `SKILL.md` (Zero-Scan / Hemat Token)

> **Aturan Wajib Hemat Token (Zero-Scan):**
> **JANGAN** memindai/list seluruh folder `skills/` atau `.agents/skills/`. Seluruh daftar skill terdaftar otomatis di **[references/skills-index.md](./references/skills-index.md)** (dibuat oleh `tools/sync_skills.py`).
> - Pilih 1–3 skill yang paling sesuai dari `references/skills-index.md`, lalu baca `SKILL.md` sub-skill tersebut hanya jika perlu detail flag/script.
> - **Jika skill yang diminta tidak ada di indeks**, jalankan sinkronisasi dulu:
>   ```powershell
>   python .agents/tools/sync_skills.py
>   ```
>   *(Di checkout repo gunakan tools/sync_skills.py. Installer menyalin alat ini ke .agents/tools/ untuk workspace Antigravity.)*

---

## 1. Alur Cepat Produksi Clipper 9:16 (Anti-AI-Slop)

1. **Unduh & Cari Momen Viral (Ingest):** Ambil metadata + subtitle dulu via `yt-dlp`, pilih momen terbaik, lalu unduh hanya potongan terpilih 1080p (`--download-sections`) → `raw_clip.mp4`.
2. **Cut, Crop 9:16 & Base 30fps:**
   - Cek framing: `ffmpeg-skill/scripts/look.py raw_clip.mp4 -o raw_sheet.png --safe reels`
   - Potong tepat: `ffmpeg-skill/scripts/cut.py raw_clip.mp4 --start <S> --end <E> -o 01_cut.mp4`
   - Reframe 9:16: `ffmpeg-skill/scripts/fit.py 01_cut.mp4 --aspect 9:16 --fit crop --width 1080 --height 1920 -o 02_9x16.mp4` (tambahkan `--crop-x` atau `--crop-path` untuk multi-speaker)
   - Normalisasi & 30fps: `ffmpeg-skill/scripts/loudness.py 02_9x16.mp4 -I -14 --tp -1.0 -o 03_loud.mp4` → conform 30fps CFR (`talk_30fps.mp4`).
3. **Transkripsi & Data Subtitle:** Jalankan [scripts/transcribe_clip.py](./scripts/transcribe_clip.py) (`faster-whisper` via FFmpeg PCM pipe, bebas bug PyAV Windows) untuk menghasilkan `transcript.json`, `sub_phrases.json`, dan `sub_data.js` (`window.SUBS`) dengan penyambungan jeda terkendali (`--max-gap 0.7`).
4. **B-Roll Asli:** Jalankan [scripts/fetch_broll_thumb.py](./scripts/fetch_broll_thumb.py) untuk memilih kandidat (judul/channel/URL), mengunduh thumbnail nyata (`> 15000` byte, dekode Pillow, dan pemulihan saat gagal), dan menulis `assets/broll_meta.json` + `assets/broll_data.js` (identifier JS aman, bebas *canvas taint*).
5. **Mix Backsound & SFX:** Campur musik instrumental lo-fi (low-pass ≤1800 Hz) + SFX *whoosh/pop* tersinkron ucapan dengan FFmpeg `sidechaincompress` → `-14 LUFS`, `-1.0 dBTP` (`talk_mixed.mp4`).
6. **Komposisi & Render Anti-AI-Slop:** Gunakan template [templates/subtitled.html](./templates/subtitled.html) (memuat `sub_data.js` dan `assets/broll_data.js` bila ada; set `tone: 'light' | 'dark'` pada scene `cover`). Validasi dengan `node scripts/render.mjs page.html --check` (memeriksa B-roll, `window.SUBS`, tabrakan subtitle vs teks B-roll / kartu overlay, `FACE`, dan batas frame; tambahkan `--no-subs` bila memang tanpa subtitle) dan `--stills 2s --face`, lalu render `film_master.mp4`.
7. **Kompresi & Verifikasi Akhir:** Kompres ke ~15–20 MB via [scripts/compress_reels.ps1](./scripts/compress_reels.ps1) (mengutamakan `.venv\Scripts\python.exe` dan menjalankan `ffmpeg-skill/scripts/check.py <out.mp4> --platform reels --json-brief`), lalu cek visual akhir dengan `ffmpeg-skill/scripts/look.py`.

**Aturan produksi**

- Samakan DURATION dengan durasi stream video. Scene harus berada di dalam durasi asli dan memiliki frame yang terlihat setelah pergeseran visual. Gunakan template baru ketika memigrasi halaman lama.
- Gunakan --no-subs pada setiap perintah bila subtitle sengaja dinonaktifkan. Untuk ekspor bersubtitle gunakan --require-subtitles. Setiap frasa harus memiliki waktu valid dan muncul pada setidaknya satu frame. Pemeriksaan B-roll tetap berjalan pada ekspor langsung dengan --no-subs.
- Saat assets/.broll-failed muncul, pastikan proses lain sudah selesai. Jika pemulihan gagal, cek berkas yang dilaporkan dalam assets/.broll-recovery-*/previous sebelum mencoba kembali. Hapus penanda secara manual hanya setelah memeriksa dan memilih kembali aset lama. Kesalahan input sebelum unduhan tidak mengubah aset.
- Periksa kode keluar kompresi. Gunakan -CheckScript untuk validator khusus. -SkipCheck hanya untuk keluaran sementara yang tidak diverifikasi. Verifikasi metadata BT.2020 yang tidak lengkap dan normalisasi sumber. Lakukan tone mapping HDR ke SDR lebih dulu.

**Kontrak Environment Windows:**
- FFmpeg: prepended dari `$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Gyan.FFmpeg*\...\bin`.
- Python: selalu gunakan `.venv\Scripts\python.exe` (`faster-whisper`, `yt-dlp`, `pysrt`, `numpy`, `pyyaml`, Pillow).
- Node: `playwright-core`, `roughjs`, dan Chrome/Chromium lokal.

**Helper & Referensi Internal (baca hanya jika perlu):**
- Indeks Skill Otomatis (wajib rujuk sebelum mencari skill): [references/skills-index.md](./references/skills-index.md)
- Playbook Anti-AI-Slop: [references/anti-ai-slop-playbook.md](./references/anti-ai-slop-playbook.md)
- Spesifikasi Audio & Subtitle Word-Synced: [references/audio-subtitle-specs.md](./references/audio-subtitle-specs.md)
- Panduan 5 Engine Clipper Opsional (`engines/`): [references/clipper-engines.md](./references/clipper-engines.md)

---

## 2. Alur Pendaftaran & Penambahan Skill Baru

Dalam checkout repo, hilangkan awalan .agents/ pada perintah di bawah. Seluruh pendaftaran skill dikelola otomatis oleh `tools/sync_skills.py`:

1. **Wawancara Kebutuhan (jika `grill-me` tersedia):** Gunakan skill/perintah `grill-me` untuk mewawancarai pengguna mengenai:
   - **Tujuan** skill (masalah spesifik yang diselesaikan & output yang diharapkan)
   - **Pemicu** (kata kunci/situasi kapan skill harus diaktifkan)
   - **Dependensi** (CLI, paket Python/Node, atau layanan eksternal)
2. **Tambah Skill Secara Aman:**
   ```powershell
   python .agents/tools/sync_skills.py add <folder-atau-url>
   ```
   Perintah ini akan menampilkan daftar file dan script di kandidat skill, meminta persetujuan pengguna, menolak menimpa skill yang sudah ada, menyalin ke `skills/<nama>/`, mencatat sumber di `skills-lock.json`, lalu otomatis memperbarui `references/skills-index.md`.
3. **Validasi Indeks & Integritas Skill:**
   ```powershell
   python .agents/tools/sync_skills.py --check
   ```
   Memeriksa kesesuaian nama folder vs frontmatter `name`, duplikasi nama, panjang/kekosongan `description` (≤ 1024 karakter), link relatif rusak, dan kesegaran `references/skills-index.md`.
