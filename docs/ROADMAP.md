# Roadmap & Status Perbaikan (`viral-clipper-skills`)

Seluruh bug yang dipetakan sebelumnya serta batch perbaikan A–C telah dikerjakan dan diuji.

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
| A3 | `fetch_broll_thumb.py` menghapus `broll_data.js` dan `broll_meta.json` lama jika run gagal. | **Selesai** | `test_suite_scripts.py` (`test_failed_run_removes_stale_data_and_meta`): gagal dulu → lulus. |
| A4 | `subtitled.html` mendukung `tone: 'light' \| 'dark'` pada scene `cover`. | **Selesai** | `test_render.mjs` (`A4`): verifikasi piksel teks putih/emas pada cover gelap & tinta gelap pada cover terang. |
| A5 | `--stills --face` hanya menampilkan rekaman + kotak `FACE`; komentar perintah di `subtitled.html` diperbaiki. | **Selesai** | `test_render.mjs` (`A5`, `A5b`): area overlay & subtitle bersih tanpa bocor, komentar cocok. |
| A6 | `transcribe_clip.py` menggabung `"2"` + `",5"` dan `"50"` + `"%"` (termasuk rantai `"2"`, `",5"`, `"%."`). | **Selesai** | `test_suite_scripts.py` (`test_merge_comma_decimal_and_percent_tokens`): gagal dulu → lulus. |
| A7 | `clipper/SKILL.md` membuat `.agents\skills` sebelum `Copy-Item` dan mengganti `v1.0.0` dengan clone branch `main`. | **Selesai** | `test_suite_scripts.py` (`test_clipper_skill_creates_dir_before_copy_and_uses_main`): gagal dulu → lulus. |
| B1 | `tools/sync_skills.py` membuat `SUITE/references/skills-index.md`, mendukung `skills/` & `.agents/skills/`, mode `--check` & `add`. | **Selesai** | `test_sync_skills.py` (5/5 lulus) + uji skill contoh lokal (ditambahkan lalu dihapus). |
| B2 | `color-grading/SKILL.md` deskripsi dipendekkan agar `<= 1024` karakter. | **Selesai** | `python tools/sync_skills.py --check` lulus (0 error). |
| B3 | `SUITE/SKILL.md` diganti instruksi membaca `references/skills-index.md` + alur `grill-me` → `sync_skills.py add`. | **Selesai** | Tinjauan file & `sync_skills.py --check`. |
| C1 | GitHub Actions `.github/workflows/ci.yml` menjalankan `sync_skills.py --check` dan `unittest`. | **Selesai** | Verifikasi hasil run di GitHub Actions setelah push. |
