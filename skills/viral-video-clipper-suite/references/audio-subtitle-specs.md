# Word-Synced Subtitles, Audio Mixing & Delivery Specifications

Consolidated technical rules from `faster-whisper`, `soundtrack`, `add-sfx`, `openverse-sfx`, `audio-mixing-mastering`, `tiktok-captions`, and `ffmpeg-skill`.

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

## 2. Subtitle Layer in `SUITE/scripts/render.mjs`

Use [scripts/render.mjs](../scripts/render.mjs) (isolated local copy derived from `talking-head-b-roll/scripts/render.mjs`, leaving upstream skills untouched) together with [templates/subtitled.html](../templates/subtitled.html):

1. `transcribe_clip.py` writes `sub_data.js` (`window.SUBS = [...]`), loaded directly over `file://` by `templates/subtitled.html`.
2. `window.drawSubtitles(frame)` runs on the exact `frame / FPS` clock (without `VISUAL_LEAD_FRAMES`) and is invoked by `SUITE/scripts/render.mjs` on **every frame** (including speaker-only stretches).
3. `window.SCENES` holds the original B-roll scenes — `render.mjs --check` validates B-roll and the subtitle layer separately (opaque covers, overlays and subtitles clear of `FACE`, and text kept inside frame bounds).

---

## 3. Backsound, SFX & Sidechain Auto-Ducking

- **Music bed:** warm, unobtrusive instrumental (e.g., lo-fi Rhodes chords at 90–96 BPM), low-pass filtered at `~1350–1450 Hz` (`volume=-26dB`) so vocal frequencies (`2–4 kHz`) stay 100% crisp and never sound muffled or faint.
- **SFX cues:** place soft *paper-whoosh* (~200 ms) on B-roll cover transitions and warm *marimba/woodblock pops* (~70 ms, rising pitch on escalations) locked to `faster-whisper` word timestamps (`volume=-14dB`).
- **Vocal-first loudness & clarity (avoid single-pass `loudnorm` attenuation!):**
  Single-pass `loudnorm` on hot stream recordings (`0 dBTP`) can over-attenuate the entire mix down to `-18 dB mean / -7.8 dB peak`, making speech sound faint on mobile speakers. Always:
  1. Cut rumble & mud and lift vocal clarity: `highpass=f=90,equalizer=f=300:t=q:w=1.4:g=-2.0,equalizer=f=3200:t=q:w=1.1:g=3.5`.
  2. Smoothly balance speaker vs game dialogue: `dynaudnorm=f=150:g=9:m=5:s=8`, followed by calibrated headroom trim (e.g. `volume=-6.2dB` for hot streams) and `alimiter=limit=-1.2dB:attack=5:release=50:level=false` — OR run **two-pass `loudnorm`** (`linear=true` using Pass 1 measured JSON values) when exact linear matching is needed.
  3. Mix sidechain-ducked BGM (`threshold=0.012:ratio=10:attack=20:release=260`) + SFX so speech stays dominant.
  4. Verify with `ebur128` + `volumedetect` that final loudness lands around **`-13.0 to -14.0 LUFS`** (passing Reels `-14 ± 2 LUFS`), True Peak **`<= -1.0 dBTP`**, and speaker + game dialogue are balanced.
- **Target-language subtitle consistency:** Always translate foreign game/NPC cutscene dialogue into the clip's main language (e.g., Indonesian) while keeping the exact word-synced timestamps, consistent colloquial spelling (e.g., `nggak` instead of mixing `ga`/`nggak`), and clean phrasing without dangling commas. Never let raw English NPC subtitles slip unexpectedly over an Indonesian edit.

---

## 4. Platform Delivery & Compact Export Targets

- **Resolution & Aspect:** `1080×1920` (`9:16`), `30 fps` CFR, `H.264 High`, `yuv420p`, `bt709`, `+faststart`.
- **Audio:** AAC stereo `44.1 kHz` / `192 kbps`, `-14.0 ± 1.0 LUFS`, True Peak `<= -1.0 dBTP`.
- **Mobile Upload Size:** Film grain + CRF 18 produces ~100 MB/min masters. Always run `scripts/compress_reels.ps1` (`-preset slow -crf 24 -maxrate 3500k -bufsize 7000k -c:a copy`; output size depends on duration and visual complexity, up to ~26 MB/min video at the `3500k` cap before audio), and verify with `ffmpeg-skill/scripts/check.py --platform reels`.
