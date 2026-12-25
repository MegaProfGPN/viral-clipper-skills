---
name: viral-video-clipper-suite
description: >-
  Master skill 1 rangkap (Zero-Scan & hemat token) yang menyatukan 82 sub-skill video/clipper (bagian dari bundle 84 skill di `skills/`, plus 5 engine GitHub opsional) lengkap dengan daftar kegunaan masing-masing secara inline, sehingga AI agent tidak perlu memindai ulang folder `.agents/skills/`. Gunakan skill ini kapan pun user ingin membuat, memotong, memperbaiki, memberi subtitle word-synced (`faster-whisper`), B-roll asli, grafik animasi Anti-AI-Slop, backsound + SFX auto-ducking, color grading, ekspor CapCut, atau kompresi video short 9:16 (TikTok / IG Reels / YouTube Shorts).
---

# Viral Video Clipper Suite — Master `SKILL.md` (Zero-Scan / Hemat Token)

> **Aturan Wajib Hemat Token (Zero-Scan):**
> **JANGAN** memindai/list seluruh folder `.agents/skills/` atau `engines/`. Seluruh **82 skill** dan **5 engine GitHub** beserta kegunaannya sudah tercantum lengkap di bawah ini. Cukup pilih 1–3 skill yang paling sesuai dari tabel ini, lalu baca `SKILL.md` sub-skill tersebut **hanya jika** butuh detail flag atau script spesifiknya.

---

## 1. Alur Cepat Produksi Clipper 9:16 (Anti-AI-Slop)

1. **Unduh & Cari Momen Viral (Ingest):** Ambil metadata + subtitle dulu via `yt-dlp`, pilih momen terbaik, lalu unduh hanya potongan terpilih 1080p (`--download-sections`) → `raw_clip.mp4`.
2. **Cut, Crop 9:16 & Base 30fps:**
   - Cek framing: `ffmpeg-skill/scripts/look.py raw_clip.mp4 -o raw_sheet.png --safe reels`
   - Potong tepat: `ffmpeg-skill/scripts/cut.py raw_clip.mp4 --start <S> --end <E> -o 01_cut.mp4`
   - Reframe 9:16: `ffmpeg-skill/scripts/fit.py 01_cut.mp4 --aspect 9:16 --fit crop --width 1080 --height 1920 -o 02_9x16.mp4` (tambahkan `--crop-x` atau `--crop-path` untuk multi-speaker)
   - Normalisasi & 30fps: `ffmpeg-skill/scripts/loudness.py 02_9x16.mp4 -I -14 --tp -1.0 -o 03_loud.mp4` → conform 30fps CFR (`talk_30fps.mp4`).
3. **Transkripsi & Data Subtitle:** Jalankan [scripts/transcribe_clip.py](./scripts/transcribe_clip.py) (`faster-whisper` via FFmpeg PCM pipe, bebas bug PyAV Windows) untuk menghasilkan `transcript.json`, `sub_phrases.json`, dan `sub_data.js` (`window.SUBS`) dengan penyambungan jeda terkendali (`--max-gap 0.7`).
4. **B-Roll Asli:** Jalankan [scripts/fetch_broll_thumb.py](./scripts/fetch_broll_thumb.py) untuk memilih kandidat (judul/channel/URL), mengunduh thumbnail nyata (`> 15000` byte), dan menulis `assets/broll_meta.json` + `assets/broll_data.js` (identifier JS aman, bebas *canvas taint*).
5. **Mix Backsound & SFX:** Campur musik instrumental lo-fi (low-pass ≤1800 Hz) + SFX *whoosh/pop* tersinkron ucapan dengan FFmpeg `sidechaincompress` → `-14 LUFS`, `-1.0 dBTP` (`talk_mixed.mp4`).
6. **Komposisi & Render Anti-AI-Slop:** Gunakan template [templates/subtitled.html](./templates/subtitled.html) (memuat `sub_data.js` dan `assets/broll_data.js` bila ada) bersama kertas arsip `#EAE2D3`, `Rough.js` (line-boil 6 Hz), dan easing `power4`. Validasi dengan `node scripts/render.mjs page.html --check` & `--stills` (memeriksa B-roll + lapisan subtitle terhadap `FACE` dan batas frame), lalu render `film_master.mp4`.
7. **Kompresi & Verifikasi Akhir:** Kompres ke ~15–20 MB via [scripts/compress_reels.ps1](./scripts/compress_reels.ps1) (mengutamakan `.venv\Scripts\python.exe` dan menjalankan `ffmpeg-skill/scripts/check.py <out.mp4> --platform reels --json-brief`), lalu cek visual akhir dengan `ffmpeg-skill/scripts/look.py`.

**Kontrak Environment Windows:**
- FFmpeg: prepended dari `$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Gyan.FFmpeg*\...\bin`.
- Python: selalu gunakan `.venv\Scripts\python.exe` (`faster-whisper`, `yt-dlp`, `pysrt`, `numpy`, `pyyaml`).
- Node: `playwright-core`, `roughjs`, dan Chrome lokal sudah terpasang.

**Helper & Referensi Internal (baca hanya jika perlu):**
- Playbook Anti-AI-Slop: [references/anti-ai-slop-playbook.md](./references/anti-ai-slop-playbook.md)
- Spesifikasi Audio & Subtitle Word-Synced: [references/audio-subtitle-specs.md](./references/audio-subtitle-specs.md)
- Panduan 5 Engine Clipper Opsional (`engines/`): [references/clipper-engines.md](./references/clipper-engines.md)

---

## 2. Daftar Lengkap 82 Skill & Kegunaannya (Zero-Scan Index)

*(Path setiap skill: `.agents/skills/<nama-skill>/SKILL.md`)*

### A. Ingest, Auto-Clipper & Talking-Head Cut (16 Skill)
1. `youtube-clipper` — Unduh video & subtitle YouTube (`yt-dlp`), pecah chapter semantik, potong & burn subtitle.
2. `shorts` (`engines/claude-shorts`) — Clipper interaktif longform→shortform, skor viralitas segmen, Remotion captions (Bold/Bounce/Clean).
3. `clipsai` (`engines/clipsai`) — Segmentasi topik NLP (TextTiling + BERT) & active-speaker 9:16 reframing (Pyannote).
4. `youtube-shorts-generator` (`engines/AI-Youtube-Shorts-Generator`) — Ranking highlight viral 0–100 (hook/emosi/konflik/quote) + auto-crop vertikal.
5. `openshorts` (`engines/openshorts`) — Clipper full-stack (Docker/API/MCP) dengan face-tracking, restyle caption & auto-publish sosmed.
6. `moneyprinterturbo-video` (`engines/MoneyPrinterTurbo`) — Buat video short/faceless otomatis dari topik/skrip + stock footage Pexels/Pixabay.
7. `video-editing` — Alur editing AI end-to-end (cutting, pacing, struktur narasi, polish).
8. `openchatcut` — Kontrol editor video lokal OpenChatCut (timeline multi-track, transkrip, MCP).
9. `super-video-maker` — Orkestrasi produksi video AI multi-engine (HeyGen, b-roll, Remotion, HyperFrames, FFmpeg, musik).
10. `chengfeng-cut` — Deteksi & hapus otomatis salah ucap/gagap (*stutter*), *filler words*, dan jeda kosong video talking-head.
11. `chengfeng-subtitle` — Sinkronisasi subtitle pasca-cut dari buku potongan (*ledger*) + koreksi kamus istilah.
12. `chengfeng-visual` — Pasang overlay HTML animasi / sorotan / zoom-in yang terikat ke tiap baris subtitle.
13. `chengfeng-export` — Render & burn-in seluruh potongan, zoom, subtitle, dan layer visual ke MP4 final.
14. `chengfeng-videocut-workbench` — Operasi timeline kerja (geser, split, ganti/hapus overlay & ubah rasio kanvas).
15. `chengfeng-check-updates` — Cek kesiapan & pembaruan environment/runtime `chengfeng-videocut`.
16. `chengfeng-report-bug` — Laporkan bug runtime `chengfeng-videocut` secara terstruktur.

### B. FFmpeg Lokal, Color Grading & CapCut/NLE (4 Skill)
17. `ffmpeg-skill` — 40+ script FFmpeg deterministik lokal (`cut.py`, `crop.py`, `fit.py`, `loudness.py`, `caption.py`, `audio.py`, `look.py`, `check.py`, `export.py`).
18. `color-grading` — Eksekusi color grading deterministik (LUT `.cube`, HDR→SDR tone-mapping, white balance, legalize, match camera, ACES/OCIO).
19. `color-grading-finishing` — Arahan kreatif *color finishing*, *shot matching*, proteksi warna kulit (*skin-tone*), dan QC warna.
20. `capcut-edit` — Baca & tulis langsung draft proyek **CapCut Desktop Free / JianYing** (subtitle, timing, speed, volume, keyframe Ken Burns).

### C. Subtitle Word-Synced, Transkripsi & Caption Viral (3 Skill)
21. `faster-whisper` — Speech-to-text lokal super cepat (`word_timestamps=True` + VAD) untuk subtitle word-synced.
22. `tiktok-captions` — Pola hook, SEO caption, safe-zone 9:16, dan ritme baca khusus TikTok/Reels.
23. `remotion-captions` — Transkripsi, tampilan, dan animasi karaoke caption per-kata di Remotion.

### D. B-Roll Asli & Overlay Talking-Head (4 Skill)
24. `find-broll` — Metodologi sourcing B-roll nyata (thumbnail asli, screenshot berita/tweet, cuplikan autentik, kredit sumber, anti-pad).
25. `talking-head-b-roll` — Engine HTML Canvas + `render.mjs` (Playwright → FFmpeg), validasi otomatis `--check` (`FACE`, cover opaque, jeda kata) & render alpha/MP4.
26. `lower-thirds` — Buat lower-third / name strap / corner bug transparan (WebM alpha / ProRes 4444).
27. `media-use` — Pengadaan & pengolahan aset media (musik, SFX, gambar, ikon, cutout, color look, voiceover, mixing).

### E. Backsound, SFX & Audio Mastering (4 Skill)
28. `soundtrack` — Sintesis backsound bebas copyright (Web Audio/WAV) yang sinkron dengan ritme potongan video.
29. `add-sfx` — Penempatan efek suara transisi (`@remotion/sfx`: whoosh, pop, click, impact) tepat di frame aksi.
30. `openverse-sfx` — Pencarian SFX & audio bebas royalti CC0/CC-BY dari Openverse + beat-grid & mastering -16/-14 LUFS.
31. `audio-mixing-mastering` — Standar mixing vokal vs musik (*sidechain auto-ducking*), EQ kejernihan suara, target loudness LUFS & true-peak QC.

### F. Anti-AI-Slop Direction, Motion Craft & Hand-Drawn (12 Skill)
32. `no-slop-motion` — Aturan *10-gate* anti-template AI (buang grid kartu generik/neon gelap, bangun narasi & aset nyata).
33. `motion-doctrine` — Hukum kontinuitas gerak lintas-scene (*vector law*, satu arah arus, *carrier*, larangan *idle wobble*).
34. `cut-the-curve` — Katalog 5 teknik transisi *velocity-matched* (`zoom-through`, `inverse-zoom`, `cut-the-curve`, `waterfall`, `rack-focus`) + `power4` easing.
35. `seam-craft` — Pengamanan komposit transisi antar-scene agar bebas kedip/flash putih.
36. `hand-drawn-diagrams` — Diagram, panah, lingkaran, dan arsiran bergaya goresan tangan/spidol organik (`Rough.js` / Excalidraw).
37. `motion-art-direction` — Penentuan bahasa gerak, ritme, hierarki visual, dan konsistensi antar-shot.
38. `animation-principles` — Pemilihan kurva easing, overshoot, bounce, stagger, dan sinkronisasi gerak ke beat.
39. `animation-basics` — 12 prinsip dasar animasi dan panduan timing natural.
40. `video-motion-graphics` — Standar motion graphics broadcast, title, explainer, dan komposisi ala After Effects/Premiere.
41. `motion-effects` — 16 efek UI/produk/data/tipografi looping 8 detik berbasis HTML (`chart morph`, `masked type`, `elastic type`, `glass focus`, dll).
42. `reference-to-motion` — Pecah video referensi (reel/iklan) jadi breakdown gerak & prompt/kode scene-by-scene.
43. `cinematic-camera` — Sistem kamera kontinu sinematik di Remotion dengan aturan anti-neon & QA frame pertama.

### G. Remotion Video Suite (14 Skill)
44. `remotion-best-practices` — Router utama best practice Remotion.
45. `remotion-create` — Inisialisasi proyek video Remotion baru.
46. `remotion-markup` — Pola konten, animasi, dan efek di komponen React Remotion.
47. `remotion-elements` — Pasang komponen siap pakai (judul, background, chart, caption) via `npx remotion elements`.
48. `remotion-interactivity` — Struktur markup agar layer/timing bisa diedit interaktif di Remotion Studio.
49. `remotion-multimedia` — Pemrosesan durasi, dimensi, dan media video/audio di Remotion.
50. `remotion-maps` — Animasi peta & rute geografis di Remotion.
51. `remotion-render` — Render MP4, still image, video transparan, atau ekspor timeline OpenTimelineIO.
52. `remotion-studio` — Preview & debugging komposisi di Remotion Studio.
53. `remotion-video` — Pembuatan video data-driven/programatik React dengan `useCurrentFrame`/`spring`/`interpolate`.
54. `remotion-saas` — Integrasi Remotion Player & rendering ke aplikasi web/SaaS.
55. `remotion-docs` — Pencarian dokumentasi resmi Remotion.
56. `remotion-upgrade` — Upgrade versi paket Remotion.
57. `remotion-license` — Informasi lisensi & manajemen member Remotion.

### H. HyperFrames Suite & Block Animasi Siap Pakai (15 Skill)
58. `hyperframes` — Framework render HTML/CSS/JS menjadi MP4 untuk launch film, explainer, title card, dan klip vertikal.
59. `hyperframes-cli` — CLI scaffold, inspeksi frame, edit timeline, preview, dan render HyperFrames.
60. `hyperframes-registry` — Katalog ~450 block siap pakai (CRT scanlines, glitch, film grain, chart, kinetic type, transisi).
61. `reverse-any-video` — Rekonstruksi/remake video apa pun menjadi proyek HyperFrames yang bisa diedit frame-by-frame.
62. `style-sampling` — Buat episode baru mengikuti gaya proven (Collage Explainer, Finance, Science, 3D Brand, True Crime).
63. `remotion-to-hyperframes` — Migrasi kode/render dari Remotion, Motion Canvas, Lottie, Manim, atau After Effects ke HyperFrames.
64. `slideshow` — Presentasi live interaktif dengan fragment reveal & speaker notes (`hyperframes present`).
65. `figma` — Impor desain, brand token, dan frame Figma ke animasi HyperFrames.
66. `canopy-part-title` — Block title: daun menyapu frame dan terbuka menampilkan headline.
67. `code-slice-hero` — Block title: grid permukaan terbalik sel demi sel mengungkap headline kedua.
68. `cuboid-carousel` — Block carousel 3D: rangkaian kuboid bergelombang untuk showcase konten.
69. `frost-sequence-camera-orbit` — Block 3D: kamera orbit mengikuti logo es pecah lalu membentuk teks.
70. `glass-shard-title` — Block title: pecahan kaca terbang menembus kabut menyusun headline.
71. `orbit-card` — Block 3D: kartu fitur mengorbit bola titik dengan gerak kamera Blender.
72. `wireframe-portal-title` — Block title: portal wireframe terbuka lalu huruf berubah ke frasa kedua.

### I. Explainer Berbasis Kode, Grafik Data, Manim & Motion Canvas (10 Skill)
73. `javascript-animation` — Animasi 100% digambar di HTML Canvas (tanpa aset gambar) dengan render MP4 deterministik.
74. `animated-infographic` — Infografis animasi berurutan (ikon, statistik, counter angka, konektor alur).
75. `chart-animation` — Visualisasi data bergerak (bar chart race, CSV→video, grafik tren, ranking angka).
76. `explainer-video` — Produksi video explainer 30–90 detik (skrip → storyboard → narasi → sinkronisasi caption).
77. `repo-launch-video` — Video demo/rilis 15–30 detik otomatis dari isi README/kode sebuah repositori software.
78. `manim-composer` — Perencanaan adegan (*scenes.md*) untuk video edukasi/sains ala 3Blue1Brown sebelum coding Manim.
79. `manimce-best-practices` — Best practice coding animasi Python dengan Manim Community Edition (`from manim import *`).
80. `manimgl-best-practices` — Best practice animasi OpenGL interaktif dengan ManimGL (`from manimlib import *`).
81. `motion-canvas` — Framework animasi 2D TypeScript (generator, signal, ref, kamera, transisi) dengan live preview.
82. `motion-canvas-agent` — Otomasi kontrol editor Motion Canvas (seek, screenshot, inspeksi scene graph, render via HTTP API).
