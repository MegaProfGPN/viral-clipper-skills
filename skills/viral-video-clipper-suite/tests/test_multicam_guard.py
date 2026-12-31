import importlib.util
import pathlib
import tempfile
import unittest

from PIL import Image

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "scripts"


def load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS_DIR / filename)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


mg = load_module("multicam_guard", "multicam_guard.py")


class TestMulticamGuard(unittest.TestCase):
    def test_short_true_cutaway_is_never_absorbed_into_neighbor(self):
        # 10f CENLI -> hard cut -> 5f SAMUEL cutaway -> hard cut -> 10f CENLI
        labels = ["CENLI"] * 10 + ["SAMUEL"] * 5 + ["CENLI"] * 10
        diffs = [1.2] * (len(labels) - 1)
        diffs[9] = 62.4   # cut at frame 10
        diffs[14] = 62.3  # cut at frame 15

        cuts = mg.find_hard_cuts(diffs, threshold=15.0)
        self.assertEqual(cuts, [10, 15])

        shots = mg.segment_cut_aware_shots(labels, cuts)
        self.assertEqual(
            shots,
            [
                {"cam": "CENLI", "start_f": 0, "end_f": 10},
                {"cam": "SAMUEL", "start_f": 10, "end_f": 15},
                {"cam": "CENLI", "start_f": 15, "end_f": 25},
            ],
        )

    def test_isolated_single_frame_wobble_without_cut_is_healed(self):
        # Continuous CENLI shot with a 1-frame misclassified SAMUEL glitch (no visual cut)
        labels = ["CENLI"] * 15 + ["SAMUEL"] + ["CENLI"] * 14
        diffs = [2.0] * (len(labels) - 1)

        cuts = mg.find_hard_cuts(diffs, threshold=15.0)
        self.assertEqual(cuts, [])

        shots = mg.segment_cut_aware_shots(labels, cuts)
        self.assertEqual(shots, [{"cam": "CENLI", "start_f": 0, "end_f": 30}])

    def test_validate_shot_coverage_catches_gaps_overlaps_and_bad_end(self):
        ok = [
            {"cam": "CENLI", "start_f": 0, "end_f": 27},
            {"cam": "SAMUEL", "start_f": 27, "end_f": 98},
        ]
        self.assertEqual(mg.validate_shot_coverage(ok, 98), [])

        gap = [
            {"cam": "CENLI", "start_f": 0, "end_f": 26},
            {"cam": "SAMUEL", "start_f": 27, "end_f": 98},
        ]
        self.assertTrue(any("expected contiguous 26" in e for e in mg.validate_shot_coverage(gap, 98)))

        short = [{"cam": "CENLI", "start_f": 0, "end_f": 90}]
        self.assertTrue(any("expected total_frames 98" in e for e in mg.validate_shot_coverage(short, 98)))

    def test_build_frame_exact_trim_filter_uses_integer_frames(self):
        shots = [
            {"cam": "CENLI", "start_f": 0, "end_f": 27},
            {"cam": "SAMUEL", "start_f": 27, "end_f": 98},
        ]
        crop_map = {
            "CENLI": "crop=608:1080:1065:0,scale=1080:1920:flags=lanczos",
            "SAMUEL": "crop=608:1080:236:0,scale=1080:1920:flags=lanczos",
        }
        fc = mg.build_frame_exact_trim_filter(shots, crop_map, total_frames=98)
        self.assertIn("trim=start_frame=0:end_frame=27", fc)
        self.assertIn("trim=start_frame=27:end_frame=98", fc)
        self.assertNotIn("trim=start=", fc)
        self.assertIn("concat=n=2:v=1:a=0", fc)

        with self.assertRaises(KeyError):
            mg.build_frame_exact_trim_filter([{"cam": "UNKNOWN", "start_f": 0, "end_f": 10}], crop_map, 10)

    def test_audit_frames_and_cut_boundary_sheet_render(self):
        w, h = 60, 80
        # 20 frames: 0..9 dark, 10..19 warm; frame 11 flagged empty
        dark = bytes([20, 20, 25] * (w * h))
        warm = bytes([180, 120, 60] * (w * h))
        frames = [dark] * 10 + [warm] * 10
        shots = [
            {"cam": "CENLI", "start_f": 0, "end_f": 10},
            {"cam": "SAMUEL", "start_f": 10, "end_f": 20},
        ]

        triples = mg.cut_boundary_indices(shots, len(frames))
        self.assertEqual(triples, [(9, 10, 11)])

        flagged = mg.audit_frames(frames, lambda fr: fr[0] == 180)
        self.assertEqual(flagged, list(range(10, 20)))

        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "cuts.jpg"
            saved = mg.render_cut_boundary_sheet(frames, w, h, shots, out, fps=30.0)
            self.assertTrue(saved.is_file())
            with Image.open(saved) as im:
                self.assertEqual(im.size, (3 * w, h + 22))


if __name__ == "__main__":
    unittest.main()
