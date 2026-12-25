# Word-Synced Subtitles, Audio Mixing & Delivery Specifications

Consolidated technical rules from `faster-whisper`, `soundtrack`, `add-sfx`, `openverse-sfx`, `audio-mixing-mastering`, `tiktok-captions`, `remotion-captions`, and `ffmpeg-skill`.

---

## 1. Local Word-Level Alignment (`faster-whisper`)

- **Why not YouTube `json3`/`vtt`?** Auto-captions drift 150–400 ms on fast speech and colloquial Indonesian.
- **Windows PyAV workaround:** PyAV 19.x raises `TypeError: open() got an unexpected keyword argument 'metadata_errors'` inside `faster_whisper.decode_audio`. Always decode to 16 kHz mono `float32` PCM via FFmpeg pipe and pass the NumPy array directly to `WhisperModel.transcribe(...)` (implemented in `scripts/transcribe_clip.py`).
- **Recommended settings:** `WhisperModel("small", device="cpu", compute_type="int8")`, `language="id"` (or target language), `word_timestamps=True`, `vad_filter=True`, `initial_prompt` seeded with proper nouns & numbers.
- **Phrase Bridging & Continuation Rules (`transcribe_clip.py`):**
  - Merge repeated continuation tokens (`"2"`, `".000"`, `".000."` → `"2.000.000."`; hyphen/suffix chains).
  - First phrase starts when the first word is spoken (never forced to `0.0`).
  - Bridge consecutive phrases only when the silence gap is `<= --max-gap` (default `0.7s`); otherwise end at `word_end + 0.2s` (clamped to clip duration).
  - Emit `transcript.json`, `sub_phrases.json`, and `sub_data.js` (`window.SUBS`) for `file://` HTML rendering.

---

## 2. Lapisan Subtitle di `SUITE/scripts/render.mjs`

Gunakan [scripts/render.mjs](../scripts/render.mjs) (salinan terisolasi dari `talking-head-b-roll/scripts/render.mjs`, tanpa mengubah skill upstream) bersama [templates/subtitled.html](../templates/subtitled.html):

1. `transcribe_clip.py` menulis `sub_data.js` (`window.SUBS = [...]`) yang dimuat langsung di `file://` oleh `templates/subtitled.html`.
2. Fungsi `window.drawSubtitles(frame)` memakai clock tepat `frame / FPS` (tanpa `VISUAL_LEAD_FRAMES`) dan dipanggil oleh `SUITE/scripts/render.mjs` pada **semua frame** (termasuk rentang *speaker-only*).
3. `window.SCENES` tetap berisi daftar scene B-roll asli — `render.mjs --check` memvalidasi B-roll dan lapisan subtitle secara terpisah (cover opaque, overlay & subtitle tidak menutupi `FACE`, dan teks tidak keluar frame).

---

## 3. Backsound, SFX & Sidechain Auto-Ducking

- **Music bed:** warm, unobtrusive instrumental (e.g., lo-fi Rhodes chords at 90–96 BPM), low-pass filtered at `~1800 Hz` so vocal frequencies (`2–4 kHz`) stay 100% crisp.
- **SFX cues:** place soft *paper-whoosh* (~200 ms) on B-roll cover transitions and warm *marimba/woodblock pops* (~70 ms, rising pitch on escalations) locked to `faster-whisper` word timestamps.
- **FFmpeg sidechain ducking + loudness master (`-14 LUFS`, `-1.0 dBTP`):**
  ```powershell
  ffmpeg -v error -y -i talk_30fps.mp4 -i bgm.wav -i sfx.wav `
    -filter_complex "[0:a]asplit=2[v1][v2];[1:a]lowpass=f=1800,volume=-16dB[bgm0];[bgm0][v2]sidechaincompress=threshold=0.015:ratio=6:attack=35:release=320:makeup=1[bgm_duck];[2:a]volume=-10dB[sfx0];[v1][bgm_duck][sfx0]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14.0:TP=-1.0:LRA=11.0[aout]" `
    -map 0:v:0 -map "[aout]" -c:v copy -c:a aac -b:a 192k -ar 44100 -movflags +faststart talk_mixed.mp4
  ```

---

## 4. Platform Delivery & Compact Export Targets

- **Resolution & Aspect:** `1080×1920` (`9:16`), `30 fps` CFR, `H.264 High`, `yuv420p`, `bt709`, `+faststart`.
- **Audio:** AAC stereo `44.1 kHz` / `192 kbps`, `-14.0 ± 1.0 LUFS`, True Peak `<= -1.0 dBTP`.
- **Mobile Upload Size:** Film grain + CRF 18 produces ~100 MB/min masters. Always run `scripts/compress_reels.ps1` (`-preset slow -crf 24 -maxrate 3500k -bufsize 7000k -c:a copy`) to deliver a crisp **~15–20 MB** file, and verify with `ffmpeg-skill/scripts/check.py --platform reels`.
