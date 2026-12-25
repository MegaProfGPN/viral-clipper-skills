#!/usr/bin/env python3
"""
Deterministic local word-level transcriber using faster-whisper via FFmpeg PCM pipe.
Avoids Windows PyAV metadata_errors crash and outputs transcript.json and sub_phrases.json.

Usage:
  .venv\\Scripts\\python.exe transcribe_clip.py <input_video> <output_dir> [language] [model_size] [initial_prompt] [--max-gap 0.7]
"""
import argparse
import json
import math
import pathlib
import subprocess
import sys
import time


CONTINUATION_EXACT = {"nya", "nya,", "nya.", "nya?", "nya!"}


def within_gap(end: float, start: float, limit: float) -> bool:
    """Whisper timestamps are stored at millisecond precision."""
    if not math.isfinite(limit):
        return limit > 0
    return round(start * 1000) - round(end * 1000) <= round(limit * 1000)


def is_continuation_token(token: str) -> bool:
    """Return True if token should be attached directly to the previous word."""
    if not token:
        return False
    return (
        (token.startswith("-") and not (token[1:2].isascii() and token[1:2].isdigit()))
        or token.startswith(".")
        or token.startswith(",")
        or token.startswith("%")
        or token in CONTINUATION_EXACT
    )


def merge_continuation_tokens(words: list[dict], max_gap: float = 0.7) -> list[tuple[str, float, float]]:
    """Merge repeated continuation tokens (e.g. '2', '.000', '.000.' -> '2.000.000.')."""
    merged: list[tuple[str, float, float]] = []
    i = 0
    n = len(words)
    while i < n:
        w = words[i]
        text = str(w["text"]).strip()
        start = float(w["start"])
        end = float(w["end"])
        while i + 1 < n:
            nxt = words[i + 1]
            token = str(nxt["text"]).strip()
            if not is_continuation_token(token) or not within_gap(end, float(nxt["start"]), max_gap):
                break
            i += 1
            text += token
            end = max(end, float(nxt["end"]))
        merged.append((text, round(start, 3), round(end, 3)))
        i += 1
    return merged


def build_phrases(
    merged: list[tuple[str, float, float]],
    duration: float,
    max_gap: float = 0.7,
    tail_pad: float = 0.2,
) -> list[dict]:
    """
    Build subtitle phrases from merged word tuples (text, start, end).
    - First phrase starts at its first spoken word (never forced to 0.0).
    - Consecutive phrases are bridged only when silence gap <= max_gap.
    - Otherwise, phrase ends at word_end + tail_pad (clamped to duration and next start).
    """
    if not merged:
        return []

    phrases: list[dict] = []
    cur: list[tuple[str, float, float]] = []
    total = len(merged)

    for idx, item in enumerate(merged):
        text, start, end = item
        cur.append(item)
        should_split = (
            text.endswith((".", "?", "!"))
            or (text.endswith(",") and len(cur) >= 3)
            or len(cur) >= 5
            or idx == total - 1
            or not within_gap(end, merged[idx + 1][1], max_gap)
        )
        if should_split:
            phrases.append({
                "start": round(cur[0][1], 3),
                "end": round(cur[-1][2], 3),
                "words": [[w[0], round(w[1], 3)] for w in cur],
            })
            cur = []

    for idx in range(len(phrases) - 1):
        cur_end = phrases[idx]["end"]
        next_start = phrases[idx + 1]["start"]
        if within_gap(cur_end, next_start, max_gap):
            phrases[idx]["end"] = round(next_start, 3)
        else:
            padded = min(cur_end + tail_pad, next_start)
            if duration > 0:
                padded = min(padded, duration)
            phrases[idx]["end"] = round(padded, 3)

    last_end = phrases[-1]["end"] + tail_pad
    if duration > 0:
        last_end = min(last_end, duration)
    phrases[-1]["end"] = round(last_end, 3)

    return phrases


def format_sub_data_js(phrases: list[dict]) -> str:
    """Serialize subtitle phrases as a file://-safe JS assignment (window.SUBS)."""
    payload = json.dumps(phrases, ensure_ascii=False, indent=2)
    return f"window.SUBS = {payload};\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Local word-level transcriber using faster-whisper via FFmpeg PCM pipe."
    )
    parser.add_argument("input_video", help="Path to input video/audio file")
    parser.add_argument("output_dir", help="Directory to write transcript.json and sub_phrases.json")
    parser.add_argument("language", nargs="?", default="id", help="Language code (default: id)")
    parser.add_argument("model_size", nargs="?", default="small", help="Whisper model size (default: small)")
    parser.add_argument("initial_prompt", nargs="?", default=None, help="Optional initial prompt")
    parser.add_argument(
        "--max-gap",
        type=float,
        default=0.7,
        help="Maximum silence gap (seconds) to bridge between phrases (default: 0.7)",
    )
    parser.add_argument(
        "--tail-pad",
        type=float,
        default=0.2,
        help="Tail padding (seconds) when silence gap exceeds --max-gap (default: 0.2)",
    )
    args = parser.parse_args(argv)
    if any(not math.isfinite(t) or t < 0 for t in (args.max_gap, args.tail_pad)):
        parser.error("--max-gap and --tail-pad must be finite and non-negative")
    return args


def decode_pcm(video_path: pathlib.Path) -> bytes:
    """Align raw PCM to frame zero, including late audio and nonzero video PTS."""
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "V:0",
        "-show_entries", "stream=start_time", "-of", "json", str(video_path),
    ]))
    streams = probe.get("streams", [])
    start = streams[0].get("start_time") if streams else None
    timing = []
    filters = []
    start_sec = None
    if start not in (None, "N/A", ""):
        try:
            candidate = float(start)
            if math.isfinite(candidate):
                start_sec = candidate
        except ValueError:
            pass
    if start_sec is not None:
        timing = ["-copyts"]
        filters.append(f"asetpts=PTS-({start_sec:.9f})/TB")
    filters.append("aresample=16000:async=1:first_pts=0")
    return subprocess.check_output([
        "ffmpeg", "-v", "error", *timing, "-i", str(video_path), "-map", "0:a:0",
        "-af", ",".join(filters), "-ac", "1", "-f", "f32le", "-",
    ])


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    import numpy as np
    from faster_whisper import WhisperModel

    video_path = pathlib.Path(args.input_video)
    out_dir = pathlib.Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    pcm = decode_pcm(video_path)
    audio = np.frombuffer(pcm, dtype=np.float32)
    duration = round(len(audio) / 16000.0, 3)

    model = WhisperModel(args.model_size, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(
        audio,
        language=args.language,
        word_timestamps=True,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=220),
        initial_prompt=args.initial_prompt,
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

    transcript = {
        "duration": duration,
        "fps": 30,
        "engine": f"faster-whisper-{args.model_size}",
        "words": words,
    }
    (out_dir / "transcript.json").write_text(
        json.dumps(transcript, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    merged = merge_continuation_tokens(words, max_gap=args.max_gap)
    phrases = build_phrases(merged, duration=duration, max_gap=args.max_gap, tail_pad=args.tail_pad)

    (out_dir / "sub_phrases.json").write_text(
        json.dumps(phrases, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "sub_data.js").write_text(format_sub_data_js(phrases), encoding="utf-8")
    print(f"OK ({time.time()-t0:.1f}s): {len(words)} words -> {len(phrases)} phrases (sub_phrases.json + sub_data.js) in {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
