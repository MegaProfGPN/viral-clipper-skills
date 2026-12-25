#!/usr/bin/env python3
"""
Fetch real YouTube thumbnails & verified metadata for Anti-AI-Slop editorial B-roll,
and emit assets/broll_data.js (base64 data URIs) so file:// HTML Canvas never taints.

Usage:
  .venv\\Scripts\\python.exe fetch_broll_thumb.py <assets_dir> [--pick N] [--interactive] key1="ytsearch3:query 1" key2#1="ytsearch3:query 2"
"""
import argparse
import base64
import json
import os
import pathlib
import re
import sys
import urllib.request


MIN_THUMB_BYTES = 15000


def sanitize_broll_var(key: str) -> str:
    """Convert an arbitrary key into a safe JS identifier: 'my-key' -> 'BROLL_MY_KEY'."""
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", key.strip()).strip("_").upper()
    if not cleaned:
        raise ValueError(f"Invalid empty B-roll key: {key!r}")
    return f"BROLL_{cleaned}"


def parse_item_spec(arg: str) -> tuple[str, int | None, str]:
    """Parse 'key=query' or 'key#idx=query' into (key, pick_idx_or_None, query)."""
    if "=" not in arg:
        raise ValueError(f"Item must be in key=query format, got: {arg!r}")
    raw_key, query = arg.split("=", 1)
    pick_idx = None
    if "#" in raw_key:
        raw_key, idx_str = raw_key.rsplit("#", 1)
        pick_idx = int(idx_str)
    if not raw_key.strip() or not query.strip():
        raise ValueError(f"Empty key or query in: {arg!r}")
    return raw_key.strip(), pick_idx, query.strip()


def entry_url(entry: dict) -> str:
    vid_id = entry.get("id")
    return entry.get("webpage_url") or (f"https://www.youtube.com/watch?v={vid_id}" if vid_id else "")


def format_candidates(entries: list[dict]) -> list[str]:
    lines = []
    for idx, e in enumerate(entries):
        title = e.get("title") or "(untitled)"
        channel = e.get("channel") or e.get("uploader") or "(unknown)"
        url = entry_url(e)
        lines.append(f"  [{idx}] {title} | {channel} | {url}")
    return lines


def select_entry(
    entries: list[dict],
    key: str,
    pick: int | None = None,
    interactive: bool = False,
    input_fn=input,
    print_fn=print,
) -> dict:
    """Display candidate results (title/channel/URL) and pick one entry."""
    if not entries:
        raise RuntimeError(f"No search results found for key {key!r}")

    print_fn(f"Candidates for {key}:")
    for line in format_candidates(entries):
        print_fn(line)

    chosen_idx = 0
    if pick is not None:
        chosen_idx = pick
    elif interactive and len(entries) > 1:
        raw = input_fn(f"Select index for {key} [0-{len(entries)-1}, default 0]: ").strip()
        chosen_idx = int(raw) if raw else 0

    if chosen_idx < 0 or chosen_idx >= len(entries):
        raise ValueError(f"Selected index {chosen_idx} out of range (0..{len(entries)-1}) for key {key!r}")

    chosen = entries[chosen_idx]
    print_fn(f"Selected [{chosen_idx}] for {key}: {chosen.get('title')} | {entry_url(chosen)}")
    return chosen


def download_best_thumb(
    candidates: list[str],
    out_jpg: pathlib.Path,
    min_bytes: int = MIN_THUMB_BYTES,
    downloader=None,
) -> pathlib.Path:
    """
    Download thumbnail candidates into a temp file and atomically replace out_jpg
    only when size > min_bytes. Never falls back to a stale pre-existing file.
    """
    dl = downloader or urllib.request.urlretrieve
    tmp_path = out_jpg.with_name(out_jpg.name + ".tmp")

    for cand in candidates:
        if not cand:
            continue
        if tmp_path.exists():
            tmp_path.unlink()
        try:
            dl(cand, tmp_path)
            if tmp_path.exists() and tmp_path.stat().st_size > min_bytes:
                os.replace(tmp_path, out_jpg)
                return out_jpg
        except Exception:
            continue
        finally:
            if tmp_path.exists():
                tmp_path.unlink()

    raise RuntimeError(
        f"Failed to download valid thumbnail (> {min_bytes} bytes) for {out_jpg.name}; refusing stale file."
    )


def remove_stale_outputs(assets: pathlib.Path) -> None:
    """Delete previous broll_data.js / broll_meta.json (and temp files) so failures never leave stale outputs."""
    for name in ("broll_data.js", "broll_meta.json", "broll_data.js.tmp", "broll_meta.json.tmp"):
        p = assets / name
        if p.exists():
            p.unlink()


def process_items(
    assets: pathlib.Path,
    item_specs: list[str],
    extractor,
    default_pick: int | None = None,
    interactive: bool = False,
    downloader=None,
    min_bytes: int = MIN_THUMB_BYTES,
    input_fn=input,
    print_fn=print,
) -> tuple[dict, list[str]]:
    """Validate keys for collisions, fetch thumbnails, and write broll_meta.json & broll_data.js."""
    try:
        parsed = [parse_item_spec(arg) for arg in item_specs]

        # Validate & reject JS identifier collisions before downloading anything
        seen_vars: dict[str, str] = {}
        validated: list[tuple[str, str, int | None, str]] = []
        for key, item_pick, query in parsed:
            var_name = sanitize_broll_var(key)
            if var_name in seen_vars:
                raise ValueError(
                    f"B-roll key collision: {key!r} and {seen_vars[var_name]!r} both map to {var_name}"
                )
            seen_vars[var_name] = key
            validated.append((key, var_name, item_pick, query))

        assets.mkdir(parents=True, exist_ok=True)
        meta_out: dict = {}
        js_lines: list[str] = []

        for key, var_name, item_pick, query in validated:
            info = extractor(query)
            entries = (info.get("entries") if isinstance(info, dict) and "entries" in info else [info]) or []
            entries = [e for e in entries if e]
            best = select_entry(
                entries,
                key=key,
                pick=item_pick if item_pick is not None else default_pick,
                interactive=interactive,
                input_fn=input_fn,
                print_fn=print_fn,
            )
            vid_id = best.get("id")
            candidates = []
            if vid_id:
                candidates.extend([
                    f"https://i.ytimg.com/vi/{vid_id}/maxresdefault.jpg",
                    f"https://i.ytimg.com/vi/{vid_id}/hqdefault.jpg",
                ])
            if best.get("thumbnail"):
                candidates.append(best.get("thumbnail"))

            safe_stem = var_name.lower().removeprefix("broll_")
            out_jpg = assets / f"{safe_stem}.jpg"
            download_best_thumb(candidates, out_jpg, min_bytes=min_bytes, downloader=downloader)

            b64 = base64.b64encode(out_jpg.read_bytes()).decode("ascii")
            js_lines.append(f'window.{var_name} = "data:image/jpeg;base64,{b64}";')
            meta_out[key] = {
                "var": var_name,
                "id": vid_id,
                "title": best.get("title"),
                "channel": best.get("channel") or best.get("uploader"),
                "url": entry_url(best),
                "views": best.get("view_count"),
                "thumb": str(out_jpg),
            }

        meta_tmp = assets / "broll_meta.json.tmp"
        data_tmp = assets / "broll_data.js.tmp"
        meta_tmp.write_text(json.dumps(meta_out, ensure_ascii=False, indent=2), encoding="utf-8")
        data_tmp.write_text("\n".join(js_lines) + "\n", encoding="utf-8")
        os.replace(meta_tmp, assets / "broll_meta.json")
        os.replace(data_tmp, assets / "broll_data.js")
        print_fn("Wrote broll_meta.json & broll_data.js")
        return meta_out, js_lines
    except Exception:
        remove_stale_outputs(assets)
        raise


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch real YouTube thumbnails & emit broll_data.js (safe JS identifiers)."
    )
    parser.add_argument("assets_dir", help="Output assets directory")
    parser.add_argument("items", nargs="+", help='One or more key="ytsearch3:query" or key#idx="query"')
    parser.add_argument("--pick", type=int, default=None, help="Default candidate index to select (default: 0)")
    parser.add_argument("--interactive", action="store_true", help="Prompt interactively to choose from candidates")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    import yt_dlp

    ydl_opts = {"quiet": True, "extract_flat": False, "no_warnings": True}
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            process_items(
                assets=pathlib.Path(args.assets_dir),
                item_specs=args.items,
                extractor=lambda q: ydl.extract_info(q, download=False),
                default_pick=args.pick,
                interactive=args.interactive,
            )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
