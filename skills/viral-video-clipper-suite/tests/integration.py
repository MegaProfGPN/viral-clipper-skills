"""Offline integration tests. Requires FFmpeg/ffprobe, pwsh, Node, Playwright and Chrome."""
import array
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SUITE = Path(__file__).resolve().parents[1]
SCRIPTS = SUITE / "scripts"
PS_EXE = shutil.which("pwsh") or shutil.which("powershell") or "powershell"
PS_BASE = (PS_EXE, "-NoProfile", "-ExecutionPolicy", "Bypass") if Path(PS_EXE).stem.lower() == "powershell" else (PS_EXE, "-NoProfile")
sys.path.insert(0, str(SCRIPTS))
from transcribe_clip import decode_pcm


class Pipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="clipper #")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cmd(self, *args, code=0, contains=None):
        run = subprocess.run(args, cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             timeout=120, encoding="utf-8", errors="replace")
        self.assertEqual(run.returncode, code, run.stdout)
        if contains:
            self.assertIn(contains, run.stdout)
        return run.stdout

    def video(self, size="180x320", *options):
        self.cmd("ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=red:s={size}:r=30:d=1",
                 *options, "-c:v", "libx264", "-pix_fmt", "yuv420p", "talk_mixed.mp4")

    def page(self, scene="", duration=1, subs=True):
        html = (SUITE / "templates/subtitled.html").read_text(encoding="utf-8")
        html = re.sub('<link rel="stylesheet".*?>', '', html)
        html = re.sub('const FONTS = .*?;', 'const FONTS = [];', html)
        html = html.replace("DURATION = 30;", f"DURATION = {duration};")
        html = re.sub(r'const SCENES = \[.*?\];', f'const SCENES = [{scene}];', html, flags=re.S)
        (self.root / "page.html").write_text(html, encoding="utf-8")
        (self.root / "transcript.json").write_text('{"words":[{"text":"OK","start":0.8,"end":0.96}]}')
        if subs:
            (self.root / "sub_data.js").write_text('window.SUBS=[{"start":0.8,"end":1,"words":[["OK",0.8]]}];')

    def render(self, *args, **kwargs):
        return self.cmd("node", SCRIPTS / "render.mjs", "page.html", *args, **kwargs)

    def test_late_audio_and_shifted_video(self):
        for origin in (0, 2):
            with self.subTest(origin=origin):
                path = self.root / f"audio-{origin}.mp4"
                self.cmd("ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=180x320:d=2:r=30",
                         "-itsoffset", "1", "-f", "lavfi", "-i", "anoisesrc=d=1:r=16000:seed=1",
                         "-output_ts_offset", str(origin), "-c:a", "aac", "-c:v", "libx264", path)
                samples = array.array("f", decode_pcm(path))
                self.assertGreater(len(samples), 31000)
                self.assertLess(max(map(abs, samples[:14400])), 0.001)
                self.assertGreater(max(map(abs, samples[16700:])), 0.1)

    def test_invalid_scenes(self):
        self.video()
        for start, end in [(0.8, 0.4), (0.3, 1.2), (-1, 0.9), (0, 0.1)]:
            with self.subTest(start=start, end=end):
                self.page(f'{{from:{start},to:{end},kind:"overlay",draw:()=>{{}}}}')
                self.render("--check", code=1, contains="scene 0")

    def test_duration_mismatch(self):
        self.video()
        self.page(duration=0.6)
        for option in ("--check", "film.mp4"):
            self.render(option, code=1, contains="DURATION mismatch")
        self.assertFalse((self.root / "film.mp4").exists())

    def test_cross_layer(self):
        self.video()
        self.page("""{from:0.4,to:1,kind:"overlay",draw:()=>{
          ctx.font="800 54px sans-serif"; ctx.textAlign="center"; ctx.textBaseline="middle";
          ctx.fillText("OVERLAY",540,1460);
        }}""")
        # Move the subtitle into the visible overlay interval (0.2 to 0.8).
        (self.root / "sub_data.js").write_text('window.SUBS=[{"start":0,"end":1,"words":[["OK",0]]}];')
        self.render("--check", code=2, contains="overlaps B-roll text")

    def test_missing_subtitles(self):
        self.video()
        self.page(subs=False)
        self.render("--check", code=2, contains="window.SUBS")
        self.render("film.mp4", "--require-subtitles", code=2, contains="window.SUBS")
        self.assertFalse((self.root / "film.mp4").exists())

    def test_out_of_range_subtitles(self):
        self.video()
        self.page()
        (self.root / "sub_data.js").write_text('window.SUBS=[{"start":3,"end":4,"words":[["OK",3]]}];')
        self.render("--check", code=2, contains="No visible subtitles")
        self.render("film.mp4", code=2, contains="No visible subtitles")
        self.assertFalse((self.root / "film.mp4").exists())

    def test_no_subs_export_still_checks_face(self):
        self.video()
        self.page("""{from:0.3,to:1,kind:"overlay",draw:()=>{
          ctx.fillStyle="white";ctx.fillRect(200,240,680,740);
        }}""")
        for name in ("--check", "face.mp4", "face.mov", "face.webm"):
            with self.subTest(output=name):
                self.render(name, "--no-subs", code=2, contains="% of FACE")
                self.assertFalse((self.root / name).exists())

    def test_every_subtitle_needs_its_own_visible_frame(self):
        self.video()
        self.page()
        first = {"start":0.1, "end":0.4, "words":[["ONE",0.1]]}
        for start, end in [(2, 2.5), (0.51, 0.52), (0.8, 1.4)]:
            with self.subTest(start=start):
                second = {"start":start, "end":end, "words":[["TWO",start]]}
                (self.root / "sub_data.js").write_text("window.SUBS=" + json.dumps([first, second]))
                self.render("film.mp4", "--require-subtitles", code=2, contains="SUBS[1]")
                self.assertFalse((self.root / "film.mp4").exists())
        second = {"start":0.4, "end":1.0, "words":[["TWO",0.4]]}
        (self.root / "sub_data.js").write_text("window.SUBS=" + json.dumps([first, second]))
        self.render("--check")

    def test_no_subs_disables_nonempty_data(self):
        self.video()
        self.page()
        self.render("--check", "--no-subs")
        self.render("plain.mp4", "--no-subs")
        self.render("preview", "--stills", "0.9s", "--no-subs")
        for name, seek in [("plain.mp4", ["-ss", "0.9"]), ("preview-0.90s.jpg", [])]:
            pixels = subprocess.check_output(["ffmpeg", "-v", "error", *seek, "-i", self.root / name,
                                              "-frames:v", "1", "-vf", "scale=180:320,crop=100:48:40:220",
                                              "-pix_fmt", "gray", "-f", "rawvideo", "-"])
            self.assertLess(max(pixels), 125)

    def test_failed_broll_blocked(self):
        self.video()
        self.page()
        (self.root / "assets").mkdir()
        (self.root / "assets/.broll-failed").touch()
        self.render("--check", code=1, contains="B-roll refresh failed")

    def test_last_frames_visible(self):
        self.video()
        self.page(duration=29/30)
        self.render("film.mp4", "--require-subtitles", contains="6/30 frames")
        output = self.root / "film.mp4"
        count = self.cmd("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                         "stream=nb_frames", "-of", "csv=p=0", output)
        self.assertEqual(int(count.strip()), 30)
        pixels = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", "0.93", "-i", output,
                                          "-frames:v", "1", "-vf", "crop=100:48:40:220",
                                          "-pix_fmt", "gray", "-f", "rawvideo", "-"])
        self.assertGreater(max(pixels), 140)

    def compress(self, *options, **kwargs):
        return self.cmd(*PS_BASE, "-File", SCRIPTS / "compress_reels.ps1",
                        "-InputPath", "talk_mixed.mp4", "-OutputPath", "out.mp4", *options, **kwargs)

    def test_validator_required(self):
        self.video("320x240")
        self.compress("-CheckScript", "absent.py", code=1, contains="validator missing")
        self.assertFalse((self.root / "out.mp4").exists())
        self.compress(code=1, contains="aspect")
        self.compress("-SkipCheck", contains="UNCHECKED")

    def test_bt709_conversion(self):
        self.video("180x320", "-vf", "setparams=colorspace=smpte170m:color_trc=smpte170m:color_primaries=smpte170m")
        self.compress()
        probe = json.loads(self.cmd("ffprobe", "-v", "error", "-show_entries",
                                    "stream=color_space,color_transfer,color_primaries:frame=color_space,color_transfer,color_primaries",
                                    "-of", "json", "out.mp4"))
        for item in probe["frames"] + probe["streams"]:
            for field in ("color_space", "color_transfer", "color_primaries"):
                self.assertEqual(item[field], "bt709")
        data = self.cmd("ffmpeg", "-v", "error", "-i", "out.mp4", "-vf",
                        "signalstats,metadata=print:file=-", "-frames:v", "1", "-f", "null", "-")
        self.assertAlmostEqual(float(re.search(r"YAVG=([\d.]+)", data)[1]), 73, delta=2)

    def test_partial_color_tags(self):
        self.video("180x320", "-vf", "setparams=colorspace=smpte170m")
        self.compress(contains="Assuming smpte170m")

    def test_fp_boundary_scene_frame(self):
        # 0.8 - 6/30 = 0.6000000000000001: kindAt/kindOf must agree with firstFrame/draw.
        self.video()
        self.page('{from:0.8,to:1.0,kind:"overlay",draw:()=>{ctx.fillStyle="#EAE2D3";ctx.fillRect(100,1040,200,100);}}')
        self.render("--check", "--no-subs")

    def test_incomplete_bt2020_matrix_rejected(self):
        for matrix in ("bt2020nc", "bt2020c"):
            with self.subTest(matrix=matrix):
                self.video("180x320", "-vf", "setparams=colorspace=" + matrix)
                self.compress("-SkipCheck", "-UntaggedColor", "bt709", code=1, contains="Incomplete BT.2020")
                self.assertFalse((self.root / "out.mp4").exists())
                (self.root / "talk_mixed.mp4").unlink()

    def test_hdr_and_bt2020_rejected(self):
        self.video("180x320", "-vf", "setparams=colorspace=bt2020nc:color_trc=smpte2084:color_primaries=bt2020")
        self.compress("-SkipCheck", code=1, contains="HDR/BT.2020 input needs tone mapping")

    def test_odd_dimensions_bt709_conversion(self):
        self.cmd("ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=red:s=181x321:r=30:d=1",
                 "-vf", "setparams=colorspace=smpte170m:color_trc=smpte170m:color_primaries=smpte170m",
                 "-c:v", "libx264", "-pix_fmt", "yuv444p", "talk_mixed.mp4")
        self.compress("-SkipCheck", contains="UNCHECKED")
        probe = json.loads(self.cmd("ffprobe", "-v", "error", "-select_streams", "V:0",
                                    "-show_entries", "stream=width,height,color_space,color_transfer,color_primaries",
                                    "-of", "json", "out.mp4"))
        stream = probe["streams"][0]
        self.assertEqual((stream["width"], stream["height"]), (182, 322))
        self.assertEqual(stream["color_space"], "bt709")

    def test_installer_git_failure(self):
        script = SUITE.parent / "clipper/scripts/install.ps1"
        keep = self.root / ".tmp-clipper-skills/kept.txt"
        keep.parent.mkdir()
        keep.write_text("keep")
        # Simulate git fetch failure without contacting GitHub.
        self.cmd(*PS_BASE, "-Command",
                 "function git { $global:LASTEXITCODE = if ($args -contains 'fetch') {128} else {0} }; "
                 "& '" + str(script).replace("'", "''") + "' -Revision ('a' * 40)",
                 code=1, contains="Cannot fetch the requested commit")
        self.assertEqual(keep.read_text(), "keep")
        self.assertFalse((self.root / ".agents").exists())

    def test_installer(self):
        script = SUITE.parent / "clipper/scripts/install.ps1"
        source = self.root / "source"
        keep = self.root / ".tmp-clipper-skills/kept.txt"
        keep.parent.mkdir()
        keep.write_text("keep")
        for f in ("clipper/SKILL.md", "viral-video-clipper-suite/SKILL.md",
                  "viral-video-clipper-suite/scripts/render.mjs", "ffmpeg-skill/SKILL.md",
                  "ffmpeg-skill/scripts/check.py"):
            (source / f).parent.mkdir(parents=True, exist_ok=True)
            (source / f).write_text("fixture")
        import shutil
        (self.root / "tools").mkdir()
        shutil.copyfile(SUITE.parents[1] / "tools/sync_skills.py", self.root / "tools/sync_skills.py")
        for name in ("clipper", "viral-video-clipper-suite", "ffmpeg-skill"):
            (source / name / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Example\n---\n")
        cmd = (*PS_BASE, "-File", script, "-SourceSkills", source)
        self.cmd(*cmd, contains="Installed 3 of 3")
        master = self.root / ".agents/skills/viral-video-clipper-suite/SKILL.md"
        original = master.read_text()
        self.cmd(sys.executable, ".agents/tools/sync_skills.py")
        self.cmd(sys.executable, ".agents/tools/sync_skills.py", "--check", contains="3 skills validated")
        master.write_text("local")
        custom = self.root / ".agents/skills/ffmpeg-skill/SKILL.md"
        custom.write_text("custom edit")
        self.cmd(*cmd, contains="Installed 0 of 3")
        self.assertEqual(master.read_text(), "local")
        self.cmd(*cmd, "-UpdateCore", contains="Installed 2 of 3")
        self.assertEqual(master.read_text(), original)
        self.assertEqual(custom.read_text(), "custom edit")
        saved = list((self.root / ".agents/clipper-backups").glob("*/viral-video-clipper-suite/SKILL.md"))
        self.assertEqual(saved[0].read_text(), "local")
        self.assertEqual(keep.read_text(), "keep")

    def check_default_installer(self, program, major):
        exe = shutil.which(program)
        if not exe:
            self.skipTest(program + " is unavailable")
        args = (exe, "-NoProfile")
        if major == 5:
            args += ("-ExecutionPolicy", "Bypass")
        version = self.cmd(*args, "-Command", "$PSVersionTable.PSVersion.ToString()").strip()
        self.assertTrue(version.startswith("5.1." if major == 5 else "7."), version)
        script = SUITE.parent / "clipper/scripts/install.ps1"
        ws = self.root / "default-ws"
        ws.mkdir()
        self.cmd(*args, "-File", script, "-Workspace", ws, contains="Installed")
        self.assertTrue((ws / ".agents/skills/viral-video-clipper-suite/SKILL.md").is_file())
        self.cmd(sys.executable, ws / ".agents/tools/sync_skills.py", "--check", contains="skills validated")

    def test_installer_default_source_skills_ps51(self):
        self.check_default_installer("powershell.exe", 5)

    def test_installer_default_source_skills_ps7(self):
        self.check_default_installer("pwsh", 7)

    def test_e2_installer_filters_private_env_and_logs_and_preserves_dest_config(self):
        script = SUITE.parent / "clipper/scripts/install.ps1"
        source = self.root / "src-e2"
        for f in ("clipper/SKILL.md", "viral-video-clipper-suite/SKILL.md",
                  "viral-video-clipper-suite/scripts/render.mjs", "ffmpeg-skill/SKILL.md",
                  "ffmpeg-skill/scripts/check.py", "youtube-clipper/SKILL.md"):
            (source / f).parent.mkdir(parents=True, exist_ok=True)
            name = Path(f).parent.name
            if f.endswith("SKILL.md"):
                (source / f).write_text(f"---\nname: {name}\ndescription: Example\n---\n")
            else:
                (source / f).write_text("fixture")
        (self.root / "tools").mkdir()
        shutil.copyfile(SUITE.parents[1] / "tools/sync_skills.py", self.root / "tools/sync_skills.py")

        # Dirty files in source bundle (both core and sub-skill)
        for rel in ("youtube-clipper/.env", "youtube-clipper/debug.log",
                    "youtube-clipper/__pycache__/x.pyc", "viral-video-clipper-suite/.env",
                    "viral-video-clipper-suite/debug.log"):
            p = source / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("DIRTY=1")
        (source / "youtube-clipper/.env.example").write_text("EXAMPLE=1")

        ws = self.root / "ws-e2"
        ws.mkdir()
        cmd = (*PS_BASE, "-File", script, "-Workspace", ws, "-SourceSkills", source)
        self.cmd(*cmd, contains="Installed 4 of 4")

        # Private/log/cache files must NOT be copied; .env.example MUST be copied
        self.assertFalse((ws / ".agents/skills/youtube-clipper/.env").exists())
        self.assertFalse((ws / ".agents/skills/youtube-clipper/debug.log").exists())
        self.assertFalse((ws / ".agents/skills/youtube-clipper/__pycache__").exists())
        self.assertFalse((ws / ".agents/skills/viral-video-clipper-suite/.env").exists())
        self.assertFalse((ws / ".agents/skills/viral-video-clipper-suite/debug.log").exists())
        self.assertTrue((ws / ".agents/skills/youtube-clipper/.env.example").is_file())

        # Create personal configs at destination, then run -UpdateCore and confirm they stay intact
        dest_sub_env = ws / ".agents/skills/youtube-clipper/.env"
        dest_core_env = ws / ".agents/skills/viral-video-clipper-suite/.env"
        dest_sub_env.write_text("USER_YT_SECRET=keep")
        dest_core_env.write_text("USER_CORE_SECRET=keep")
        self.cmd(*cmd, "-UpdateCore", contains="Installed 2 of 4")
        self.assertEqual(dest_sub_env.read_text(), "USER_YT_SECRET=keep")
        self.assertEqual(dest_core_env.read_text(), "USER_CORE_SECRET=keep")
        self.assertTrue(list((ws / ".agents/clipper-backups").glob("*/viral-video-clipper-suite/SKILL.md")))

    def test_g1_add_skill_reinstall_without_updatecore_and_resync_workspace(self):
        script = SUITE.parent / "clipper/scripts/install.ps1"
        bundle = self.root / "bundle-g1"
        source = bundle / "skills"
        for f in ("clipper/SKILL.md", "viral-video-clipper-suite/SKILL.md",
                  "viral-video-clipper-suite/scripts/render.mjs", "ffmpeg-skill/SKILL.md",
                  "ffmpeg-skill/scripts/check.py"):
            (source / f).parent.mkdir(parents=True, exist_ok=True)
            name = Path(f).parent.name
            if f.endswith("SKILL.md"):
                (source / f).write_text(f"---\nname: {name}\ndescription: Example {name}.\n---\n", encoding="utf-8")
            else:
                (source / f).write_text("fixture", encoding="utf-8")
        (bundle / "tools").mkdir()
        shutil.copyfile(SUITE.parents[1] / "tools/sync_skills.py", bundle / "tools/sync_skills.py")
        self.cmd(sys.executable, bundle / "tools/sync_skills.py")

        ws = self.root / "ws-g1"
        ws.mkdir()
        install_cmd = (*PS_BASE, "-File", script, "-Workspace", ws, "-SourceSkills", source)
        self.cmd(*install_cmd, contains="Installed 3 of 3")
        self.cmd(sys.executable, ws / ".agents/tools/sync_skills.py", "--check", contains="3 skills validated")

        # Local workspace edits and settings must survive adding a new skill without -UpdateCore
        ws_env = ws / ".env"
        ws_env.write_text("LOCAL_KEEP=1\n", encoding="utf-8")
        master_md = ws / ".agents/skills/viral-video-clipper-suite/SKILL.md"
        master_before = master_md.read_text(encoding="utf-8") + "\n<!-- local-core-note -->\n"
        master_md.write_text(master_before, encoding="utf-8")
        custom_cfg = ws / ".agents/skills/ffmpeg-skill/local-settings.json"
        custom_cfg.write_text('{"preset": "user-custom"}\n', encoding="utf-8")

        # Add a 4th skill in the source bundle and reinstall WITHOUT -UpdateCore
        extra = source / "extra-helper"
        extra.mkdir()
        (extra / "SKILL.md").write_text("---\nname: extra-helper\ndescription: Fourth skill.\n---\n", encoding="utf-8")
        self.cmd(sys.executable, bundle / "tools/sync_skills.py")
        self.cmd(*install_cmd, contains="Installed 1 of 4")

        # Installer automatically syncs & checks workspace index without requiring -UpdateCore
        self.cmd(sys.executable, ws / ".agents/tools/sync_skills.py", "--check", contains="4 skills validated")
        ws_index = (ws / ".agents/skills/viral-video-clipper-suite/references/skills-index.md").read_text(encoding="utf-8")
        self.assertEqual(ws_index.count("| `extra-helper` |"), 1)
        self.assertEqual(master_md.read_text(encoding="utf-8"), master_before)
        self.assertEqual(ws_env.read_text(encoding="utf-8"), "LOCAL_KEEP=1\n")
        self.assertEqual(custom_cfg.read_text(encoding="utf-8"), '{"preset": "user-custom"}\n')
        self.assertFalse((ws / "docs").exists())
        self.assertFalse((ws / "skills-lock.json").exists())

        # Manually dropping a 5th skill without running install.ps1 makes --check flag stale index until regenerated
        manual_skill = ws / ".agents/skills/manual-fifth"
        manual_skill.mkdir()
        (manual_skill / "SKILL.md").write_text("---\nname: manual-fifth\ndescription: Manual fifth skill.\n---\n", encoding="utf-8")
        self.cmd(sys.executable, ws / ".agents/tools/sync_skills.py", "--check", code=1, contains="Index file is stale")
        self.cmd(sys.executable, ws / ".agents/tools/sync_skills.py")
        self.cmd(sys.executable, ws / ".agents/tools/sync_skills.py", "--check", contains="5 skills validated")

    def test_p1_standalone_clipper_folder_clones_main_and_installs(self):
        script_src = SUITE.parent / "clipper/scripts/install.ps1"
        # Build a local git repo on branch 'main' acting as upstream bundle
        origin = self.root / "origin-bundle"
        src_skills = origin / "skills"
        for f in ("clipper/SKILL.md", "viral-video-clipper-suite/SKILL.md",
                  "viral-video-clipper-suite/scripts/render.mjs", "ffmpeg-skill/SKILL.md",
                  "ffmpeg-skill/scripts/check.py"):
            (src_skills / f).parent.mkdir(parents=True, exist_ok=True)
            name = Path(f).parent.name
            if f.endswith("SKILL.md"):
                (src_skills / f).write_text(f"---\nname: {name}\ndescription: Bundle {name}.\n---\n", encoding="utf-8")
            else:
                (src_skills / f).write_text("fixture", encoding="utf-8")
        (src_skills / "clipper/scripts").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(script_src, src_skills / "clipper/scripts/install.ps1")
        (origin / "tools").mkdir()
        shutil.copyfile(SUITE.parents[1] / "tools/sync_skills.py", origin / "tools/sync_skills.py")
        self.cmd(sys.executable, origin / "tools/sync_skills.py")
        self.cmd("git", "-C", origin, "init", "-q", "-b", "main")
        self.cmd("git", "-C", origin, "config", "user.email", "test@example.com")
        self.cmd("git", "-C", origin, "config", "user.name", "Test")
        self.cmd("git", "-C", origin, "add", ".")
        self.cmd("git", "-C", origin, "commit", "-q", "-m", "init bundle")
        head_sha = self.cmd("git", "-C", origin, "rev-parse", "HEAD").strip()

        # Copy ONLY standalone clipper/ folder (no sibling tools/sync_skills.py)
        standalone = self.root / "global-config" / "skills" / "clipper"
        (standalone / "scripts").mkdir(parents=True)
        shutil.copyfile(src_skills / "clipper/SKILL.md", standalone / "SKILL.md")
        shutil.copyfile(script_src, standalone / "scripts/install.ps1")
        standalone_script = standalone / "scripts/install.ps1"

        # Declining confirmation aborts cleanly without installing
        ws_abort = self.root / "ws-p1-abort"
        ws_abort.mkdir()
        declined = subprocess.run(
            [*PS_BASE, "-File", str(standalone_script), "-Workspace", str(ws_abort), "-RepoUrl", str(origin)],
            input="n\n",
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=60,
            encoding="utf-8",
            errors="replace",
        )
        self.assertNotEqual(declined.returncode, 0, declined.stdout)
        self.assertFalse((ws_abort / ".agents").exists())

        # Approving (-Yes) clones main, prints SHA, installs complete bundle, runs sync, and cleans up
        ws_ok = self.root / "ws-p1-ok"
        ws_ok.mkdir()
        out = self.cmd(
            *PS_BASE, "-File", standalone_script,
            "-Workspace", ws_ok, "-RepoUrl", str(origin), "-Yes",
            contains=head_sha,
        )
        self.assertIn("Installed 3 of 3", out)
        self.assertTrue((ws_ok / ".agents/skills/viral-video-clipper-suite/SKILL.md").is_file())
        self.assertTrue((ws_ok / ".agents/tools/sync_skills.py").is_file())
        self.cmd(sys.executable, ws_ok / ".agents/tools/sync_skills.py", "--check", contains="3 skills validated")

    def test_p2_incomplete_skill_reported_and_repair_restores_missing_only(self):
        script = SUITE.parent / "clipper/scripts/install.ps1"
        bundle = self.root / "bundle-p2"
        source = bundle / "skills"
        for f in ("clipper/SKILL.md", "viral-video-clipper-suite/SKILL.md",
                  "viral-video-clipper-suite/scripts/render.mjs", "ffmpeg-skill/SKILL.md",
                  "ffmpeg-skill/scripts/check.py", "faster-whisper/SKILL.md",
                  "faster-whisper/notes.md"):
            (source / f).parent.mkdir(parents=True, exist_ok=True)
            name = Path(f).parent.name
            if f.endswith("SKILL.md"):
                (source / f).write_text(f"---\nname: {name}\ndescription: Example {name}.\n---\n", encoding="utf-8")
            elif f.endswith("notes.md"):
                (source / f).write_text("original notes\n", encoding="utf-8")
            else:
                (source / f).write_text("fixture", encoding="utf-8")
        (bundle / "tools").mkdir()
        shutil.copyfile(SUITE.parents[1] / "tools/sync_skills.py", bundle / "tools/sync_skills.py")
        self.cmd(sys.executable, bundle / "tools/sync_skills.py")

        ws = self.root / "ws-p2"
        ws.mkdir()
        base_cmd = (*PS_BASE, "-File", script, "-Workspace", ws, "-SourceSkills", source)
        self.cmd(*base_cmd, contains="Installed 4 of 4")

        # Keep user .env and custom edit, then delete faster-whisper/SKILL.md
        fw_dir = ws / ".agents/skills/faster-whisper"
        (fw_dir / ".env").write_text("WHISPER_KEY=keep\n", encoding="utf-8")
        (fw_dir / "notes.md").write_text("user custom edit\n", encoding="utf-8")
        (fw_dir / "SKILL.md").unlink()

        # Reinstall without -Repair must report incomplete installation (and not restore or clobber)
        out_warn = self.cmd(*base_cmd, contains="Incomplete")
        self.assertIn("faster-whisper", out_warn)
        self.assertIn("-Repair", out_warn)
        self.assertFalse((fw_dir / "SKILL.md").exists())
        self.assertEqual((fw_dir / "notes.md").read_text(encoding="utf-8"), "user custom edit\n")
        self.assertEqual((fw_dir / ".env").read_text(encoding="utf-8"), "WHISPER_KEY=keep\n")

        # Reinstall WITH -Repair restores ONLY the missing SKILL.md without touching .env or user edits
        out_rep = self.cmd(*base_cmd, "-Repair", contains="Repaired")
        self.assertIn("faster-whisper", out_rep)
        self.assertTrue((fw_dir / "SKILL.md").is_file())
        self.assertEqual((fw_dir / "notes.md").read_text(encoding="utf-8"), "user custom edit\n")
        self.assertEqual((fw_dir / ".env").read_text(encoding="utf-8"), "WHISPER_KEY=keep\n")

    def test_p5_updatecore_preserves_user_skill_in_index_and_warns_on_sync_failure(self):
        script = SUITE.parent / "clipper/scripts/install.ps1"
        bundle = self.root / "bundle-p5"
        source = bundle / "skills"
        for f in ("clipper/SKILL.md", "viral-video-clipper-suite/SKILL.md",
                  "viral-video-clipper-suite/scripts/render.mjs", "ffmpeg-skill/SKILL.md",
                  "ffmpeg-skill/scripts/check.py"):
            (source / f).parent.mkdir(parents=True, exist_ok=True)
            name = Path(f).parent.name
            if f.endswith("SKILL.md"):
                (source / f).write_text(f"---\nname: {name}\ndescription: Example {name}.\n---\n", encoding="utf-8")
            else:
                (source / f).write_text("fixture", encoding="utf-8")
        (bundle / "tools").mkdir()
        shutil.copyfile(SUITE.parents[1] / "tools/sync_skills.py", bundle / "tools/sync_skills.py")
        self.cmd(sys.executable, bundle / "tools/sync_skills.py")

        ws = self.root / "ws-p5"
        ws.mkdir()
        base_cmd = (*PS_BASE, "-File", script, "-Workspace", ws, "-SourceSkills", source)
        self.cmd(*base_cmd, contains="Installed 3 of 3")

        # Add a user-created local skill inside the workspace
        user_skill = ws / ".agents/skills/my-user-skill"
        user_skill.mkdir()
        (user_skill / "SKILL.md").write_text("---\nname: my-user-skill\ndescription: Custom local user skill.\n---\n", encoding="utf-8")

        # Run -UpdateCore -> core suite is replaced, then install.ps1 automatically runs sync + --check
        self.cmd(*base_cmd, "-UpdateCore", contains="Installed 2 of 3")
        ws_index = (ws / ".agents/skills/viral-video-clipper-suite/references/skills-index.md").read_text(encoding="utf-8")
        self.assertIn("`my-user-skill`", ws_index)
        self.cmd(sys.executable, ws / ".agents/tools/sync_skills.py", "--check", contains="4 skills validated")

        # If Python sync fails (e.g., broken CLIPPER_PYTHON), installer warns clearly with manual commands
        env_cmd = (
            *PS_BASE, "-Command",
            "$env:CLIPPER_PYTHON = 'nonexistent-python-binary-xyz'; "
            f"& '{str(script)}' -Workspace '{str(ws)}' -SourceSkills '{str(source)}'"
        )
        warn_out = self.cmd(*env_cmd, contains="sync_skills.py")
        self.assertIn("--check", warn_out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
