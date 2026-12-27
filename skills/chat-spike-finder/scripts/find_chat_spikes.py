#!/usr/bin/env python3
"""
Pure-stdlib chat spike detector for livestream VOD highlight discovery.

Supports:
  - xenova/chat-downloader JSON array (time_in_seconds + message)
  - lay295/TwitchDownloader JSON object (comments[].content_offset_seconds + message.body)
  - yt-dlp live_chat JSONL (replayChatItemAction.videoOffsetTimeMsec)
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import sys
from collections import Counter


DEFAULT_KEYWORDS = (
    "clip", "clipped", "pog", "poggers", "lmao", "lmfao", "kekw", "lul",
    "omg", "wtf", "bro", "nah", "insane", "crazy", "clutch", "fail", "rip",
    "gg", "wkwk", "ngakak", "gila", "anjir", "mantap", "parah", "kocak",
)


def fmt_time(sec: float) -> str:
    sec = max(0, int(round(sec)))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def extract_yt_runs(msg_obj: dict) -> str:
    runs = msg_obj.get("runs") or []
    parts: list[str] = []
    for r in runs:
        if "text" in r:
            parts.append(str(r["text"]))
        elif "emoji" in r:
            shortcuts = r["emoji"].get("shortcuts") or []
            if shortcuts:
                parts.append(str(shortcuts[0]))
    return "".join(parts)


def load_messages(path: pathlib.Path) -> tuple[str, list[tuple[float, str]]]:
    raw = path.read_text(encoding="utf-8-sig", errors="replace").strip()
    if not raw:
        return "empty", []

    # Try standard JSON first (chat-downloader or TwitchDownloader)
    try:
        data = json.loads(raw)
        if isinstance(data, dict) and isinstance(data.get("comments"), list):
            msgs: list[tuple[float, str]] = []
            for c in data["comments"]:
                t = c.get("content_offset_seconds")
                if t is None:
                    continue
                body = (c.get("message") or {}).get("body", "")
                msgs.append((float(t), str(body)))
            return "twitchdownloader", msgs
        if isinstance(data, list):
            msgs = []
            for item in data:
                if not isinstance(item, dict):
                    continue
                t = item.get("time_in_seconds")
                if t is None:
                    continue
                msgs.append((float(t), str(item.get("message", ""))))
            return "chat-downloader", msgs
    except json.JSONDecodeError:
        pass

    # Fallback: yt-dlp JSONL live_chat format
    msgs = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        action = obj.get("replayChatItemAction") or {}
        offset_ms = action.get("videoOffsetTimeMsec")
        if offset_ms is None:
            continue
        for act in action.get("actions") or []:
            if not isinstance(act, dict):
                continue
            item = ((act.get("addChatItemAction") or {}).get("item") or {})
            renderer = (
                item.get("liveChatTextMessageRenderer")
                or item.get("liveChatPaidMessageRenderer")
                or {}
            )
            message = renderer.get("message")
            if isinstance(message, dict):
                msgs.append((float(offset_ms) / 1000.0, extract_yt_runs(message)))
    return "yt-dlp-live-chat", msgs


def find_spikes(
    msgs: list[tuple[float, str]],
    window: int,
    z_thresh: float,
    min_msgs: int,
    pad_before: int,
    pad_after: int,
    merge_gap: int,
    top_n: int,
    keywords: tuple[str, ...],
    duration: float | None = None,
) -> list[dict]:
    if not msgs:
        return []

    kw_re = re.compile(
        r"\b(?:" + "|".join(re.escape(k) for k in keywords if k) + r")\b",
        re.IGNORECASE,
    ) if keywords else None

    bins: Counter[int] = Counter()
    kw_bins: Counter[int] = Counter()
    samples: dict[int, list[str]] = {}
    max_t = 0.0

    for t, text in msgs:
        if not math.isfinite(t) or t < 0 or (duration is not None and t >= duration):
            continue
        max_t = max(max_t, t)
        b = int(t // window)
        bins[b] += 1
        is_kw = bool(kw_re and text and kw_re.search(text))
        if is_kw:
            kw_bins[b] += 1
        if text:
            clean = " ".join(text.split())[:100]
            if clean:
                bucket = samples.setdefault(b, [])
                if is_kw:
                    # Prioritize hype/keyword messages at the front of the preview bucket
                    bucket.insert(0, clean)
                    del bucket[3:]
                elif len(bucket) < 3:
                    bucket.append(clean)

    num_bins = int(max_t // window) + 1
    counts = [bins.get(i, 0) for i in range(num_bins)]
    mean = sum(counts) / num_bins
    var = sum((c - mean) ** 2 for c in counts) / num_bins
    stdev = max(math.sqrt(var), 1.0)

    hot: list[dict] = []
    for i, c in enumerate(counts):
        z = (c - mean) / stdev
        kw = kw_bins.get(i, 0)
        if c >= min_msgs and z >= z_thresh:
            score = round(z + min(kw / max(c, 1), 1.0) * 1.5, 2)
            hot.append({
                "bin": i,
                "peak_start": i * window,
                "peak_end": (i + 1) * window,
                "messages": c,
                "keyword_hits": kw,
                "z_score": round(z, 2),
                "score": score,
                "sample_messages": samples.get(i, []),
            })

    if not hot:
        return []

    # Merge adjacent hot bins
    merged: list[dict] = []
    for h in hot:
        if not merged or h["peak_start"] - merged[-1]["peak_end"] > merge_gap:
            merged.append(dict(h))
        else:
            prev = merged[-1]
            if h["score"] > prev["score"]:
                prev["sample_messages"] = h["sample_messages"]
                prev["z_score"] = h["z_score"]
                prev["score"] = h["score"]
            prev["peak_end"] = h["peak_end"]
            prev["messages"] += h["messages"]
            prev["keyword_hits"] += h["keyword_hits"]

    merged.sort(key=lambda x: (x["score"], x["messages"]), reverse=True)
    results: list[dict] = []
    for rank, item in enumerate(merged[:top_n], 1):
        clip_start = max(0, item["peak_start"] - pad_before)
        # Chat can stop long before the recording ends.
        clip_end = item["peak_end"] + pad_after
        if duration is not None:
            clip_end = min(clip_end, duration)
        results.append({
            "rank": rank,
            "clip_start": clip_start,
            "clip_end": clip_end,
            "clip_start_hms": fmt_time(clip_start),
            "clip_end_hms": fmt_time(clip_end),
            "peak_hms": f"{fmt_time(item['peak_start'])}-{fmt_time(item['peak_end'])}",
            "messages": item["messages"],
            "keyword_hits": item["keyword_hits"],
            "z_score": item["z_score"],
            "score": item["score"],
            "sample_messages": item["sample_messages"],
        })
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description="Find chat-spike highlight windows from VOD chat JSON.")
    ap.add_argument("chat_file", type=pathlib.Path, help="Path to chat JSON / yt-dlp live_chat JSONL")
    ap.add_argument("--window", type=int, default=10, help="Bin width in seconds (default: 10)")
    ap.add_argument("--z-thresh", type=float, default=2.0, help="Minimum z-score threshold (default: 2.0)")
    ap.add_argument("--min-msgs", type=int, default=5, help="Minimum messages in a bin (default: 5)")
    ap.add_argument("--pad-before", type=int, default=20, help="Seconds before spike start (default: 20)")
    ap.add_argument("--pad-after", type=int, default=25, help="Seconds after spike end (default: 25)")
    ap.add_argument("--merge-gap", type=int, default=15, help="Merge hot bins separated by <= N seconds")
    ap.add_argument("--top", type=int, default=10, help="Max windows to return (default: 10)")
    ap.add_argument("--keywords", default="", help="Comma-separated custom hype keywords (overrides defaults)")
    ap.add_argument("--out", type=pathlib.Path, default=None, help="Optional JSON output path")
    ap.add_argument("--duration", type=float, help="Actual VOD duration in seconds, if known")
    args = ap.parse_args()
    if args.duration is not None and (not math.isfinite(args.duration) or args.duration <= 0):
        ap.error("--duration must be positive and finite")
    if min(args.pad_before, args.pad_after, args.merge_gap) < 0:
        ap.error("Padding and merge gap must be non-negative")
    if args.top < 1 or args.min_msgs < 1:
        ap.error("--top and --min-msgs must be positive")

    if args.window <= 0:
        raise SystemExit("--window must be > 0")
    if not args.chat_file.is_file():
        raise SystemExit(f"File not found: {args.chat_file}")

    fmt, msgs = load_messages(args.chat_file)
    keywords = tuple(k.strip() for k in args.keywords.split(",") if k.strip()) if args.keywords else DEFAULT_KEYWORDS
    spikes = find_spikes(
        msgs,
        window=args.window,
        z_thresh=args.z_thresh,
        min_msgs=args.min_msgs,
        pad_before=args.pad_before,
        pad_after=args.pad_after,
        merge_gap=args.merge_gap,
        top_n=args.top,
        keywords=keywords,
        duration=args.duration,
    )

    if args.out is not None:
        payload = {"source": str(args.chat_file), "format": fmt, "total_messages": len(msgs), "spikes": spikes}
        args.out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    print(f"Format: {fmt} | Messages: {len(msgs)} | Spikes found: {len(spikes)}")
    if spikes:
        print(f"{'#':>2}  {'Clip Range':<19}  {'Peak':<17}  {'Msgs':>5}  {'KW':>3}  {'Z':>5}  {'Score':>5}  Sample")
        for s in spikes:
            sample = (s["sample_messages"][0][:45] if s["sample_messages"] else "")
            print(f"{s['rank']:>2}  {s['clip_start_hms']}-{s['clip_end_hms']}  {s['peak_hms']:<17}  {s['messages']:>5}  {s['keyword_hits']:>3}  {s['z_score']:>5.2f}  {s['score']:>5.2f}  {sample}")

    if args.out is not None:
        print(f"Saved: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
