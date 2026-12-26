#!/usr/bin/env python3
"""
Fetch real YouTube thumbnails & verified metadata for Anti-AI-Slop editorial B-roll,
and emit assets/broll_data.js (base64 data URIs) so file:// HTML Canvas never taints.

Usage:
  .venv\\Scripts\\python.exe fetch_broll_thumb.py <assets_dir> [--pick N] [--interactive] key1="ytsearch3:query 1" key2#1="ytsearch3:query 2"
"""
import argparse
import base64
import http.client
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
import urllib.request
from contextlib import contextmanager

from PIL import Image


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
        if pick_idx < 0:
            raise ValueError(f"Pick index must be non-negative in: {arg!r}")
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
    with tempfile.TemporaryDirectory(dir=out_jpg.parent) as folder:
        for index, cand in enumerate(candidates):
            if not cand:
                continue
            tmp_path = pathlib.Path(folder) / f"candidate-{index}"
            try:
                dl(cand, tmp_path)
                if tmp_path.stat().st_size <= min_bytes:
                    continue
                with Image.open(tmp_path, formats=("JPEG", "PNG", "WEBP")) as image:
                    image.load()  # Decode pixels before publishing, even for JPEG.
                    if image.format != "JPEG":
                        if image.mode in ("RGBA", "LA", "PA") or (
                            image.mode == "P" and "transparency" in image.info
                        ):
                            rgba = image.convert("RGBA")
                            bg = Image.new("RGB", rgba.size, (255, 255, 255))
                            bg.paste(rgba, mask=rgba.getchannel("A"))
                            rgb = bg
                        else:
                            rgb = image.convert("RGB")
                        tmp_path = tmp_path.with_suffix(".jpg")
                        rgb.save(tmp_path, "JPEG", quality=95)
                if tmp_path.stat().st_size <= min_bytes:
                    continue
            except (
                OSError,
                ValueError,
                SyntaxError,
                http.client.HTTPException,
                Image.DecompressionBombError,
            ):
                continue
            os.replace(tmp_path, out_jpg)
            return out_jpg

    raise RuntimeError(
        f"Failed to download valid thumbnail (> {min_bytes} bytes) for {out_jpg.name}; refusing stale file."
    )


@contextmanager
def stage_batch(assets: pathlib.Path):
    """Publish only a complete batch. Restore earlier files on replacement failure."""
    with tempfile.TemporaryDirectory(dir=assets, prefix=".broll-") as folder:
        stage = pathlib.Path(folder)
        yield stage
        files = [*sorted(stage.glob("*.jpg")), stage / "broll_meta.json", stage / "broll_data.js"]
        # A failed restore must survive cleanup of the download directory.
        recovery = pathlib.Path(tempfile.mkdtemp(dir=assets, prefix=".broll-recovery-"))
        backup = recovery / "previous"
        published = []
        keep_backup = False
        try:
            backup.mkdir()
            for src in files:
                dest = assets / src.name
                if dest.exists():
                    shutil.copy2(dest, backup / src.name)
            for src in files:
                dest = assets / src.name
                os.replace(src, dest)
                published.append(dest)
        except BaseException as exc:
            # Keep the backup by default if rollback itself is interrupted.
            keep_backup = True
            failures = []
            for dest in reversed(published):
                old = backup / dest.name
                try:
                    if old.exists():
                        os.replace(old, dest)
                    else:
                        dest.unlink(missing_ok=True)
                except OSError as restore_exc:
                    action = "restore" if old.exists() else "remove new file"
                    failures.append(f"{action} {dest.name}: {restore_exc}")
            keep_backup = bool(failures)
            if failures:
                message = f"Rollback incomplete. Recovery files: {backup.resolve()}. " + "; ".join(failures)
                if hasattr(exc, "add_note"):
                    exc.add_note(message)
                # The CLI prints str(exc), which excludes notes even on 3.11+.
                print(message, file=sys.stderr)
            raise
        finally:
            if not keep_backup:
                shutil.rmtree(recovery, ignore_errors=True)


def load_existing_meta(assets: pathlib.Path) -> dict:
    """Load existing broll_meta.json if it is a readable JSON object."""
    meta_path = assets / "broll_meta.json"
    if not meta_path.is_file():
        return {}
    try:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError, ValueError):
        return {}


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
    preview_only: bool = False,
) -> tuple[dict, list[str]]:
    """Validate keys for collisions, fetch thumbnails, and write broll_meta.json & broll_data.js."""
    if default_pick is not None and default_pick < 0:
        raise ValueError(f"--pick must be non-negative, got {default_pick}")
    parsed = [parse_item_spec(arg) for arg in item_specs]

    # Validate & reject JS identifier collisions before downloading anything
    existing_meta = load_existing_meta(assets) if not preview_only else {}
    existing_vars: dict[str, str] = {}
    for ex_key, ex_entry in existing_meta.items():
        if not isinstance(ex_entry, dict):
            continue
        ex_var = ex_entry.get("var")
        if not isinstance(ex_var, str) or not ex_var:
            continue
        existing_vars[ex_var] = ex_key

    seen_vars: dict[str, str] = {}
    validated: list[tuple[str, str, int | None, str]] = []
    for key, item_pick, query in parsed:
        var_name = sanitize_broll_var(key)
        if var_name in seen_vars:
            raise ValueError(
                f"B-roll key collision: {key!r} and {seen_vars[var_name]!r} both map to {var_name}"
            )
        if var_name in existing_vars and existing_vars[var_name] != key:
            raise ValueError(
                f"B-roll key collision: {key!r} collides with existing key {existing_vars[var_name]!r} ({var_name})"
            )
        seen_vars[var_name] = key
        validated.append((key, var_name, item_pick, query))

    assets.mkdir(parents=True, exist_ok=True)
    if preview_only:
        preview_dir = assets / ".broll-preview"
        if preview_dir.exists():
            shutil.rmtree(preview_dir)
        preview_dir.mkdir(parents=True, exist_ok=True)
        meta_out: dict = {}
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
            out_jpg = preview_dir / f"{safe_stem}.jpg"
            download_best_thumb(candidates, out_jpg, min_bytes=min_bytes, downloader=downloader)
            meta_out[key] = {
                "var": var_name,
                "id": vid_id,
                "title": best.get("title"),
                "channel": best.get("channel") or best.get("uploader"),
                "url": entry_url(best),
                "views": best.get("view_count"),
                "preview": str(out_jpg),
            }
            print_fn(f"Preview saved for inspection: {out_jpg}")
        (preview_dir / "preview_meta.json").write_text(json.dumps(meta_out, ensure_ascii=False, indent=2), encoding="utf-8")
        print_fn("Preview only: broll_data.js and broll_meta.json were NOT updated.")
        return meta_out, []

    # Mark before the first extraction. Ctrl+C and process termination leave a
    # visible marker. If marking fails, stop before changing any asset.
    failed = assets / ".broll-failed"
    failed.write_text("Refresh pending or failed. Retry or verify previous assets and check "
                      ".broll-recovery-* before reuse.\n", encoding="utf-8")
    with stage_batch(assets) as stage:
        result = build_batch(stage, assets, validated, extractor, default_pick, interactive,
                             downloader, min_bytes, input_fn, print_fn)
    failed.unlink(missing_ok=True)
    print_fn("Wrote broll_meta.json & broll_data.js")
    return result


def build_batch(stage, assets, validated, extractor, default_pick, interactive,
                downloader, min_bytes, input_fn, print_fn):
    existing_meta = load_existing_meta(assets)
    new_keys = {key for key, _, _, _ in validated}

    meta_out: dict = {}
    js_lines: list[str] = []

    # Preserve existing entries (and their thumbnails) not overwritten in this run.
    for ex_key, ex_entry in existing_meta.items():
        if ex_key in new_keys or not isinstance(ex_entry, dict):
            continue
        ex_var = ex_entry.get("var")
        ex_thumb_raw = ex_entry.get("thumb")
        if not isinstance(ex_var, str) or not ex_var or not isinstance(ex_thumb_raw, str) or not ex_thumb_raw:
            continue
        ex_thumb_path = pathlib.Path(ex_thumb_raw)
        if not ex_thumb_path.is_file():
            fallback_path = assets / ex_thumb_path.name
            if not fallback_path.is_file():
                continue
            ex_thumb_path = fallback_path
        b64 = base64.b64encode(ex_thumb_path.read_bytes()).decode("ascii")
        js_lines.append(f'window.{ex_var} = "data:image/jpeg;base64,{b64}";')
        meta_out[ex_key] = ex_entry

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
        out_jpg = stage / f"{safe_stem}.jpg"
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
            "thumb": str(assets / out_jpg.name),
        }

    (stage / "broll_meta.json").write_text(json.dumps(meta_out, ensure_ascii=False, indent=2), encoding="utf-8")
    (stage / "broll_data.js").write_text("\n".join(js_lines) + "\n", encoding="utf-8")
    return meta_out, js_lines


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch real YouTube thumbnails & emit broll_data.js (safe JS identifiers)."
    )
    parser.add_argument("assets_dir", help="Output assets directory")
    parser.add_argument("items", nargs="+", help='One or more key="ytsearch3:query" or key#idx="query"')
    parser.add_argument("--pick", type=int, default=None, help="Default candidate index to select (default: 0)")
    parser.add_argument("--interactive", action="store_true", help="Prompt interactively to choose from candidates")
    parser.add_argument("--preview", action="store_true", help="Download candidate JPEGs into assets/.broll-preview/ for inspection without publishing broll_data.js")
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
                preview_only=args.preview,
            )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
