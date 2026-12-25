import importlib.util
import json
import pathlib
import tempfile
import unittest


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


class TestFetchBrollThumb(unittest.TestCase):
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
            # Must NOT have written broll_data.js using stale file
            self.assertFalse((assets / "broll_data.js").exists())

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
                pathlib.Path(dest).write_bytes(b"\xff\xd8" + b"A" * 20000)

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


if __name__ == "__main__":
    unittest.main()
