# Roadmap & Status Perbaikan (`viral-clipper-skills`)

Seluruh bug yang dipetakan sebelumnya serta batch perbaikan A–C telah dikerjakan dan diuji.

## Audit D1–D8 pada 01dcd09

| ID | Perbaikan | Tes regresi |
|---|---|---|
| D1 | Validasi B-roll pada ekspor langsung tanpa subtitle | test_no_subs_export_still_checks_face |
| D2, D7 | Cadangan bertahan saat pemulihan gagal dan diagnostik tersedia pada Python 3.10 | test_locked_rollback_keeps_recovery_and_original_error |
| D3 | Validasi waktu dan visibilitas tiap frasa | test_every_subtitle_needs_its_own_visible_frame |
| D4 | Pembuatan ulang indeks yang hilang, pemeriksaan tautan lain tetap aktif | test_index_bootstrap_defers_only_generated_link |
| D5 | Penanda aset dipertahankan saat Ctrl+C | test_interruption_leaves_marker_until_verified_retry |
| D6 | Penolakan metadata matriks BT.2020 parsial | test_incomplete_bt2020_matrix_rejected |
| D8 | Proses installer dijalankan terpisah pada PowerShell 5.1 dan 7 | test_installer_default_source_skills_ps51, test_installer_default_source_skills_ps7 |

## Perbaikan lanjutan dari audit 8875243

- 1 dan 13 — Installer melindungi folder pengguna dan memasang alat sinkronisasi.
- 2 dan 10 — Validasi gambar, publikasi satu batch, pemulihan dan penolakan aset usang.
- 3, 6 dan 7 — Durasi berdasarkan stream, subtitle terlihat, mode tanpa subtitle konsisten dan validasi scene asli.
- 4, 8 dan 9 — Waktu awal audio, batas jeda milidetik dan angka negatif.
- 5 dan 11 — Pemeriksaan ekspor sebelum encoding dan konversi piksel SDR.
- 12 — Kandidat skill diperiksa sebelum publikasi. Kegagalan mengembalikan status bukan nol.

### Hardening tambahan saat integrasi (`integrate/clipper-13`)

- `transcribe_clip.py`: pakai `-select_streams V:0` (lewati `attached_pic`), validasi `math.isfinite` pada `start_time` & `within_gap`, dan `isascii()` pada cek angka negatif.
- `fetch_broll_thumb.py`: tangkap `http.client.HTTPException`, composite alpha RGBA/palette ke putih sebelum JPEG, cek ulang `min_bytes` pasca-konversi JPEG, tolak `--pick`/`key#idx` negatif sebelum `.broll-failed`, rollback terisolasi (`BaseException`), dan amankan penulisan `.broll-failed`.
- `render.mjs`: samakan `kindAt`/`kindOf` dengan `firstFrame()` (fix bug floating-point di `0.8s`/`1.1s`/`1.6s`/`2.1s` @30fps), cek overlap raw & frame tanpa blind spot `-0.001`, jaga `offset` saat satu `start_time` bernilai `"N/A"`, reset `subsCount` pada `--no-subs`, bersihkan `fonts` saat reload skala, dan cek `nb_frames` output MP4.
- `compress_reels.ps1`: pakai `V:0`, utamakan `$env:CLIPPER_PYTHON`, tolak Dolby Vision (`dv_profile`/`DOVI`) dan BT.2020 (`bt2020`/`bt2020-10`/`bt2020-12`), pad dimensi ganjil sebelum `colorspace`, dan gabungkan baris JSON `ffprobe` (`-join`) agar aman di PowerShell 5.1.
- `tools/sync_skills.py` & `install.ps1` & `ci.yml`: default `skills-lock.json` di root workspace saat dijalankan dari `.agents/tools/`, cek exit code `git rev-parse HEAD`, tangkap `shutil.Error`, rollback terisolasi folder+lockfile+indeks, cleanup `finally` aman untuk path 8.3 di PS 5.1, cek syntax PS 5.1 di CI, dan fallback `pwsh`→`powershell.exe` di `integration.py`.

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
