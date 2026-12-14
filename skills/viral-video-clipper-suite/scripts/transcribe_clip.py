#!/usr/bin/env python3
"""
Deterministic local word-level transcriber using faster-whisper via FFmpeg PCM pipe.
Avoids Windows PyAV metadata_errors crash and outputs both transcript.json and zero-gap sub_phrases.json.

Usage:
  .venv\\Scripts\\python.exe transcribe_clip.py <input_video> <output_dir> [language] [model_size] [initial_prompt]
"""
import json
import pathlib
import subprocess
import sys
import time
import numpy as np
from faster_whisper import WhisperModel


def main():
    if len(sys.argv) < 3:
        print("Usage: transcribe_clip.py <input_video> <output_dir> [lang=id] [model=small] [prompt]")
        sys.exit(1)

    video_path = pathlib.Path(sys.argv[1])
    out_dir = pathlib.Path(sys.argv[2])
    lang = sys.argv[3] if len(sys.argv) > 3 else "id"
    model_size = sys.argv[4] if len(sys.argv) > 4 else "small"
    prompt = sys.argv[5] if len(sys.argv) > 5 else None
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    pcm = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(video_path),
        "-ar", "16000", "-ac", "1", "-f", "f32le", "-"
    ])
    audio = np.frombuffer(pcm, dtype=np.float32)
    duration = round(len(audio) / 16000.0, 3)

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(
        audio,
        language=lang,
        word_timestamps=True,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=220),
        initial_prompt=prompt,
    )

    words = []
    for seg in segments:
        for w in (seg.words or []):
            txt = w.word.strip()
            if txt:
                words.append({
                    "text": txt,
                    "start": round(float(w.start), 3),
                    "end": round(float(w.end), 3),
                    "prob": round(float(w.probability), 3),
                })

    transcript = {"duration": duration, "fps": 30, "engine": f"faster-whisper-{model_size}", "words": words}
    (out_dir / "transcript.json").write_text(json.dumps(transcript, ensure_ascii=False, indent=2), encoding="utf-8")

    # Merge split hyphen/decimal/suffix tokens & build continuous zero-gap phrases
    merged = []
    i = 0
    while i < len(words):
        w = words[i]
        t, s, e = w["text"], w["start"], w["end"]
        if i + 1 < len(words):
            nxt = words[i + 1]["text"]
            if nxt.startswith("-") or nxt.startswith(".") or nxt in ("nya,", "nya"):
                t = t + nxt
                e = words[i + 1]["end"]
                i += 1
        merged.append((t, s, e))
        i += 1

    phrases, cur = [], []
    for idx, (t, s, e) in enumerate(merged):
        cur.append([t, s, e])
        if t.endswith((".", "?", "!")) or (t.endswith(",") and len(cur) >= 3) or len(cur) >= 5 or idx == len(merged) - 1:
            phrases.append({"start": cur[0][1], "end": cur[-1][2], "words": [[x[0], x[1]] for x in cur]})
            cur = []

    if phrases:
        phrases[0]["start"] = 0.0
        for idx in range(len(phrases) - 1):
            phrases[idx]["end"] = phrases[idx + 1]["start"]
        phrases[-1]["end"] = duration

    (out_dir / "sub_phrases.json").write_text(json.dumps(phrases, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK ({time.time()-t0:.1f}s): {len(words)} words -> {len(phrases)} continuous phrases in {out_dir}")


if __name__ == "__main__":
    main()
