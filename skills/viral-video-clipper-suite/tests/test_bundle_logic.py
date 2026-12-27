"""Regression checks for real pack installs and media data, using temporary workspaces."""
import os
import re
import base64
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "skills/viral-video-clipper-suite/scripts"
sys.path.insert(0, str(SCRIPTS))
from PIL import Image
import fetch_broll_thumb as broll
import transcribe_clip as transcribe


def fake_image(url, target):
    seed = 1 if "/first/" in url else 2
    pixels = random.Random(seed).randbytes(320 * 180 * 3)
    Image.frombytes("RGB", (320, 180), pixels).save(target, "JPEG", quality=90)


def publish(assets, key, identity="first"):
    return broll.process_items(
        assets, [key + "=fixture"], extractor=lambda _: {"id": identity},
        downloader=fake_image, print_fn=lambda *_: None,
    )


def find_powershell():
    return shutil.which("pwsh") or shutil.which("powershell.exe") or shutil.which("powershell")


class Audit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="clipper-audit-")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.assets = self.base / "assets"

    @unittest.skipUnless(find_powershell(), "PowerShell required")
    def test_I1_external_skill_is_not_installed_automatically(self):
        # Simulate a local opt-in, without downloading anything.
        src = self.base / "bundle"
        work = self.base / "project"
        work.mkdir()
        for rel in ("external-skills.json", "tools/sync_skills.py",
                    "skills/clipper/scripts/install.ps1", "packs/packs.json"):
            (src / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, src / rel)
        name = "openchatcut"
        manifest = json.loads((src / "external-skills.json").read_text("utf-8"))
        self.assertIn(name, manifest["skills"])
        packs = json.loads((src / "packs/packs.json").read_text("utf-8"))["packs"]
        for n in [name, *packs["gaming"]["install_skills"]]:
            d = src / "skills" / n
            d.mkdir(parents=True, exist_ok=True)
            (d / "SKILL.md").write_text(
                f"---\nname: {n}\ndescription: Synthetic example.\n---\n", encoding="utf-8")
        for rel in ("ffmpeg-skill/scripts/check.py", "viral-video-clipper-suite/scripts/render.mjs"):
            f = src / "skills" / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("# fixture", encoding="utf-8")
        def install(*flags):
            ps = find_powershell()
            command = [ps, "-NoProfile"]
            if Path(ps).name.lower().startswith("powershell"):
                command.extend(["-ExecutionPolicy", "Bypass"])
            command.extend(["-File", str(src / "skills/clipper/scripts/install.ps1"),
                            "-Workspace", str(work), "-SourceSkills", str(src / "skills"), *flags])
            return subprocess.run(command, cwd=src, capture_output=True, timeout=120)

        for flags in ([], ["-Pack", "all"], ["-Pack", "gaming"]):
            p = install(*flags)
            self.assertEqual(p.returncode, 0, p.stderr[-400:])
            self.assertTrue((work / ".agents/skills/clipper/SKILL.md").is_file())
            self.assertFalse((work / ".agents/skills" / name).exists(),
                             "External skill copied automatically.")

        (src / "skills/chat-spike-finder/SKILL.md").unlink()
        for flags in ([], ["-Repair"]):
            p = install("-Pack", "gaming", *flags)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn(b"chat-spike-finder", p.stdout + p.stderr)

    def test_pack_registration_and_git_filter(self):
        repo = self.base / "repo"
        tools = repo / "tools"
        tools.mkdir(parents=True)
        for name in ("build_packs.py", "sync_skills.py"):
            shutil.copyfile(ROOT / "tools" / name, tools / name)
        (repo / "packs").mkdir()
        (repo / "packs/packs.json").write_text("{}", encoding="utf-8")
        (repo / "skills-lock.json").write_text('{"skills": {}}', encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)

        def skill(folder):
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text(
                f"---\nname: {folder.name}\ndescription: Sample.\n---\n", encoding="utf-8")

        skill(repo / "skills/viral-video-clipper-suite")
        demo = self.base / "aaa-local-demo"
        skill(demo)
        def add(*flags):
            return subprocess.run([sys.executable, "tools/sync_skills.py", "add", str(demo),
                                   "--yes", *flags], cwd=repo, capture_output=True, timeout=30)
        self.assertNotEqual(add().returncode, 0)
        self.assertFalse((repo / "skills/aaa-local-demo").exists())
        (demo / ".gitignore").write_text("config.dat\n", encoding="utf-8")
        (demo / "config.dat").write_text("needed", encoding="utf-8")
        self.assertIn(b"ignored by Git", add("--pack", "gaming").stdout)
        self.assertFalse((repo / "skills/aaa-local-demo").exists())
        (demo / ".gitignore").unlink()
        # Incomplete fixture should roll back the index, lock and destination.
        self.assertNotEqual(add("--pack", "gaming").returncode, 0)
        self.assertFalse((repo / "skills/aaa-local-demo").exists())
        self.assertEqual(json.loads((repo / "skills-lock.json").read_text()), {"skills": {}})
        self.assertEqual((repo / "packs/packs.json").read_text(), "{}")
        catalog = json.loads((ROOT / "packs/packs.json").read_text(encoding="utf-8"))
        names = set(catalog["required_for_pack_install"])
        for pack in catalog["packs"].values():
            names.update(pack["companion_skills"])
        for name in names - {"viral-video-clipper-suite"}:
            skill(repo / "skills" / name)
        shutil.copyfile(ROOT / "skills-lock.json", repo / "skills-lock.json")
        result = add("--pack", "gaming")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        manifest = json.loads((repo / "packs/packs.json").read_text(encoding="utf-8"))
        self.assertIn(demo.name, manifest["packs"]["gaming"]["primary_skills"])
        subprocess.run([sys.executable, "tools/build_packs.py", "--check"], cwd=repo, check=True)

    def test_preview_is_the_published_image(self):
        def extract(_):
            return {"id": "first"}
        broll.process_items(self.assets, ["intro=fixture"], extract,
                            downloader=fake_image, preview_only=True)
        meta, _ = publish(self.assets, "intro", "second")
        self.assertEqual(meta["intro"]["id"], "first")
        self.assertTrue((self.assets / "intro.jpg").read_bytes() ==
                        (self.assets / ".broll-preview/intro.jpg").read_bytes())

    def test_chat_counts_duration_and_console_encoding(self):
        script = ROOT / "skills/chat-spike-finder/scripts/find_chat_spikes.py"
        source = self.base / "chat.jsonl"
        msg = {"runs": [{"text": chr(0x1f602)}]}
        item = {"liveChatTextMessageRenderer": {"message": msg}}
        add = {"addChatItemAction": {"item": item}}
        remove = {"markChatItemAsDeletedAction": {"targetItemId": "demo"}}
        for actions, count, flags, end in [
                ([remove], 0, [], None), ([add] * 6, 6, [], 335),
                ([add] * 6, 6, ["--duration", "316"], 316)]:
            event = {"videoOffsetTimeMsec": "300000", "actions": actions}
            source.write_text(json.dumps({"replayChatItemAction": event}), encoding="utf-8")
            out = self.base / "spikes.json"
            subprocess.run([sys.executable, str(script), str(source), "--out", str(out), *flags],
                           capture_output=True, env={**os.environ, "PYTHONIOENCODING": "cp1252"},
                           check=True, timeout=20)
            data = json.loads(out.read_text("utf-8"))
            self.assertEqual(data["total_messages"], count)
            if count:
                self.assertEqual(data["spikes"][0]["clip_end"], end)
                self.assertEqual(data["spikes"][0]["sample_messages"][0], chr(0x1f602))

    def test_editor_and_shared_youtube_files(self):
        runtime = ROOT / "tools/cut-as-code-editor/runtime"
        subprocess.run([sys.executable, "-c",
                        "import protocol_service, export_project; export_project._dependencies()"],
                       cwd=runtime, check=True, timeout=30)
        for skill in (ROOT / "skills").glob("yt-*/SKILL.md"):
            text = skill.read_text(encoding="utf-8")
            paths = re.findall(r"\.\./(?:yt-repurposer/support/|\.\./)(?:references|scripts)/[\w.-]+", text)
            self.assertTrue(paths, skill)
            for rel in paths:
                self.assertTrue((skill.parent / rel).is_file(), rel)

    def test_I2_copy_uses_its_own_thumbnail(self):
        publish(self.assets, "intro")
        target = self.base / "copy/assets"
        shutil.copytree(self.assets, target)
        publish(self.assets, "intro", "second")
        publish(target, "outro", "second")
        local = base64.b64encode((target / "intro.jpg").read_bytes()).decode()
        js = (target / "broll_data.js").read_text("utf-8")
        self.assertTrue(local in js, "Copy did not embed the local intro.")

    def check_preservation(self, damaged, content):
        publish(self.assets, "intro")
        js = self.assets / "broll_data.js"
        old_js = js.read_bytes()
        f = self.assets / damaged
        if content is None:
            f.unlink()
        else:
            f.write_bytes(content)
        try:
            publish(self.assets, "outro", "second")
        except (OSError, RuntimeError, ValueError):
            self.assertTrue(js.read_bytes() == old_js, "Published data changed on failure.")
            return
        # Recovery is also valid if the original image is retained.
        self.assertTrue(old_js.split(b"base64,", 1)[1].split(b'"', 1)[0] in js.read_bytes(),
                        "Existing image silently lost or corrupted.")

    def test_I3_unreadable_metadata(self):
        self.check_preservation("broll_meta.json", b'{"intro":')

    def test_I3_missing_jpeg(self):
        self.check_preservation("intro.jpg", None)

    def test_I3_invalid_jpeg(self):
        self.check_preservation("intro.jpg", b"invalid JPEG data")

    def test_I4_unrelated_publish_does_not_clear_failed_intro(self):
        publish(self.assets, "intro")

        def fail(_):
            raise RuntimeError("fixture failure")

        with self.assertRaises(RuntimeError):
            broll.process_items(self.assets, ["intro=fixture"], extractor=fail)
        marker = self.assets / ".broll-failed"
        self.assertTrue(marker.is_file())
        try:
            publish(self.assets, "outro", "second")
        except (OSError, RuntimeError, ValueError):
            pass
        self.assertTrue(marker.is_file(), "Unrelated update cleared failure.")

    def test_I5_dependency_failure_marks_stale_transcript(self):
        audio = self.base / "input.wav"
        import wave
        with wave.open(str(audio), "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            wav.writeframes(b"\0\0" * 16000)
        transcribe.write_transcript_batch(
            self.base, {"words": [{"text": "Lama", "start": 0.1, "end": 0.6}]},
            [{"start": 0.1, "end": 0.8, "words": [["Lama", 0.1]]}],
        )
        with patch.dict(sys.modules, {"faster_whisper": None}):
            try:
                transcribe.main([str(audio), str(self.base)])
            except (ImportError, RuntimeError, SystemExit):
                pass
        self.assertTrue((self.base / ".subs-failed").is_file(),
                        "Stale subtitles remain unmarked.")

    def test_I6_pack_output_parity(self):
        for flags in ([], ["-S"]):
            p = subprocess.run([sys.executable, "-B", *flags, "tools/build_packs.py", "--check"],
                               cwd=ROOT, capture_output=True, timeout=120)
            self.assertEqual(p.returncode, 0, (p.stdout + p.stderr)[-600:])


if __name__ == "__main__":
    unittest.main(verbosity=2)
