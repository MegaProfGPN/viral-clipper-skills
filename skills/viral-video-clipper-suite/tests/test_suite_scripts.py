import importlib.util
import json
import pathlib
import random
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image


SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "scripts"


def load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS_DIR / filename)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


tc = load_module("transcribe_clip", "transcribe_clip.py")
fb = load_module("fetch_broll_thumb", "fetch_broll_thumb.py")


class TestTranscribeClip(unittest.TestCase):
    def test_millisecond_boundary(self):
        for gap in (699, 700, 701):
            start = (2000 + gap) / 1000
            for word in ("A", "A."):
                phrases = tc.build_phrases([(word, 1, 2), ("B.", start, 3)], duration=4)
                if gap > 700:
                    self.assertEqual(phrases[0]["end"], 2.2)
                elif word == "A.":
                    self.assertEqual(phrases[0]["end"], start)
                else:
                    self.assertEqual(len(phrases), 1)

    def test_negative_number_and_delayed_suffix(self):
        for token, start, limit in [("-10", 1.5, 0.7), ("-10", 5, 0.7), ("nya", 5, 0.7), (".000", 2, 0.4)]:
            words = [dict(text="saldo", start=1, end=1.5), dict(text=token, start=start, end=start + 0.5)]
            merged = tc.merge_continuation_tokens(words, max_gap=limit)
            self.assertEqual(len(merged), 2)
            self.assertEqual(merged[1][:2], (token, start))

    def test_merge_repeated_continuation_tokens(self):
        words = [
            {"text": "2", "start": 1.0, "end": 1.2},
            {"text": ".000", "start": 1.2, "end": 1.5},
            {"text": ".000.", "start": 1.5, "end": 1.9},
        ]
        merged = tc.merge_continuation_tokens(words)
        self.assertEqual(merged, [("2.000.000.", 1.0, 1.9)])

    def test_merge_hyphen_and_suffix_chains(self):
        words = [
            {"text": "kroco", "start": 0.5, "end": 0.8},
            {"text": "-kroco", "start": 0.8, "end": 1.1},
            {"text": "nya,", "start": 1.1, "end": 1.3},
        ]
        merged = tc.merge_continuation_tokens(words)
        self.assertEqual(merged, [("kroco-kroconya,", 0.5, 1.3)])

    def test_merge_comma_decimal_and_percent_tokens(self):
        words = [
            {"text": "2", "start": 0.0, "end": 0.2},
            {"text": ",5", "start": 0.2, "end": 0.4},
            {"text": "atau", "start": 0.5, "end": 0.7},
            {"text": "50", "start": 0.8, "end": 1.0},
            {"text": "%", "start": 1.0, "end": 1.2},
            {"text": "hingga", "start": 1.3, "end": 1.5},
            {"text": "2", "start": 1.6, "end": 1.8},
            {"text": ",5", "start": 1.8, "end": 2.0},
            {"text": "%.", "start": 2.0, "end": 2.2},
        ]
        merged = tc.merge_continuation_tokens(words)
        self.assertEqual(
            [m[0] for m in merged],
            ["2,5", "atau", "50%", "hingga", "2,5%."],
        )

    def test_gap_above_threshold_ends_at_word_end_plus_0_2(self):
        merged = [
            ("Halo", 2.0, 2.9),
            ("dunia.", 9.0, 9.6),
        ]
        phrases = tc.build_phrases(merged, duration=12.0, max_gap=0.7, tail_pad=0.2)
        self.assertEqual(len(phrases), 2)
        # First phrase starts when spoken (2.0), NOT 0.0
        self.assertEqual(phrases[0]["start"], 2.0)
        # Gap is 9.0 - 2.9 = 6.1 > 0.7 -> ends at 2.9 + 0.2 = 3.1
        self.assertEqual(phrases[0]["end"], 3.1)
        self.assertEqual(phrases[1]["start"], 9.0)
        self.assertEqual(phrases[1]["end"], 9.8)

    def test_gap_within_threshold_bridges_cleanly(self):
        merged = [
            ("Satu.", 1.2, 1.8),
            ("Dua.", 2.3, 2.7),
        ]
        # Gap = 0.5 <= 0.7 -> bridged to next_start (2.3)
        phrases = tc.build_phrases(merged, duration=5.0, max_gap=0.7, tail_pad=0.2)
        self.assertEqual(phrases[0]["start"], 1.2)
        self.assertEqual(phrases[0]["end"], 2.3)
        self.assertEqual(phrases[1]["end"], 2.9)

    def test_custom_max_gap_argument(self):
        args = tc.parse_args(["in.mp4", "out", "id", "small", "--max-gap", "0.4"])
        self.assertAlmostEqual(args.max_gap, 0.4)

    def test_format_sub_data_js(self):
        phrases = [{"start": 1.0, "end": 2.2, "words": [["Halo", 1.0], ["dunia.", 1.5]]}]
        js = tc.format_sub_data_js(phrases)
        self.assertTrue(js.startswith("window.SUBS = "))
        self.assertTrue(js.rstrip().endswith(";"))
        parsed = json.loads(js[len("window.SUBS = "):].rstrip(";\n "))
        self.assertEqual(parsed, phrases)

    def test_e3_batch_rollback_on_each_write_failure_and_ctrl_c(self):
        old_tx = {"duration": 1.0, "fps": 30, "words": [{"text": "Lama", "start": 0.1, "end": 0.5}]}
        old_ph = [{"start": 0.1, "end": 0.5, "words": [["Lama", 0.1]]}]
        new_tx = {"duration": 1.0, "fps": 30, "words": [{"text": "Baru", "start": 0.1, "end": 0.5}]}
        new_ph = [{"start": 0.1, "end": 0.5, "words": [["Baru", 0.1]]}]

        def snapshot(d):
            return {n: (d / n).read_bytes() for n in ("transcript.json", "sub_phrases.json", "sub_data.js")}

        # Write failure on each of the 3 staged files leaves old batch intact and sets .subs-failed
        for target_name in ("transcript.json", "sub_phrases.json", "sub_data.js"):
            with self.subTest(fail_on=target_name), tempfile.TemporaryDirectory() as td:
                out = pathlib.Path(td)
                tc.write_transcript_batch(out, old_tx, old_ph)
                before = snapshot(out)

                def failing_writer(path, text, bad=target_name):
                    if path.name == bad:
                        raise PermissionError(f"locked {bad}")
                    path.write_text(text, encoding="utf-8")

                with self.assertRaises(PermissionError):
                    tc.write_transcript_batch(out, new_tx, new_ph, writer=failing_writer)
                self.assertEqual(snapshot(out), before)
                self.assertTrue((out / ".subs-failed").is_file())

                # Retry succeeds and clears .subs-failed atomically
                tc.write_transcript_batch(out, new_tx, new_ph)
                self.assertFalse((out / ".subs-failed").exists())
                self.assertIn("Baru", (out / "transcript.json").read_text(encoding="utf-8"))
                self.assertIn("Baru", (out / "sub_data.js").read_text(encoding="utf-8"))

        # Ctrl+C (KeyboardInterrupt) mid-replace rolls back all files and leaves .subs-failed
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td)
            tc.write_transcript_batch(out, old_tx, old_ph)
            before = snapshot(out)
            real_replace = tc.os.replace

            def interrupt_js(src, dest):
                if pathlib.Path(dest) == out / "sub_data.js":
                    raise KeyboardInterrupt()
                real_replace(src, dest)

            with patch.object(tc.os, "replace", side_effect=interrupt_js):
                with self.assertRaises(KeyboardInterrupt):
                    tc.write_transcript_batch(out, new_tx, new_ph)
            self.assertEqual(snapshot(out), before)
            self.assertTrue((out / ".subs-failed").exists())

        # Failed rollback keeps .subs-recovery-*/previous and prints recovery location to stderr
        import contextlib, io
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td)
            tc.write_transcript_batch(out, old_tx, old_ph)
            real_replace = tc.os.replace

            def locked_rollback(src, dest):
                dest_p = pathlib.Path(dest)
                src_p = pathlib.Path(src)
                if dest_p == out / "sub_data.js":
                    raise PermissionError("publish failed")
                if src_p.parent.name == "previous" and dest_p == out / "transcript.json":
                    raise PermissionError("restore locked")
                real_replace(src, dest)

            log = io.StringIO()
            with patch.object(tc.os, "replace", side_effect=locked_rollback), contextlib.redirect_stderr(log):
                with self.assertRaisesRegex(PermissionError, "publish failed"):
                    tc.write_transcript_batch(out, new_tx, new_ph)
            saved, = out.glob(".subs-recovery-*/previous/transcript.json")
            self.assertIn("Lama", saved.read_text(encoding="utf-8"))
            self.assertIn(str(saved.parent.resolve()), log.getvalue())
            self.assertTrue((out / ".subs-failed").exists())

    def test_f5_decode_failure_writes_subs_failed_and_preserves_old_files(self):
        import types
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td)
            old_sub = out / "sub_data.js"
            old_content = 'window.SUBS = [{"start":0,"end":0.5,"text":"old","words":[]}];\n'
            old_sub.write_text(old_content, encoding="utf-8")
            fake_np = types.SimpleNamespace(frombuffer=lambda b, dtype=None: b, float32="float32")
            fake_fw = types.SimpleNamespace(WhisperModel=lambda *a, **kw: self.fail("model should not load"))
            with patch.dict("sys.modules", {"numpy": fake_np, "faster_whisper": fake_fw}):
                with patch.object(tc, "decode_pcm", side_effect=RuntimeError("no audio stream")):
                    with self.assertRaisesRegex(RuntimeError, "no audio stream"):
                        tc.main([str(out / "no_audio.mp4"), str(out)])
            self.assertTrue((out / ".subs-failed").exists())
            self.assertEqual(old_sub.read_text(encoding="utf-8"), old_content)


class TestFetchBrollThumb(unittest.TestCase):
    @staticmethod
    def image(dest, seed=1, fmt="JPEG"):
        pixels = random.Random(seed).randbytes(320 * 240 * 3)
        Image.frombytes("RGB", (320, 240), pixels).save(dest, format=fmt)

    def test_reject_non_image_and_convert_png(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = pathlib.Path(folder) / "a.jpg"
            def download(url, temp):
                if url == "html":
                    temp.write_bytes(b"<html>" + b"x" * 20000)
                else:
                    self.image(temp, fmt="PNG")
            with self.assertRaises(RuntimeError):
                fb.download_best_thumb(["html"], dest, downloader=download)
            self.assertFalse(dest.exists())
            fb.download_best_thumb(["html", "png"], dest, downloader=download)
            with Image.open(dest) as decoded:
                decoded.load()
                self.assertEqual(decoded.format, "JPEG")

    def test_invalid_keys_preserve_previous_batch(self):
        with tempfile.TemporaryDirectory() as folder:
            assets = pathlib.Path(folder)
            old = {"broll_data.js": b"old js", "broll_meta.json": b"{}", "a.jpg": b"old data"}
            for filename, data in old.items():
                (assets / filename).write_bytes(data)
            with self.assertRaises(ValueError):
                fb.process_items(assets, ["foo-bar=a", "foo_bar=b"], extractor=lambda q: self.fail(q))
            self.assertEqual({p.name: p.read_bytes() for p in assets.iterdir()}, old)

    def test_batch_rollback_on_download_and_publish_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            assets = pathlib.Path(folder)
            def run(specs, seed):
                def download(url, temp):
                    if "/bad/" in url:
                        raise OSError("offline")
                    self.image(temp, seed)
                fb.process_items(assets, specs, extractor=lambda q: {"id": q},
                                 downloader=download, print_fn=lambda *args: None)
            def snapshot():
                return {p.name: p.read_bytes() for p in assets.iterdir() if p.suffix in (".jpg", ".js", ".json")}
            run(["a=old"], 1)
            old = snapshot()
            with self.assertRaises(RuntimeError):
                run(["a=new", "b=bad"], 2)
            self.assertEqual(snapshot(), old)
            replace = fb.os.replace
            def fail_js(src, dest):
                if dest == assets / "broll_data.js":
                    raise PermissionError("locked JS")
                replace(src, dest)
            with patch.object(fb.os, "replace", side_effect=fail_js):
                with self.assertRaises(PermissionError):
                    run(["a=new", "b=newer"], 2)
            self.assertEqual(snapshot(), old)

    def test_locked_rollback_keeps_recovery_and_original_error(self):
        import contextlib
        import io

        with tempfile.TemporaryDirectory() as td:
            assets = pathlib.Path(td)
            for name in ("a.jpg", "broll_meta.json", "broll_data.js"):
                (assets / name).write_bytes(b"{}" if name == "broll_meta.json" else b"previous version")
            replace = fb.os.replace

            def locked(src, dest):
                if dest == assets / "broll_data.js":
                    raise PermissionError("publish failed")
                if src.parent.name == "previous" and dest == assets / "a.jpg":
                    raise PermissionError("image locked")
                replace(src, dest)

            log = io.StringIO()
            with patch.object(fb.os, "replace", side_effect=locked), contextlib.redirect_stderr(log):
                with self.assertRaisesRegex(PermissionError, "publish failed"):
                    fb.process_items(assets, ["a=test"], extractor=lambda q: {"id": "test"},
                                     downloader=lambda url, dest: self.image(dest), print_fn=lambda *args: None)
            saved, = assets.glob(".broll-recovery-*/previous/a.jpg")
            self.assertEqual(saved.read_bytes(), b"previous version")
            self.assertIn(str(saved.parent.resolve()), log.getvalue())
            self.assertIn("restore a.jpg", log.getvalue())
            self.assertTrue((assets / ".broll-failed").exists())

    def test_interruption_leaves_marker_until_verified_retry(self):
        with tempfile.TemporaryDirectory() as td:
            assets = pathlib.Path(td)
            marker = assets / ".broll-failed"
            (assets / "broll_meta.json").write_text("{}", encoding="utf-8")
            (assets / "broll_data.js").write_bytes(b"old")
            def interrupt(_):
                self.assertTrue(marker.exists())
                raise KeyboardInterrupt()
            with self.assertRaises(KeyboardInterrupt):
                fb.process_items(assets, ["one=test"], extractor=interrupt)
            self.assertTrue(marker.exists())
            self.assertEqual((assets / "broll_data.js").read_bytes(), b"old")
            fb.process_items(assets, ["one=test"], extractor=lambda q: {"id": "ok"},
                             downloader=lambda url, dest: self.image(dest), print_fn=lambda *args: None)
            self.assertFalse(marker.exists())
            self.assertFalse(list(assets.glob(".broll-recovery-*")))

    def test_sanitize_broll_var(self):
        self.assertEqual(fb.sanitize_broll_var("my-key"), "BROLL_MY_KEY")
        self.assertEqual(fb.sanitize_broll_var("  mr.beast / 2026! "), "BROLL_MR_BEAST_2026")
        with self.assertRaises(ValueError):
            fb.sanitize_broll_var("---")

    def test_reject_key_collision(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError) as ctx:
                fb.process_items(
                    assets=pathlib.Path(td),
                    item_specs=["my-key=ytsearch1:a", "my_key=ytsearch1:b"],
                    extractor=lambda q: {"id": "abc", "title": "T", "channel": "C"},
                )
            self.assertIn("collision", str(ctx.exception).lower())

    def test_f6_merges_existing_broll_meta_and_rejects_cross_run_collision(self):
        with tempfile.TemporaryDirectory() as td:
            assets = pathlib.Path(td)
            def dl(url, dest):
                self.image(dest, 1 if "vid1" in url else (2 if "vid2" in url else 3))

            fb.process_items(
                assets, ["satu=q1"],
                extractor=lambda q: {"id": "vid1", "title": "One", "channel": "C"},
                downloader=dl, print_fn=lambda *_: None,
            )
            fb.process_items(
                assets, ["dua=q2"],
                extractor=lambda q: {"id": "vid2", "title": "Two", "channel": "C"},
                downloader=dl, print_fn=lambda *_: None,
            )
            meta = json.loads((assets / "broll_meta.json").read_text(encoding="utf-8"))
            js = (assets / "broll_data.js").read_text(encoding="utf-8")
            self.assertEqual(set(meta.keys()), {"satu", "dua"})
            self.assertIn("window.BROLL_SATU =", js)
            self.assertIn("window.BROLL_DUA =", js)

            # Overwriting same key replaces that entry without dropping the other
            fb.process_items(
                assets, ["satu=q3"],
                extractor=lambda q: {"id": "vid3", "title": "One Updated", "channel": "C"},
                downloader=dl, print_fn=lambda *_: None,
            )
            meta2 = json.loads((assets / "broll_meta.json").read_text(encoding="utf-8"))
            self.assertEqual(meta2["satu"]["id"], "vid3")
            self.assertEqual(meta2["dua"]["id"], "vid2")

            # Cross-run JS variable collision (e.g. foo-bar vs foo_bar) is rejected before download
            fb.process_items(
                assets, ["foo-bar=q1"],
                extractor=lambda q: {"id": "vid1", "title": "FB", "channel": "C"},
                downloader=dl, print_fn=lambda *_: None,
            )
            with self.assertRaises(ValueError) as ctx:
                fb.process_items(
                    assets, ["foo_bar=q2"],
                    extractor=lambda q: self.fail("should reject collision before extraction"),
                    downloader=dl, print_fn=lambda *_: None,
                )
            self.assertIn("collision", str(ctx.exception).lower())

    def test_failed_or_tiny_download_never_uses_stale_file(self):
        with tempfile.TemporaryDirectory() as td:
            assets = pathlib.Path(td)
            stale = assets / "my_key.jpg"
            stale.write_bytes(b"STALE_OLD_DATA" * 2000)

            def tiny_downloader(url, dest):
                pathlib.Path(dest).write_bytes(b"x" * 15000)  # exactly 15000 (not > 15000)

            with self.assertRaises(RuntimeError):
                fb.process_items(
                    assets=assets,
                    item_specs=["my-key=ytsearch1:test"],
                    extractor=lambda q: {"id": "abc", "title": "Demo", "channel": "Chan"},
                    downloader=tiny_downloader,
                    print_fn=lambda *a, **k: None,
                )
            # Must NOT leave stale broll_data.js or broll_meta.json behind
            self.assertFalse((assets / "broll_data.js").exists())
            self.assertFalse((assets / "broll_meta.json").exists())

    def test_failed_run_preserves_files_but_marks_them_stale(self):
        with tempfile.TemporaryDirectory() as td:
            assets = pathlib.Path(td)
            (assets / "broll_data.js").write_text('window.BROLL_OLD = "stale";\n', encoding="utf-8")
            (assets / "broll_meta.json").write_text('{}\n', encoding="utf-8")

            def failing_downloader(url, dest):
                raise OSError("network down")

            with self.assertRaises(RuntimeError):
                fb.process_items(
                    assets=assets,
                    item_specs=["new-key=ytsearch1:test"],
                    extractor=lambda q: {"id": "xyz", "title": "New", "channel": "Chan"},
                    downloader=failing_downloader,
                    print_fn=lambda *a, **k: None,
                )
            self.assertTrue((assets / "broll_data.js").exists())
            self.assertTrue((assets / "broll_meta.json").exists())
            self.assertTrue((assets / ".broll-failed").is_file())
            with self.assertRaisesRegex(ValueError, "new-key"):
                fb.process_items(assets, ["a=query"], extractor=lambda q: self.fail(q))
            self.assertTrue((assets / ".broll-failed").is_file())
            fb.process_items(assets, ["new-key=query"], extractor=lambda q: {"id": "ok"},
                             downloader=lambda url, path: self.image(path), print_fn=lambda *args: None)
            self.assertFalse((assets / ".broll-failed").exists())

    def test_clipper_routes_to_installer(self):
        launcher = SCRIPTS_DIR.parent.parent / "clipper"
        text = (launcher / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("scripts/install.ps1", text)
        self.assertNotIn("Remove-Item", text)
        self.assertTrue((launcher / "scripts/install.ps1").is_file())

    def test_displays_candidates_and_supports_pick(self):
        with tempfile.TemporaryDirectory() as td:
            assets = pathlib.Path(td)
            logs = []

            def fake_extractor(q):
                return {
                    "entries": [
                        {"id": "id0", "title": "First Video", "channel": "ChanA", "webpage_url": "https://youtu.be/id0"},
                        {"id": "id1", "title": "Second Video", "channel": "ChanB", "webpage_url": "https://youtu.be/id1"},
                    ]
                }

            def ok_downloader(url, dest):
                self.image(dest)

            meta, js_lines = fb.process_items(
                assets=assets,
                item_specs=["my-key#1=ytsearch2:demo"],
                extractor=fake_extractor,
                downloader=ok_downloader,
                print_fn=logs.append,
            )
            joined = "\n".join(logs)
            self.assertIn("First Video", joined)
            self.assertIn("ChanA", joined)
            self.assertIn("https://youtu.be/id0", joined)
            self.assertIn("Second Video", joined)
            self.assertIn("ChanB", joined)
            self.assertIn("https://youtu.be/id1", joined)
            self.assertEqual(meta["my-key"]["id"], "id1")
            self.assertEqual(meta["my-key"]["var"], "BROLL_MY_KEY")
            self.assertTrue(js_lines[0].startswith('window.BROLL_MY_KEY = "data:image/jpeg;base64,'))
            saved = json.loads((assets / "broll_meta.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["my-key"]["url"], "https://youtu.be/id1")

    def test_negative_pick_does_not_mark_broll_failed(self):
        with tempfile.TemporaryDirectory() as td:
            assets = pathlib.Path(td)
            (assets / "broll_data.js").write_text('window.BROLL_OK = "keep";\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                fb.process_items(
                    assets=assets,
                    item_specs=["my-key#-1=ytsearch1:x"],
                    extractor=lambda q: {"id": "ok"},
                )
            self.assertFalse((assets / ".broll-failed").exists())
            with self.assertRaises(ValueError):
                fb.process_items(
                    assets=assets,
                    item_specs=["my-key=ytsearch1:x"],
                    extractor=lambda q: {"id": "ok"},
                    default_pick=-2,
                )
            self.assertFalse((assets / ".broll-failed").exists())

    def test_rgba_png_converted_and_post_convert_size_rechecked(self):
        with tempfile.TemporaryDirectory() as td:
            dest = pathlib.Path(td) / "alpha.jpg"
            # Solid-color uncompressed RGBA PNG (~307KB > 15KB, compresses to ~2KB JPEG <= 15KB)
            def download_tiny_after_jpeg(url, temp):
                img = Image.new("RGBA", (320, 240), (255, 255, 255, 128))
                img.save(temp, format="PNG", compress_level=0)
            with self.assertRaises(RuntimeError):
                fb.download_best_thumb(["tiny"], dest, downloader=download_tiny_after_jpeg)
            self.assertFalse(dest.exists())

            # Noisy RGBA PNG stays >15KB after JPEG conversion and composites alpha cleanly
            def download_noisy_rgba(url, temp):
                pixels = random.Random(7).randbytes(320 * 240 * 4)
                Image.frombytes("RGBA", (320, 240), pixels).save(temp, format="PNG")
            fb.download_best_thumb(["rgba"], dest, downloader=download_noisy_rgba)
            with Image.open(dest) as decoded:
                decoded.load()
                self.assertEqual(decoded.format, "JPEG")
                self.assertEqual(decoded.mode, "RGB")
            self.assertGreater(dest.stat().st_size, fb.MIN_THUMB_BYTES)

    def test_http_exception_falls_back_to_next_candidate(self):
        import http.client

        with tempfile.TemporaryDirectory() as td:
            dest = pathlib.Path(td) / "fallback.jpg"
            def download(url, temp):
                if url == "bad-http":
                    raise http.client.IncompleteRead(b"partial")
                self.image(temp, seed=9)
            fb.download_best_thumb(["bad-http", "good"], dest, downloader=download)
            self.assertTrue(dest.exists())

    def test_note2_preview_mode_does_not_publish_broll_data_js(self):
        with tempfile.TemporaryDirectory() as td:
            assets = pathlib.Path(td)
            (assets / "broll_data.js").write_text('window.BROLL_OLD = "keep";\n', encoding="utf-8")
            (assets / "broll_meta.json").write_text('{"old": {}}\n', encoding="utf-8")
            meta, js_lines = fb.process_items(
                assets=assets,
                item_specs=["new-clip=ytsearch1:demo"],
                extractor=lambda q: {"id": "vid1", "title": "Preview Title", "channel": "Chan"},
                downloader=lambda url, dest: self.image(dest, seed=11),
                preview_only=True,
                print_fn=lambda *args: None,
            )
            self.assertEqual(js_lines, [])
            self.assertIn("new-clip", meta)
            self.assertTrue((assets / ".broll-preview" / "new_clip.jpg").is_file())
            self.assertTrue((assets / ".broll-preview" / "preview_meta.json").is_file())
            # Live manifests must stay untouched and no .broll-failed marker created
            self.assertEqual((assets / "broll_data.js").read_text(encoding="utf-8"), 'window.BROLL_OLD = "keep";\n')
            self.assertFalse((assets / ".broll-failed").exists())


if __name__ == "__main__":
    unittest.main()
