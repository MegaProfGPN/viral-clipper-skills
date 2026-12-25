# Roadmap & Status Perbaikan (`viral-clipper-skills` v1.0.0)

Seluruh bug **P0, P1, dan P2** yang dipetakan pada Tahap 0 telah diperbaiki dan diverifikasi.

## P0 — Alur Rusak / Gagal Jalan

| ID | Lokasi | Bug | Status Akhir | Verifikasi |
| :--- | :--- | :--- | :--- | :--- |
| P0-1 | `SUITE/scripts/fetch_broll_thumb.py` | Key seperti `my-key` ditulis mentah menjadi `window.BROLL_MY-KEY` dan tidak menolak bentrok. | **Diperbaiki (Tahap 1)** | `sanitize_broll_var` + deteksi bentrok lulus unit test (`test_suite_scripts.py`). |
| P0-2 | `SUITE/scripts/fetch_broll_thumb.py` | Unduhan gagal atau `<= 15000` byte memakai file lama & exit `0`. | **Diperbaiki (Tahap 1)** | Unduh ke `.tmp`, validasi `> 15000` byte, tolak file lama, exit `1` — lulus unit test. |
| P0-3 | `SUITE/scripts/compress_reels.ps1` | Memanggil `python` sistem & mengabaikan exit code `check.py`. | **Diperbaiki (Tahap 1)** | Utamakan `.venv\Scripts\python.exe` dan teruskan `$LASTEXITCODE` (diuji exit `42`). |
| P0-4 | `SUITE/SKILL.md` | Flag `loudness.py --target -14` tidak ada di `--help` (seharusnya `-I -14`). | **Diperbaiki (Tahap 3)** | Seluruh flag dicocokkan langsung terhadap `--help` tiap script `ffmpeg-skill`. |
| P0-5 | `SUITE/SKILL.md` & `audio-subtitle-specs.md` | Trik `window.SCENES` palsu untuk memaksa subtitle merusak validasi `--check`. | **Diperbaiki (Tahap 2)** | `SUITE/scripts/render.mjs` + `SUITE/templates/subtitled.html` merender subtitle di semua frame & lulus `--check` E2E (termasuk tes negatif `FACE`). |

## P1 — Hasil Salah / Logika Cacat

| ID | Lokasi | Bug | Status Akhir | Verifikasi |
| :--- | :--- | :--- | :--- | :--- |
| P1-1 | `SUITE/scripts/transcribe_clip.py` | Penggabungan token lanjutan hanya `if` tunggal (`"2"`, `".000"`, `".000."` gagal bergabung utuh). | **Diperbaiki (Tahap 1)** | Loop `while` di `merge_continuation_tokens` lulus unit test → `"2.000.000."`. |
| P1-2 | `SUITE/scripts/transcribe_clip.py` | Frasa pertama dipaksa `0.0` dan jeda panjang tetap disambungkan. | **Diperbaiki (Tahap 1)** | `build_phrases(..., max_gap=0.7, tail_pad=0.2)` lulus unit test (`2.9`..`9.0` → end `3.1`). |
| P1-3 | `SUITE/scripts/transcribe_clip.py` & `templates/` | Belum menulis `sub_data.js` (`window.SUBS`) dan belum ada template HTML pemuatnya (`frame/FPS`). | **Diperbaiki (Tahap 2)** | `sub_data.js` + `SUITE/templates/subtitled.html` lulus unit test & E2E stills/MP4. |
| P1-4 | `SUITE/scripts/fetch_broll_thumb.py` | Langsung ambil `entries[0]` tanpa tampilkan judul/channel/URL & opsi pilih. | **Diperbaiki (Tahap 1)** | Cetak daftar kandidat + opsi `key#idx`, `--pick`, `--interactive` — lulus unit test. |
| P1-5 | `SUITE/SKILL.md` | Contoh 9:16 tanpa `fit.py --fit crop` (default `pad`). | **Diperbaiki (Tahap 3)** | Diperbarui ke `fit.py --aspect 9:16 --fit crop --width 1080 --height 1920`. |
| P1-6 | `skills/clipper/SKILL.md` | Path pribadi lokal hardcoded; `npx`/`npm` tanpa konfirmasi & tanpa pin tag/commit. | **Diperbaiki (Tahap 3)** | Path pribadi dihapus (0 temuan `git grep`), wajib konfirmasi user, dipin ke `v1.0.0`. |

## P2 — Kerapian, Referensi & Link Rusak

| ID | Lokasi | Bug | Status Akhir | Verifikasi |
| :--- | :--- | :--- | :--- | :--- |
| P2-1 | `SUITE/references/clipper-engines.md` | Mengklaim `engines/` sudah ter-clone di repo. | **Diperbaiki (Tahap 4)** | Diubah menjadi panduan setup opsional yang jelas. |
| P2-2 | `chengfeng-*` (6), `manimgl-best-practices` (5), `add-sfx` (1) | 12 link relatif rusak (file tidak dibundel lokal). | **Diperbaiki (Tahap 4)** | Diarahkan ke repo upstream dari `skills-lock.json` dengan catatan eksplisit (0 link relatif rusak). |
| P2-3 | `SKILL.md` (root), `SUITE/SKILL.md`, `README.md`, `audio-subtitle-specs.md`, `skills-catalog.md` | Duplikasi root `SKILL.md`, klaim `"0 ms"`/`"zero-gap"`, jumlah skill tidak seragam, Kategori H tertulis 14 (isi 15). | **Diperbaiki (Tahap 4)** | Root `SKILL.md` jadi pointer aman; jumlah diseragamkan (84 skill di `skills/`, Kategori H = 15); klaim `"0 ms"`/`"zero-gap"` dihapus. |
