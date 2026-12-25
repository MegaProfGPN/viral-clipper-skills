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

Jalankan seluruh perintah berikut dari dalam **folder proyek baru** kamu di PowerShell:

```powershell
# 1. Salin 84 skill dari branch main ke .agents\skills
git clone --branch main --depth 1 https://github.com/MegaProfGPN/viral-clipper-skills.git .tmp-clipper-skills
New-Item -ItemType Directory -Force -Path .agents\skills | Out-Null
Copy-Item -Recurse -Force .tmp-clipper-skills\skills\* .agents\skills\
Remove-Item -Recurse -Force .tmp-clipper-skills

# 2. Pasang dependensi Node (untuk renderer dan gambar tangan opsional)
npm init -y; npm install playwright-core roughjs

# 3. Buat Python .venv dan pasang paket yang diperlukan
uv venv .venv --python 3.13
uv pip install --python .venv\Scripts\python.exe faster-whisper yt-dlp pysrt numpy pyyaml
```

> Catatan: Jangan menjalankan perintah instalasi tanpa persetujuanmu sendiri atau tanpa mengecek sumber repo. Rincian teknis setiap script ada di [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md).

---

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

## Menambah Skill

Penambahan skill baru dilakukan **di dalam hasil clone repo ini** (`viral-clipper-skills`), bukan langsung di folder proyek video:

```powershell
python tools/sync_skills.py add <folder-atau-url>
python tools/sync_skills.py --check
git add skills/ skills-lock.json skills/viral-video-clipper-suite/references/skills-index.md
git commit -m "feat: tambah skill <nama-skill>"
git push origin main
```

Setelah di-push, salin ulang isi folder `skills\` dari repo ke `.agents\skills\` di folder proyek agar skill baru terbaca. Perintah `add` akan menampilkan isi file dan script kandidat terlebih dahulu serta menolak menimpa skill yang sudah ada.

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
