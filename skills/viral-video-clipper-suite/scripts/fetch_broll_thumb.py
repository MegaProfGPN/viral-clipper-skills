#!/usr/bin/env python3
"""
Fetch real YouTube thumbnails & verified metadata for Anti-AI-Slop editorial B-roll,
and emit assets/broll_data.js (base64 data URIs) so file:// HTML Canvas never taints.

Usage:
  .venv\\Scripts\\python.exe fetch_broll_thumb.py <assets_dir> key1="ytsearch3:query 1" key2="ytsearch3:query 2"
"""
import base64
import json
import pathlib
import sys
import urllib.request
import yt_dlp


def main():
    if len(sys.argv) < 3:
        print('Usage: fetch_broll_thumb.py <assets_dir> key1="ytsearch3:query"')
        sys.exit(1)

    assets = pathlib.Path(sys.argv[1])
    assets.mkdir(parents=True, exist_ok=True)

    meta_out = {}
    js_lines = []
    ydl_opts = {"quiet": True, "extract_flat": False, "no_warnings": True}

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        for arg in sys.argv[2:]:
            if "=" not in arg:
                continue
            key, query = arg.split("=", 1)
            info = ydl.extract_info(query, download=False)
            entries = info.get("entries") if "entries" in info else [info]
            best = entries[0] if entries else None
            if not best:
                continue
            vid_id = best.get("id")
            out_jpg = assets / f"{key}.jpg"
            for cand in [
                f"https://i.ytimg.com/vi/{vid_id}/maxresdefault.jpg",
                f"https://i.ytimg.com/vi/{vid_id}/hqdefault.jpg",
                best.get("thumbnail"),
            ]:
                if not cand:
                    continue
                try:
                    urllib.request.urlretrieve(cand, out_jpg)
                    if out_jpg.stat().st_size > 15000:
                        break
                except Exception:
                    continue

            if out_jpg.exists():
                b64 = base64.b64encode(out_jpg.read_bytes()).decode("ascii")
                js_lines.append(f'window.BROLL_{key.upper()} = "data:image/jpeg;base64,{b64}";')
                meta_out[key] = {
                    "id": vid_id,
                    "title": best.get("title"),
                    "channel": best.get("channel") or best.get("uploader"),
                    "views": best.get("view_count"),
                    "thumb": str(out_jpg),
                }
                print(f"OK {key}: {best.get('title')} | views={best.get('view_count')}")

    (assets / "broll_meta.json").write_text(json.dumps(meta_out, ensure_ascii=False, indent=2), encoding="utf-8")
    (assets / "broll_data.js").write_text("\n".join(js_lines) + "\n", encoding="utf-8")
    print("Wrote broll_meta.json & broll_data.js")


if __name__ == "__main__":
    main()
