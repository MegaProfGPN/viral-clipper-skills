# Viral Clipper Skills

Repo ini adalah **bundle skill** untuk agen AI (seperti Antigravity) berisi 84 skill produksi video pendek 9:16 untuk TikTok, Instagram Reels, dan YouTube Shorts. Bundle ini ditujukan bagi kreator, editor, dan pengguna Windows/PowerShell yang ingin memotong video, membuat subtitle, menambahkan B-roll, serta mengekspor video siap unggah dengan bantuan agen.

---

## Prasyarat

Pastikan keenam alat berikut sudah terpasang sebelum mulai. Jalankan perintah ini di PowerShell untuk mengecek versinya:

```powershell
git --version
ffmpeg -version | Select-Object -First 1
node --version
python --version
uv --version
(Get-Item "C:\Program Files\Google\Chrome\Application\chrome.exe").VersionInfo.ProductVersion
```

- **Git**: mengambil repo bundle ini dan memperbarui skill.
- **FFmpeg**: memotong video, mengolah audio, merender hasil, dan mengecek file akhir.
- **Node.js (≥ 18)**: menjalankan renderer `render.mjs`.
- **Google Chrome**: dipakai Playwright untuk merender halaman HTML Canvas menjadi frame video.
- **Python (3.10+)**: menjalankan script transkripsi, B-roll, sinkronisasi skill, dan cek video.
- **uv**: membuat environment virtual `.venv` dan memasang paket Python dengan cepat.

---

## Instalasi

Ekstrak ZIP terbaru atau gunakan checkout yang sudah memuat [installer](skills/clipper/scripts/install.ps1). Buka PowerShell di root bundle dan pilih folder proyek yang sudah ada. Instalasi lokal mempertahankan skill yang sudah terpasang. Untuk memperbarui launcher dan master lama, tambahkan -UpdateCore. Installer menyimpan cadangannya di .agents/clipper-backups/ dan tidak menimpa sub-skill lain.

```powershell
$project = Read-Host 'Folder proyek Antigravity'
.\skills\clipper\scripts\install.ps1 -Workspace $project
Set-Location -LiteralPath $project

# 2. Pasang dependensi Node (untuk renderer dan gambar tangan opsional)
npm init -y; npm install playwright-core roughjs

# 3. Buat Python .venv dan pasang paket yang diperlukan
uv venv .venv --python 3.13
uv pip install --python .venv\Scripts\python.exe faster-whisper yt-dlp pysrt numpy pyyaml Pillow
```

> Catatan: Jangan menjalankan perintah instalasi tanpa persetujuanmu sendiri atau tanpa mengecek sumber repo. Rincian teknis setiap script ada di [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md).

---

### Pembaruan dan pemeriksaan

- Untuk proyek yang sudah berisi versi lama, jalankan `.\skills\clipper\scripts\install.ps1 -Workspace $project -UpdateCore` dari root bundle. Tinjau modifikasi pada dua skill inti sebelum pembaruan. Salin kembali perubahan khusus dari cadangan bila diperlukan.
- Installer menyertakan .agents/tools/sync_skills.py. Periksa dengan `python .agents/tools/sync_skills.py --check`. Bila indeks tertinggal akibat skill lokal, jalankan perintah tanpa --check untuk membuatnya ulang, lalu periksa kembali.
- Opsi Git menggunakan -Revision dengan SHA lengkap commit yang sudah diterbitkan. Installer membuat direktori sementara unik dan menghentikan proses ketika Git gagal. Untuk versi yang belum dipublikasikan gunakan bundle lokal.
- Dari root repo, tes lokal tersedia melalui `npm test`, `npm run test:render` dan `npm run test:integration`. Aktifkan virtual environment yang memuat Pillow dan PyYAML. Tes media memakai PowerShell 7 atau Windows PowerShell 5.1, Chrome, Node, Playwright, FFmpeg dan ffprobe.

## Cara Pakai

Untuk memastikan skill terbaca di Antigravity, buka folder proyek tersebut lalu ketik `/clipper` di chat (atau cek apakah `.agents\skills\viral-video-clipper-suite\SKILL.md` tersedia). Agen akan membaca master skill dan memilih sub-skill dari [skills-index.md](./skills/viral-video-clipper-suite/references/skills-index.md).

**Contoh prompt:**

```text
/clipper
Buatkan 1 klip vertikal 9:16 berdurasi 30-45 detik dari https://youtu.be/VIDEO_ID.
Tambahkan subtitle dari faster-whisper, B-roll asli bila relevan, audio -14 LUFS, dan kompres siap upload Reels.
```

---

## Alur Kerja

1. **Ingest**: ambil metadata dan unduh potongan video terpilih via `yt-dlp`.
2. **Cut & Crop 9:16**: cek framing (`look.py`), potong (`cut.py`), ubah ke 1080×1920 (`fit.py --fit crop`), dan atur loudness (`loudness.py -I -14`).
3. **Transkrip**: buat `transcript.json`, `sub_phrases.json`, dan `sub_data.js` lewat `transcribe_clip.py`.
4. **B-Roll**: pilih kandidat thumbnail asli dan buat `assets/broll_data.js` lewat `fetch_broll_thumb.py`.
5. **Mix Audio**: gabungkan vokal dengan backsound/SFX (`sidechaincompress`) menuju `-14 LUFS`, `-1.0 dBTP`.
6. **Render & Cek**: susun `page.html` dari `templates/subtitled.html`, jalankan `render.mjs --check` serta `--stills`, lalu render MP4.
7. **Export**: kompres via `compress_reels.ps1` dan cek hasil akhir dengan `check.py --platform reels`.

Peta file dan detail teknis setiap script tersedia di [docs/MAP.md](./docs/MAP.md) dan [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md).

---

### Ekspor dari workspace

Gunakan template terbaru, atur FPS dan DURATION mengikuti video, lalu sesuaikan atau hapus scene contoh. Batas durasi adalah satu frame. Untuk film tanpa subtitle, ganti --require-subtitles dengan --no-subs pada pemeriksaan dan ekspor.

```powershell
$suite = '.agents/skills/viral-video-clipper-suite'
node "$suite/scripts/render.mjs" page.html film_master.mp4 --require-subtitles
if ($LASTEXITCODE -ne 0) { throw 'Render gagal' }
& "$suite/scripts/compress_reels.ps1" -InputPath film_master.mp4 -OutputPath film_reels.mp4
if ($LASTEXITCODE -ne 0) { throw 'Ekspor atau validasi gagal' }
```

- Unduhan B-roll yang gagal mempertahankan versi sebelumnya. Ulangi unduhan agar penanda assets/.broll-failed hilang. Hapus penanda sendiri hanya bila aset lama sudah diverifikasi dan sengaja dipilih kembali.
- Kompresi mengonversi SDR ke BT.709. Untuk tag yang hilang, skrip memperingatkan pengguna dan memakai satu standar yang dikenali atau BT.709. Pilih -UntaggedColor smpte170m atau bt470bg sesuai sumber. HDR perlu tone mapping terpisah.
- Jika validator hilang, gunakan -CheckScript dengan lokasi yang benar. -SkipCheck menghasilkan keluaran tanpa validasi.

## Menambah Skill

Penambahan skill baru dilakukan **di dalam hasil clone repo ini** (`viral-clipper-skills`), bukan langsung di folder proyek video:

```powershell
python tools/sync_skills.py add <folder-atau-url>
python tools/sync_skills.py --check
git add skills/ skills-lock.json skills/viral-video-clipper-suite/references/skills-index.md
git commit -m "feat: tambah skill <nama-skill>"
git push origin main
```

Pastikan add dan --check berhasil sebelum commit. Jalankan kembali installer untuk menyalin skill yang belum ada, kemudian buat ulang indeks di workspace. Kandidat yang tidak valid ditolak tanpa mengubah indeks atau lockfile.

---

## Troubleshooting

1. **`ffmpeg` tidak dikenali**: pastikan `ffmpeg.exe` ada di `PATH` atau buka ulang PowerShell setelah instalasi WinGet (`Gyan.FFmpeg`).
2. **`playwright-core not found`**: pastikan `npm install playwright-core roughjs` dijalankan di folder proyek yang sama dengan tempat `render.mjs` dipanggil.
3. **Chrome tidak ditemukan**: pasang Google Chrome di lokasi standar, atau jalankan `npx playwright-core install chromium` satu kali.
4. **Error `metadata_errors` PyAV saat transkripsi**: selalu gunakan `.venv\Scripts\python.exe` untuk menjalankan `transcribe_clip.py` karena script itu memakai FFmpeg PCM pipe.
5. **`render.mjs --check` gagal karena `window.SUBS` kosong atau tabrakan**: jalankan `transcribe_clip.py` lebih dulu (atau pakai `--no-subs`), lalu geser overlay menjauh dari area `FACE` dan subtitle.

---

## Kredit dan Lisensi

Repo pembungkus ini memakai lisensi **MIT** (lihat [LICENSE](./LICENSE)). Sebanyak **77 skill** berasal dari 25 repositori GitHub yang tercatat di [`skills-lock.json`](./skills-lock.json), dan **7 skill** lainnya berada lokal di `skills/` tanpa entri lockfile.

Lisensi setiap skill hanya dicatat jika ada file `LICENSE` di dalam foldernya; selain itu ditulis **belum dicek**. Daftar lengkap sumber dan lisensi tiap skill ada di [docs/CREDITS.md](./docs/CREDITS.md).
