# Roadmap Perbaikan Bug & Logika (`viral-clipper-skills`)

Seluruh temuan di bawah ini **terbukti langsung dari pembacaan kode & eksekusi `--help`** di repo `bundle/viral-clipper-skills`.

## P0 — Alur Rusak / Gagal Jalan

| ID | Lokasi | Bug | Status | Cara Tes |
| :--- | :--- | :--- | :--- | :--- |
| P0-1 | `SUITE/scripts/fetch_broll_thumb.py` | Key seperti `my-key` ditulis mentah menjadi `window.BROLL_MY-KEY` (syntax error JS) dan tidak menolak bentrok (`my-key` vs `my_key`). | **Terbukti** (baris 55) | Unit test sanitasi key (`my-key` → `BROLL_MY_KEY`) & tes bentrok exit != 0. |
| P0-2 | `SUITE/scripts/fetch_broll_thumb.py` | Unduhan gagal atau `<= 15000` byte tetap memakai `out_jpg` lama/rusak jika file ada, dan tetap exit `0`. | **Terbukti** (baris 43–53) | Tes dengan file lama + URL gagal / payload `<= 15000` byte → wajib gagal (exit != 0) & tidak menulis data lama. |
| P0-3 | `SUITE/scripts/compress_reels.ps1` | Memanggil `python` sistem (bukan `.venv\Scripts\python.exe`) dan mengabaikan `$LASTEXITCODE` dari `check.py`. | **Terbukti** (baris 23) | Jalankan pada video yang gagal `check.py` → exit code script wajib non-zero & pakai `.venv` bila ada. |
| P0-4 | `SUITE/SKILL.md` | Flag `loudness.py --target -14` tidak ada di `loudness.py --help` (yang benar `-I -14`). | **Terbukti** (`loudness.py --help`) | Verifikasi semua flag di `SUITE/SKILL.md` terhadap `--help` tiap script `ffmpeg-skill`. |
| P0-5 | `SUITE/SKILL.md` & `audio-subtitle-specs.md` | Trik `window.SCENES = [{ from:0, to:DURATION, kind:'overlay' }]` untuk memaksa subtitle merusak validasi `--check` (rhythm/cover/gap tidak tervalidasi). | **Terbukti** (`render.mjs` + `audio-subtitle-specs.md`) | Salin `render.mjs` ke `SUITE/scripts/`, tambah lapisan subtitle independen + `--check` FACE/bounds, uji E2E video sintetis. |

## P1 — Hasil Salah / Logika Cacat

| ID | Lokasi | Bug | Status | Cara Tes |
| :--- | :--- | :--- | :--- | :--- |
| P1-1 | `SUITE/scripts/transcribe_clip.py` | Penggabungan token lanjutan pakai `if` tunggal (bukan `while`), jadi `"2"`, `".000"`, `".000."` gagal jadi `"2.000.000."`. | **Terbukti** (baris 68–74) | Unit test: `["2", ".000", ".000."]` → `"2.000.000."`. |
| P1-2 | `SUITE/scripts/transcribe_clip.py` | `phrases[0]["start"] = 0.0` dan `phrases[i]["end"] = phrases[i+1]["start"]` memaksa subtitle tampil sejak `0.0` & menempel melintasi jeda panjang. | **Terbukti** (baris 86–89) | Unit test: kata akhir `2.9`, kata berikut `9.0` → frasa berakhir `3.1` (jeda > 0.7 dtk); frasa pertama mulai sesuai ucapan. |
| P1-3 | `SUITE/scripts/transcribe_clip.py` | Tidak mengeluarkan `sub_data.js` (`window.SUBS`) untuk `file://`, dan tidak ada template HTML yang memuat `sub_data.js`/`broll_data.js` dengan timing `frame/FPS`. | **Terbukti** (`transcribe_clip.py` & `templates/`) | Tes E2E video sintetis → `sub_data.js` termuat di `SUITE/templates/subtitled.html` & tampil di `--stills`. |
| P1-4 | `SUITE/scripts/fetch_broll_thumb.py` | Selalu ambil `entries[0]` tanpa menampilkan judul/channel/URL maupun opsi pemilihan hasil. | **Terbukti** (baris 34–35) | Unit/CLI test cetak daftar kandidat (judul, channel, URL) dan pilih indeks hasil. |
| P1-5 | `SUITE/SKILL.md` | Menulis `crop.py -> fit.py (1080×1920)` tanpa `--fit crop` (default `fit.py` adalah `pad`, menghasilkan letterbox/pillarbox). | **Terbukti** (`fit.py --help`) | Cocokkan contoh perintah 9:16 memakai `fit.py --aspect 9:16 --fit crop`. |
| P1-6 | `skills/clipper/SKILL.md` | Path pribadi `C:\Users\LENOVO\...` hardcoded; menjalankan `npx`/`npm` tanpa konfirmasi user dan tanpa pin tag/commit. | **Terbukti** (baris 17, 19, 33, 35) | `Select-String "LENOVO"` = 0 hasil; review teks konfirmasi & pin tag/commit. |

## P2 — Kerapian, Referensi & Link Rusak

| ID | Lokasi | Bug | Status | Cara Tes |
| :--- | :--- | :--- | :--- | :--- |
| P2-1 | `SUITE/references/clipper-engines.md` | Mengklaim 5 engine sudah di-clone di `engines/`, padahal folder `engines/` tidak ada di repo. | **Terbukti** (cek direktori repo) | Ubah menjadi panduan setup opsional. |
| P2-2 | `chengfeng-*` (6), `manimgl-best-practices` (5), `add-sfx` (1) | Total 12 link relatif rusak (target file tidak ada di repo). | **Terbukti** (skrip cek link) | Cek `skills-lock.json`, perbaiki link dari sumber atau beri catatan jika tidak tersedia; jalankan ulang skrip cek link. |
| P2-3 | `SKILL.md` (root), `SUITE/SKILL.md`, `README.md`, `audio-subtitle-specs.md` | Root `SKILL.md` duplikat penuh; klaim `"0 ms"`/`"zero-gap"`; jumlah skill tidak konsisten (82 vs 83 vs 84 direktori); Kategori H tertulis `14 Skill` padahal isinya `15` (nomor 58–72). | **Terbukti** (hash & hitung manual) | Verifikasi jumlah skill, cek header Kategori H = 15, grep `"0 ms"`/`"zero-gap"` = 0 di klaim fitur. |
