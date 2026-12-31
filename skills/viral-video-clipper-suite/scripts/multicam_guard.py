#!/usr/bin/env python3
"""
Cut-aware multicam shot segmentation & cut-boundary empty-frame audit guard.

Prevents the two classic 16:9 -> 9:16 multicam reframing bugs:
  1. Empty-wall / off-speaker frames caused by merging or absorbing a short
     real camera cutaway (e.g. a 0.5s reaction shot) into the previous
     camera's crop box.
  2. 1-2 frame empty-wall flashes at camera transitions caused by temporal
     majority smoothing across hard cuts or floating-point `trim=start:end`
     rounding drift.

Zero mandatory third-party dependencies (stdlib-only core; optional Pillow
for rendering the `(cut-1, cut, cut+1)` QA contact sheet).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Callable, Iterable, Sequence


def find_hard_cuts(
    frame_diffs: Sequence[float],
    threshold: float = 15.0,
) -> list[int]:
    """Return 1-based frame indices where visual hard cuts occur.

    `frame_diffs[k]` is the mean absolute pixel difference between frame `k`
    and frame `k + 1` (so length is `max(0, num_frames - 1)`). A diff strictly
    above `threshold` marks a hard cut starting at frame index `k + 1`.
    """
    if threshold <= 0:
        raise ValueError("threshold must be > 0")
    return [i + 1 for i, d in enumerate(frame_diffs) if d > threshold]


def segment_cut_aware_shots(
    frame_labels: Sequence[str],
    hard_cuts: Iterable[int],
) -> list[dict]:
    """Partition frames on true hard cuts and vote per continuous shot.

    - Never blurs or smooths labels across a hard-cut boundary.
    - Eliminates isolated 1-2 frame classifier wobbles *inside* a single
      continuous camera shot via per-shot majority vote.
    - Never absorbs a short true camera cutaway into a neighboring shot if its
      majority camera label differs (preventing wrong-side crop empty walls).
    - Merges adjacent segments *only* when they share the exact same camera.
    """
    n = len(frame_labels)
    if n == 0:
        return []

    cut_set = {c for c in hard_cuts if 0 < c < n}
    boundaries = [0, *sorted(cut_set), n]

    shots: list[dict] = []
    for a, b in zip(boundaries[:-1], boundaries[1:]):
        votes = Counter(frame_labels[a:b])
        cam = votes.most_common(1)[0][0]
        if shots and shots[-1]["cam"] == cam:
            shots[-1]["end_f"] = b
        else:
            shots.append({"cam": cam, "start_f": a, "end_f": b})
    return shots


def validate_shot_coverage(shots: Sequence[dict], total_frames: int) -> list[str]:
    """Verify exact contiguous `[0..total_frames)` integer frame coverage."""
    errs: list[str] = []
    if total_frames <= 0:
        return ["total_frames must be > 0"]
    if not shots:
        return ["shots list is empty"]

    expected = 0
    for idx, s in enumerate(shots):
        a = s.get("start_f")
        b = s.get("end_f")
        cam = s.get("cam")
        if not isinstance(a, int) or not isinstance(b, int):
            errs.append(f"shots[{idx}] start_f/end_f must be integers")
            continue
        if not cam or not isinstance(cam, str):
            errs.append(f"shots[{idx}] missing valid cam label")
        if b <= a:
            errs.append(f"shots[{idx}] has end_f ({b}) <= start_f ({a})")
        if a != expected:
            errs.append(
                f"shots[{idx}] starts at {a}, expected contiguous {expected}"
            )
        expected = b

    if expected != total_frames:
        errs.append(
            f"shots end at frame {expected}, expected total_frames {total_frames}"
        )
    return errs


def build_frame_exact_trim_filter(
    shots: Sequence[dict],
    crop_map: dict[str, str],
    total_frames: int | None = None,
) -> str:
    """Build an FFmpeg filtergraph using integer `trim=start_frame:end_frame`.

    Requires an input stream conformed to constant frame rate (CFR) first so
    integer frame indices map 1:1 with the detected hard-cut boundaries.
    """
    if not shots:
        raise ValueError("shots list cannot be empty")
    if total_frames is not None:
        errs = validate_shot_coverage(shots, total_frames)
        if errs:
            raise ValueError("; ".join(errs))

    parts: list[str] = []
    labels: list[str] = []
    for i, s in enumerate(shots):
        cam = s["cam"]
        if cam not in crop_map:
            raise KeyError(f"Unknown camera label '{cam}' not in crop_map")
        a, b = int(s["start_f"]), int(s["end_f"])
        if b <= a:
            raise ValueError(f"Invalid frame span [{a}, {b}) for shots[{i}]")
        crop_chain = crop_map[cam].strip().strip(",")
        parts.append(
            f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS,"
            f"{crop_chain},setsar=1[v{i}]"
        )
        labels.append(f"[v{i}]")

    concat = "".join(labels) + f"concat=n={len(labels)}:v=1:a=0,format=yuv420p[vout]"
    return ";".join(parts) + ";" + concat


def cut_boundary_indices(shots: Sequence[dict], total_frames: int) -> list[tuple[int, int, int]]:
    """Return `(cut-1, cut, cut+1)` clamped frame triples for every cut."""
    triples: list[tuple[int, int, int]] = []
    if total_frames <= 0:
        return triples
    last = total_frames - 1
    for s in shots[1:]:
        cf = int(s["start_f"])
        triples.append((max(0, cf - 1), min(last, cf), min(last, cf + 1)))
    return triples


def audit_frames(
    frames: Sequence,
    is_empty_frame: Callable[[object], bool],
) -> list[int]:
    """Return list of frame indices flagged as empty/off-speaker."""
    return [i for i, fr in enumerate(frames) if is_empty_frame(fr)]


def _decode_rgb_frames(
    video_path: Path, width: int, height: int
) -> list[bytes]:
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(video_path),
        "-vf", f"scale={width}:{height}",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    assert proc.stdout is not None
    frame_bytes = width * height * 3
    frames: list[bytes] = []
    while True:
        buf = proc.stdout.read(frame_bytes)
        if len(buf) < frame_bytes:
            break
        frames.append(buf)
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg exited with code {rc} decoding {video_path}")
    return frames


def render_cut_boundary_sheet(
    rgb_frames: Sequence[bytes],
    width: int,
    height: int,
    shots: Sequence[dict],
    out_path: Path,
    fps: float = 30.0,
) -> Path:
    """Save a `(cut-1, cut, cut+1)` visual QA contact sheet for every cut."""
    from PIL import Image, ImageDraw

    triples = cut_boundary_indices(shots, len(rgb_frames))
    if not triples:
        raise ValueError("No camera cuts found in shots to render")

    header_h = 22
    sheet = Image.new("RGB", (3 * width, len(triples) * (height + header_h)), (14, 15, 20))
    draw = ImageDraw.Draw(sheet)

    for row, triple in enumerate(triples):
        for col, (idx, tag) in enumerate(zip(triple, ("-1f", "CUT", "+1f"))):
            im = Image.frombytes("RGB", (width, height), rgb_frames[idx])
            x = col * width
            y = row * (height + header_h)
            sheet.paste(im, (x, y + header_h))
            label = f"f={idx} ({idx / fps:.2f}s) {tag}"
            color = (255, 212, 0) if tag == "CUT" else (200, 205, 215)
            draw.text((x + 6, y + 4), label, fill=color)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=90)
    return out_path


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Render (cut-1, cut, cut+1) QA contact sheet for multicam 9:16 renders."
    )
    p.add_argument("--input", required=True, help="Path to rendered 9:16 CFR MP4.")
    p.add_argument("--shots-json", required=True, help="JSON list of {cam, start_f, end_f}.")
    p.add_argument("--cut-sheet", required=True, help="Output JPEG path for cut-boundary QA.")
    p.add_argument("--fps", type=float, default=30.0, help="Frame rate (default: 30).")
    p.add_argument("--tile-width", type=int, default=180, help="QA tile width (default: 180).")
    p.add_argument("--tile-height", type=int, default=320, help="QA tile height (default: 320).")
    return p.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    shots = json.loads(Path(args.shots_json).read_text(encoding="utf-8"))
    frames = _decode_rgb_frames(Path(args.input), args.tile_width, args.tile_height)
    errs = validate_shot_coverage(shots, len(frames))
    if errs:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    out = render_cut_boundary_sheet(
        frames, args.tile_width, args.tile_height, shots, Path(args.cut_sheet), fps=args.fps
    )
    print(f"Wrote cut-boundary QA sheet ({len(shots) - 1} cuts): {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
