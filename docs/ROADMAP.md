# Roadmap & Status Perbaikan (`viral-clipper-skills`)

Seluruh bug yang dipetakan sebelumnya serta batch perbaikan A–C telah dikerjakan dan diuji.

## Perbaikan lanjutan dari audit 8875243

- 1 dan 13 — Installer melindungi folder pengguna dan memasang alat sinkronisasi.
- 2 dan 10 — Validasi gambar, publikasi satu batch, pemulihan dan penolakan aset usang.
- 3, 6 dan 7 — Durasi berdasarkan stream, subtitle terlihat, mode tanpa subtitle konsisten dan validasi scene asli.
- 4, 8 dan 9 — Waktu awal audio, batas jeda milidetik dan angka negatif.
- 5 dan 11 — Pemeriksaan ekspor sebelum encoding dan konversi piksel SDR.
- 12 — Kandidat skill diperiksa sebelum publikasi. Kegagalan mengembalikan status bukan nol.

## Batch Sebelumnya (P0–P2 Awal)

| ID | Lokasi | Status | Verifikasi |
| :--- | :--- | :--- | :--- |
| P0-1..P0-5 | `fetch_broll_thumb.py`, `compress_reels.ps1`, `SUITE/SKILL.md`, `render.mjs` | **Selesai** | Unit test Python, uji `compress_reels.ps1`, E2E sintetis `render.mjs`. |
| P1-1..P1-6 | `transcribe_clip.py`, `fetch_broll_thumb.py`, `subtitled.html`, `clipper/SKILL.md` | **Selesai** | Unit test Python & E2E Node. |
| P2-1..P2-3 | `clipper-engines.md`, link rusak upstream, root `SKILL.md`, dokumentasi | **Selesai** | Audit link relatif & `tools/sync_skills.py --check`. |

## Batch Perbaikan Terbaru (A–C)

| ID | Item | Status | Bukti Uji |
| :--- | :--- | :--- | :--- |
| A1 | `render.mjs --check` gagal jika subtitle bertabrakan dengan teks B-roll atau kartu overlay (`cover` tetap boleh). | **Selesai** | `test_render.mjs` (`A1a`, `A1b`, `A1c`): gagal dulu → lulus. |
| A2 | `render.mjs --check` gagal jika `window.SUBS` kosong kecuali `--no-subs`. | **Selesai** | `test_render.mjs` (`A2a`, `A2b`): gagal dulu → lulus. |
| A3 | Tolak pemakaian aset lama setelah kegagalan tanpa menghapus versi terakhir yang valid. | **Diperbarui** | test_failed_run_preserves_files_but_marks_them_stale dan test_failed_broll_blocked. |
| A4 | `subtitled.html` mendukung `tone: 'light' \| 'dark'` pada scene `cover`. | **Selesai** | `test_render.mjs` (`A4`): verifikasi piksel teks putih/emas pada cover gelap & tinta gelap pada cover terang. |
| A5 | `--stills --face` hanya menampilkan rekaman + kotak `FACE`; komentar perintah di `subtitled.html` diperbaiki. | **Selesai** | `test_render.mjs` (`A5`, `A5b`): area overlay & subtitle bersih tanpa bocor, komentar cocok. |
| A6 | `transcribe_clip.py` menggabung `"2"` + `",5"` dan `"50"` + `"%"` (termasuk rantai `"2"`, `",5"`, `"%."`). | **Selesai** | `test_suite_scripts.py` (`test_merge_comma_decimal_and_percent_tokens`): gagal dulu → lulus. |
| A7 | Installer lokal atau SHA Git, folder sementara unik, cadangan inti dan perlindungan sub-skill. | **Diperbarui** | test_installer dan test_installer_git_failure. |
| B1 | `tools/sync_skills.py` membuat `SUITE/references/skills-index.md`, mendukung `skills/` & `.agents/skills/`, mode `--check` & `add`. | **Selesai** | `test_sync_skills.py` (5/5 lulus) + uji skill contoh lokal (ditambahkan lalu dihapus). |
| B2 | `color-grading/SKILL.md` deskripsi dipendekkan agar `<= 1024` karakter. | **Selesai** | `python tools/sync_skills.py --check` lulus (0 error). |
| B3 | `SUITE/SKILL.md` diganti instruksi membaca `references/skills-index.md` + alur `grill-me` → `sync_skills.py add`. | **Selesai** | Tinjauan file & `sync_skills.py --check`. |
| C1 | GitHub Actions `.github/workflows/ci.yml` menjalankan `sync_skills.py --check` dan `unittest`. | **Selesai** | Verifikasi hasil run di GitHub Actions setelah push. |
