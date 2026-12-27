import importlib.util
import json
import os
import pathlib
import subprocess
import tempfile
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent.parent
TOOLS_DIR = REPO_ROOT / "tools"


def load_sync():
    spec = importlib.util.spec_from_file_location("sync_skills", TOOLS_DIR / "sync_skills.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


ss = load_sync()


def make_skill(root: pathlib.Path, folder: str, name: str, desc: str, extra_md: str = "", scripts: dict | None = None):
    d = root / folder
    d.mkdir(parents=True, exist_ok=True)
    body = f"---\nname: {name}\ndescription: {desc}\n---\n\n# {name}\n\n{extra_md}\n"
    (d / "SKILL.md").write_text(body, encoding="utf-8")
    for rel, content in (scripts or {}).items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    return d


class TestSyncSkills(unittest.TestCase):
    def test_sync_and_check_clean_and_stale(self):
        with tempfile.TemporaryDirectory() as td:
            skills_dir = pathlib.Path(td) / "skills"
            make_skill(skills_dir, "alpha", "alpha", "Alpha helper skill.")
            make_skill(skills_dir, "viral-video-clipper-suite", "viral-video-clipper-suite", "Master suite.")
            index_path = skills_dir / "viral-video-clipper-suite" / "references" / "skills-index.md"

            # Before sync, --check fails because index is missing
            self.assertEqual(ss.cmd_sync(skills_dir, index_path, check_only=True), 1)
            # Sync generates index
            self.assertEqual(ss.cmd_sync(skills_dir, index_path, check_only=False), 0)
            content = index_path.read_text(encoding="utf-8")
            self.assertIn("**Total skills:** 2", content)
            self.assertIn("`alpha`", content)
            self.assertEqual(ss.cmd_sync(skills_dir, index_path, check_only=True), 0)

            # Mutating index makes it stale -> --check fails
            index_path.write_text(content + "\nstale line\n", encoding="utf-8")
            self.assertEqual(ss.cmd_sync(skills_dir, index_path, check_only=True), 1)

    def test_index_bootstrap_defers_only_generated_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "skills"
            master = make_skill(root, ss.SUITE_NAME, ss.SUITE_NAME, "Suite",
                                "[Index](./references/skills-index.md)")
            index = ss.detect_index_path(root)
            self.assertEqual(ss.cmd_sync(root, index, True), 1)
            self.assertEqual(ss.cmd_sync(root, index, False), 0)
            self.assertEqual(ss.cmd_sync(root, index, True), 0)
            index.unlink()
            with (master / "SKILL.md").open("a", encoding="utf-8") as f:
                f.write("[Missing](./references/other.md)")
            self.assertEqual(ss.cmd_sync(root, index, False), 1)
            self.assertFalse(index.exists())

    def test_check_catches_name_mismatch_dup_desc_and_broken_link(self):
        with tempfile.TemporaryDirectory() as td:
            skills_dir = pathlib.Path(td) / "skills"
            make_skill(skills_dir, "wrong-dir", "other-name", "Desc.")
            make_skill(skills_dir, "dup-a", "dup", "Desc A.")
            make_skill(skills_dir, "dup-b", "dup", "Desc B.")
            make_skill(skills_dir, "empty-desc", "empty-desc", '""')
            make_skill(skills_dir, "long-desc", "long-desc", "x" * 1025)
            make_skill(skills_dir, "bad-link", "bad-link", "Has broken link.", extra_md="[miss](./missing.md)")

            _, errors = ss.scan_skills(skills_dir)
            joined = "\n".join(errors)
            self.assertIn("Name mismatch", joined)
            self.assertIn("Duplicate skill name", joined)
            self.assertIn("empty", joined)
            self.assertIn("exceeds 1024", joined)
            self.assertIn("Broken relative link", joined)

    def test_strip_code_spans_avoids_false_positive_links(self):
        with tempfile.TemporaryDirectory() as td:
            skills_dir = pathlib.Path(td) / "skills"
            make_skill(
                skills_dir,
                "code-ex",
                "code-ex",
                "Example links in code.",
                extra_md="```md\n[foo](./nonexistent.md)\n```\n`[bar](./also-fake.md)`",
            )
            _, errors = ss.scan_skills(skills_dir)
            self.assertEqual(errors, [])

    def test_add_inspects_scripts_refuses_overwrite_and_updates_lock(self):
        with tempfile.TemporaryDirectory() as td:
            base = pathlib.Path(td)
            skills_dir = base / "skills"
            make_skill(skills_dir, "viral-video-clipper-suite", "viral-video-clipper-suite", "Master suite.")
            index_path = skills_dir / "viral-video-clipper-suite" / "references" / "skills-index.md"
            lock_path = base / "skills-lock.json"
            sample_src = make_skill(
                base / "incoming",
                "sample-skill",
                "sample-skill",
                "Temporary sample skill for testing.",
                scripts={"scripts/run.py": "print('hi')\n"},
            )

            logs = []
            # Declining confirmation aborts without copying
            rc_abort = ss.cmd_add(
                str(sample_src),
                skills_dir,
                index_path,
                lock_path,
                assume_yes=False,
                input_fn=lambda _: "n",
                print_fn=logs.append,
            )
            self.assertEqual(rc_abort, 1)
            self.assertFalse((skills_dir / "sample-skill").exists())
            self.assertIn("scripts/run.py", "\n".join(logs))

            # Approving copies, updates lock, and regenerates index
            rc_ok = ss.cmd_add(
                str(sample_src),
                skills_dir,
                index_path,
                lock_path,
                assume_yes=False,
                input_fn=lambda _: "y",
                print_fn=logs.append,
            )
            self.assertEqual(rc_ok, 0)
            self.assertTrue((skills_dir / "sample-skill" / "SKILL.md").exists())
            lock = json.loads(lock_path.read_text(encoding="utf-8"))
            self.assertIn("sample-skill", lock["skills"])
            self.assertIn("`sample-skill`", index_path.read_text(encoding="utf-8"))

            # Re-adding existing skill is refused (never overwrites)
            rc_dup = ss.cmd_add(
                str(sample_src),
                skills_dir,
                index_path,
                lock_path,
                assume_yes=True,
                print_fn=logs.append,
            )
            self.assertEqual(rc_dup, 1)

    def test_invalid_add_and_publish_failure_leave_registry_unchanged(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as td:
            base = pathlib.Path(td)
            skills = base / "skills"
            suite = make_skill(skills, ss.SUITE_NAME, ss.SUITE_NAME, "Master.")
            index = suite / "references/skills-index.md"
            lock = base / "skills-lock.json"
            lock.write_bytes(b'{"version":1,"skills":{}}')
            self.assertEqual(ss.cmd_sync(skills, index, False), 0)
            before = (index.read_bytes(), lock.read_bytes())
            src = make_skill(base / "incoming", "sample", "sample", "Test", "[missing](missing.md)")
            def add():
                self.assertEqual(ss.cmd_add(str(src), skills, index, lock, assume_yes=True), 1)
                self.assertEqual(before, (index.read_bytes(), lock.read_bytes()))
                self.assertFalse((skills / "sample").exists())
                self.assertEqual(ss.cmd_sync(skills, index, True), 0)
            add()
            (src / "missing.md").touch()
            write = ss.atomic_write
            def fail_index(path, data):
                if path == index:
                    raise PermissionError("index locked")
                write(path, data)
            with patch.object(ss, "atomic_write", side_effect=fail_index):
                add()

    def test_works_with_agents_skills_layout(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            agents_skills = root / ".agents" / "skills"
            make_skill(agents_skills, "viral-video-clipper-suite", "viral-video-clipper-suite", "Suite.")
            detected = ss.detect_skills_dir(root)
            self.assertEqual(detected, agents_skills.resolve())
            idx = ss.detect_index_path(detected)
            self.assertEqual(idx, agents_skills.resolve() / "viral-video-clipper-suite" / "references" / "skills-index.md")

    def test_utf8_bom_frontmatter_supported(self):
        with tempfile.TemporaryDirectory() as td:
            skills_dir = pathlib.Path(td) / "skills"
            d = skills_dir / "bom-skill"
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(
                "---\nname: bom-skill\ndescription: Skill saved with PowerShell UTF-8 BOM.\n---\n\n# bom-skill\n",
                encoding="utf-8-sig",
            )
            records, errors = ss.scan_skills(skills_dir)
            self.assertEqual(errors, [])
            self.assertEqual(records[0]["name"], "bom-skill")


    def test_agents_tools_layout_defaults_lock_to_workspace_root(self):
        with tempfile.TemporaryDirectory() as td:
            workspace = pathlib.Path(td)
            tool_copy = workspace / ".agents" / "tools" / "sync_skills.py"
            tool_copy.parent.mkdir(parents=True)
            tool_copy.write_text((TOOLS_DIR / "sync_skills.py").read_text(encoding="utf-8"), encoding="utf-8")
            repo_root = tool_copy.resolve().parent.parent
            self.assertEqual(repo_root.name, ".agents")
            lock_base = repo_root.parent if repo_root.name == ".agents" else repo_root
            self.assertEqual(lock_base, workspace.resolve())

    def test_add_strips_debug_artifacts_and_preserves_env_example(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            skills = root / "skills"
            index = skills / "viral-video-clipper-suite" / "references" / "skills-index.md"
            lock = root / "skills-lock.json"
            make_skill(skills, "viral-video-clipper-suite", "viral-video-clipper-suite", "Suite.")
            self.assertEqual(ss.cmd_sync(skills, index, False), 0)

            src = make_skill(root / "incoming", "clean-skill", "clean-skill", "Clean onboarding test.")
            (src / ".env.example").write_text("API_KEY=changeme\n", encoding="utf-8")
            (src / ".env").write_text("API_KEY=secret\n", encoding="utf-8")
            (src / ".env.local").write_text("TOKEN=secret\n", encoding="utf-8")
            (src / "debug.log").write_text("trace\n", encoding="utf-8")
            (src / "scratch.tmp").write_text("tmp\n", encoding="utf-8")
            (src / "old.bak").write_text("bak\n", encoding="utf-8")
            (src / ".DS_Store").write_bytes(b"\x00")
            (src / "Thumbs.db").write_bytes(b"\x00")
            for bad_dir in ("__pycache__", ".pytest_cache", "node_modules", ".venv"):
                (src / bad_dir).mkdir()
                (src / bad_dir / "junk.txt").write_text("junk", encoding="utf-8")

            self.assertEqual(ss.cmd_add(str(src), skills, index, lock, assume_yes=True), 0)
            dest = skills / "clean-skill"
            self.assertTrue((dest / "SKILL.md").exists())
            self.assertTrue((dest / ".env.example").exists())
            for bad in (".env", ".env.local", "debug.log", "scratch.tmp", "old.bak", ".DS_Store", "Thumbs.db",
                        "__pycache__", ".pytest_cache", "node_modules", ".venv"):
                self.assertFalse((dest / bad).exists(), f"{bad} should not be copied")
            lock_data = json.loads(lock.read_text(encoding="utf-8"))
            self.assertEqual(lock_data["skills"]["clean-skill"]["source"], "local:clean-skill")
            self.assertEqual(ss.cmd_sync(skills, index, True), 0)

    def test_check_flags_debug_artifacts_in_skills_dir(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            skills = root / "skills"
            index = skills / "viral-video-clipper-suite" / "references" / "skills-index.md"
            s = make_skill(skills, "viral-video-clipper-suite", "viral-video-clipper-suite", "Suite.")
            (s / ".env.example").write_text("OK=1\n", encoding="utf-8")
            (s / "__pycache__").mkdir()
            (s / "__pycache__" / "mod.cpython-313.pyc").write_bytes(b"pyc")
            self.assertEqual(ss.cmd_sync(skills, index, False), 0)
            self.assertEqual(ss.cmd_sync(skills, index, True), 0)

            (s / "debug.log").write_text("leftover\n", encoding="utf-8")
            self.assertEqual(ss.cmd_sync(skills, index, True), 1)
            (s / "debug.log").unlink()

            (s / ".env").write_text("SECRET=1\n", encoding="utf-8")
            self.assertEqual(ss.cmd_sync(skills, index, True), 1)
            (s / ".env").unlink()

            (s / ".pytest_cache").mkdir()
            self.assertEqual(ss.cmd_sync(skills, index, True), 1)

    def test_e1_case_insensitive_env_filtering_and_git_ignorecase_false(self):
        import subprocess
        # Test each casing variation in its own directory (safe on case-insensitive Windows FS)
        for bad_name in (".env", ".ENV", ".Env.Local"):
            with self.subTest(bad_name=bad_name), tempfile.TemporaryDirectory() as td:
                root = pathlib.Path(td)
                skills = root / "skills"
                index = skills / "viral-video-clipper-suite" / "references" / "skills-index.md"
                lock = root / "skills-lock.json"
                make_skill(skills, "viral-video-clipper-suite", "viral-video-clipper-suite", "Suite.")
                self.assertEqual(ss.cmd_sync(skills, index, False), 0)

                src = make_skill(root / "incoming", "env-case", "env-case", "Env case test.")
                sub = src / "sub"
                sub.mkdir()
                (src / bad_name).write_text("SECRET=1\n", encoding="utf-8")
                (sub / bad_name).write_text("SECRET=2\n", encoding="utf-8")
                (src / ".env.example").write_text("OK=1\n", encoding="utf-8")

                files, _ = ss.list_skill_contents(src)
                self.assertNotIn(bad_name, files)
                self.assertNotIn(f"sub/{bad_name}", files)
                self.assertIn(".env.example", files)
                self.assertTrue(ss.is_ignored_name(bad_name))
                self.assertFalse(ss.is_ignored_name(".ENV.EXAMPLE"))

                h_with_bad = ss.hash_directory(src)
                self.assertEqual(ss.cmd_add(str(src), skills, index, lock, assume_yes=True), 0)
                dest = skills / "env-case"
                self.assertFalse((dest / bad_name).exists())
                self.assertFalse((dest / "sub" / bad_name).exists())
                self.assertTrue((dest / ".env.example").exists())
                # Hash must ignore the secret file identically
                self.assertEqual(h_with_bad, ss.hash_directory(dest))
                self.assertEqual(ss.cmd_sync(skills, index, True), 0)

                # Leaving the mixed-case secret directly inside skills/ must fail --check
                (dest / bad_name).write_text("LEAK=1\n", encoding="utf-8")
                self.assertEqual(ss.cmd_sync(skills, index, True), 1)

        # Verify Git .gitignore with core.ignorecase=false in separate temp repos per case
        for secret in (".env", ".ENV", ".Env.Local"):
            with self.subTest(git_secret=secret), tempfile.TemporaryDirectory() as td:
                repo = pathlib.Path(td)
                repo_root = TOOLS_DIR.parent
                (repo / ".gitignore").write_bytes((repo_root / ".gitignore").read_bytes())
                subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
                subprocess.run(["git", "-C", str(repo), "config", "core.ignorecase", "false"], check=True)
                sk = repo / "skills" / "case-git"
                sk.mkdir(parents=True)
                (sk / "SKILL.md").write_text("---\nname: case-git\ndescription: Git test.\n---\n", encoding="utf-8")
                (sk / secret).write_text("S=1\n", encoding="utf-8")
                if secret.casefold() != ".env.example":
                    (sk / ".env.example").write_text("E=1\n", encoding="utf-8")
                dry_lines = [
                    line.strip()
                    for line in subprocess.run(
                        ["git", "-C", str(repo), "add", "--dry-run", "skills"],
                        capture_output=True, text=True, check=True,
                    ).stdout.splitlines()
                ]
                self.assertIn("add 'skills/case-git/SKILL.md'", dry_lines)
                self.assertIn("add 'skills/case-git/.env.example'", dry_lines)
                self.assertNotIn(f"add 'skills/case-git/{secret}'", dry_lines)

    def test_e8_distribution_assets_and_git_index_rebuild(self):
        import shutil
        import subprocess

        with tempfile.TemporaryDirectory() as td:
            repo = pathlib.Path(td)
            repo_root = TOOLS_DIR.parent
            shutil.copy2(repo_root / ".gitignore", repo / ".gitignore")
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            skills = repo / "skills"
            index = skills / "viral-video-clipper-suite" / "references" / "skills-index.md"
            lock = repo / "skills-lock.json"
            make_skill(skills, "viral-video-clipper-suite", "viral-video-clipper-suite", "Suite.")
            self.assertEqual(ss.cmd_sync(skills, index, False), 0)

            # 1) Skill linking ./example.wav (ignored by Git) must be rejected by add & --check
            bad_src = make_skill(repo / "incoming-bad", "wav-root", "wav-root", "Links wav.", "[audio](./example.wav)")
            (bad_src / "example.wav").write_bytes(b"RIFF0000WAVE")
            self.assertEqual(ss.cmd_add(str(bad_src), skills, index, lock, assume_yes=True), 1)
            self.assertFalse((skills / "wav-root").exists())

            # Manually placing it inside skills/ must fail --check
            placed = make_skill(skills, "wav-root", "wav-root", "Links wav.", "[audio](./example.wav)")
            (placed / "example.wav").write_bytes(b"RIFF0000WAVE")
            self.assertEqual(ss.cmd_sync(skills, index, True), 1)
            shutil.rmtree(placed)
            self.assertEqual(ss.cmd_sync(skills, index, False), 0)

            # 2) Narrow distribution asset under assets/sfx/ passes add, --check, git add, and index rebuild
            good_src = make_skill(
                repo / "incoming-good", "wav-sfx", "wav-sfx", "Distributable SFX.",
                "[click](./assets/sfx/click.wav)"
            )
            sfx = good_src / "assets" / "sfx" / "click.wav"
            sfx.parent.mkdir(parents=True)
            sfx.write_bytes(b"RIFF0000WAVE")
            (good_src / "scripts").mkdir()
            (good_src / "scripts" / "play.py").write_text("ASSET = 'assets/sfx/click.wav'\n", encoding="utf-8")
            self.assertEqual(ss.cmd_add(str(good_src), skills, index, lock, assume_yes=True), 0)
            self.assertEqual(ss.cmd_sync(skills, index, True), 0)

            subprocess.run(["git", "-C", str(repo), "add", "skills/", "skills-lock.json", str(index.relative_to(repo))], check=True)
            tracked = subprocess.run(["git", "-C", str(repo), "ls-files"], capture_output=True, text=True, check=True).stdout.splitlines()
            self.assertIn("skills/wav-sfx/assets/sfx/click.wav", tracked)
            self.assertIn("skills/wav-sfx/scripts/play.py", tracked)

            # Reconstruct strictly from Git index and confirm --check & script asset both exist
            rebuilt = repo / "rebuilt"
            rebuilt.mkdir()
            for rel in tracked:
                dst = rebuilt / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(repo / rel, dst)
            self.assertEqual(ss.cmd_sync(rebuilt / "skills", rebuilt / "skills/viral-video-clipper-suite/references/skills-index.md", True), 0)
            self.assertTrue((rebuilt / "skills/wav-sfx/assets/sfx/click.wav").is_file())

    def test_credits_idempotent_stale_check_no_write_and_preserves_manual_notes(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            skills = root / "skills"
            make_skill(skills, ss.SUITE_NAME, ss.SUITE_NAME, "Master suite.")
            make_skill(skills, "ext-a", "ext-a", "External skill A.")
            index = ss.detect_index_path(skills)
            lock = root / "skills-lock.json"
            lock.write_text(
                json.dumps({
                    "version": 2,
                    "skills": {
                        "ext-a": {
                            "source": "owner/repo-a",
                            "sourceType": "github",
                            "commit": "1234567890abcdef1234567890abcdef12345678",
                        }
                    },
                }),
                encoding="utf-8",
            )
            credits = root / "docs" / "CREDITS.md"
            credits.parent.mkdir(parents=True)
            manual_header = "# Custom Header\n\nManual intro kept.\n\n"
            manual_footer = "\n\n## Catatan Manual\n\n- Keep this manual attribution verbatim.\n"
            credits.write_text(
                f"{manual_header}{ss.CREDITS_START_MARKER}\nold\n{ss.CREDITS_END_MARKER}{manual_footer}",
                encoding="utf-8",
            )

            # First sync + second sync must produce byte-for-byte identical outputs
            self.assertEqual(ss.cmd_sync(skills, index, False, lock_path=lock, credits_path=credits), 0)
            idx_first = index.read_bytes()
            cred_first = credits.read_bytes()
            self.assertEqual(ss.cmd_sync(skills, index, False, lock_path=lock, credits_path=credits), 0)
            self.assertEqual(index.read_bytes(), idx_first)
            self.assertEqual(credits.read_bytes(), cred_first)
            self.assertEqual(ss.cmd_sync(skills, index, True, lock_path=lock, credits_path=credits), 0)
            self.assertEqual(ss.cmd_credits(skills, lock, credits, check_only=True), 0)

            # Stale CREDITS must fail --check without mutating the file
            stale_text = credits.read_text(encoding="utf-8").replace("`1234567`", "`0000000`")
            credits.write_text(stale_text, encoding="utf-8")
            stale_bytes = credits.read_bytes()
            self.assertEqual(ss.cmd_sync(skills, index, True, lock_path=lock, credits_path=credits), 1)
            self.assertEqual(credits.read_bytes(), stale_bytes)
            self.assertEqual(ss.cmd_credits(skills, lock, credits, check_only=True), 1)
            self.assertEqual(credits.read_bytes(), stale_bytes)

            # Regenerating fixes stale content and preserves manual header & footer
            self.assertEqual(ss.cmd_credits(skills, lock, credits, check_only=False), 0)
            repaired = credits.read_text(encoding="utf-8")
            self.assertEqual(repaired.encode("utf-8"), cred_first)
            self.assertIn("Manual intro kept.", repaired)
            self.assertIn("Keep this manual attribution verbatim.", repaired)

            # Missing markers must fail safely without overwriting file
            broken = "# No markers here\n"
            credits.write_text(broken, encoding="utf-8")
            self.assertEqual(ss.cmd_credits(skills, lock, credits, check_only=True), 1)
            self.assertEqual(ss.cmd_credits(skills, lock, credits, check_only=False), 1)
            self.assertEqual(credits.read_text(encoding="utf-8"), broken)

    def test_credits_categories_unknown_license_and_local_path_sanitization(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            skills = root / "skills"
            make_skill(skills, ss.SUITE_NAME, ss.SUITE_NAME, "Master suite.")

            d_mit = make_skill(skills, "ext-mit", "ext-mit", "MIT skill.")
            (d_mit / "LICENSE").write_text("MIT License\n\nCopyright 2026 Demo\n", encoding="utf-8")
            # Nested SKILL.md must NOT be counted as a top-level skill
            nested = d_mit / "nested" / "sub-skill"
            nested.mkdir(parents=True)
            (nested / "SKILL.md").write_text("---\nname: sub-skill\ndescription: Nested.\n---\n", encoding="utf-8")

            d_fm = skills / "ext-fm"
            d_fm.mkdir(parents=True)
            (d_fm / "SKILL.md").write_text(
                "---\nname: ext-fm\ndescription: Frontmatter license.\nlicense: MIT\n---\n",
                encoding="utf-8",
            )

            d_custom = make_skill(skills, "ext-custom", "ext-custom", "Custom license file.")
            (d_custom / "LICENSE").write_text("Custom Terms Only\n", encoding="utf-8")

            make_skill(skills, "ext-unknown", "ext-unknown", "No license info.")
            make_skill(skills, "loc-skill", "loc-skill", "Local lock entry.")
            make_skill(skills, "untracked-skill", "untracked-skill", "Not in lockfile.")

            lock = root / "skills-lock.json"
            lock.write_text(
                json.dumps({
                    "version": 2,
                    "skills": {
                        "ext-mit": {"source": "org/repo", "sourceType": "github", "commit": "aaaaaaa1111"},
                        "ext-fm": {"source": "org/repo-fm", "sourceType": "github", "commit": "bbbbbbb2222"},
                        "ext-custom": {"source": "org/repo-custom", "sourceType": "github", "commit": "ccccccc3333"},
                        "ext-unknown": {"source": "org/repo-unk", "sourceType": "github", "commit": "ddddddd4444"},
                        "loc-skill": {"source": r"C:\Users\private\local-skill", "sourceType": "local"},
                    },
                }),
                encoding="utf-8",
            )
            records, errors = ss.scan_skills(skills)
            self.assertEqual(errors, [])
            self.assertEqual(len(records), 7)

            section = ss.render_credits_section(records, skills, lock)
            self.assertIn("**Total top-level skills (`skills/<name>/SKILL.md`):** 7", section)
            self.assertIn("**Skills from external sources (`skills-lock.json`):** 4 (from 4 unique sources)", section)
            self.assertIn("**Skills marked local (`skills-lock.json`):** 1", section)
            self.assertIn("**Skills without a `skills-lock.json` entry:** 2", section)
            self.assertIn("MIT (`LICENSE`)", section)
            self.assertIn("MIT (`SKILL.md` frontmatter)", section)
            self.assertIn("see `LICENSE`", section)
            self.assertIn("| `ext-unknown` | [`org/repo-unk`](https://github.com/org/repo-unk) | `ddddddd` | not yet checked |", section)
            self.assertIn("| `loc-skill` | `local:loc-skill` | not yet checked |", section)
            self.assertIn("| `untracked-skill` | not yet checked |", section)
            self.assertNotIn("C:\\Users\\private", section)
            self.assertNotIn("sub-skill", section)

    def test_add_updates_credits_and_rolls_back_all_files_on_credits_write_failure(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            skills = root / "skills"
            make_skill(skills, ss.SUITE_NAME, ss.SUITE_NAME, "Master suite.")
            index = ss.detect_index_path(skills)
            lock = root / "skills-lock.json"
            lock.write_text('{"skills": {}, "version": 2}\n', encoding="utf-8")
            credits = root / "docs" / "CREDITS.md"
            credits.parent.mkdir(parents=True)
            credits.write_text(
                f"# Kredit\n\n{ss.CREDITS_START_MARKER}\n{ss.CREDITS_END_MARKER}\n\n## Manual\n\nKeep note.\n",
                encoding="utf-8",
            )
            self.assertEqual(ss.cmd_sync(skills, index, False, lock_path=lock, credits_path=credits), 0)
            before = (lock.read_bytes(), index.read_bytes(), credits.read_bytes())

            src = make_skill(root / "incoming", "new-local", "new-local", "Brand new local skill.")
            orig_write = ss.atomic_write

            def fail_credits(path, data):
                if path == credits:
                    raise PermissionError("credits locked")
                orig_write(path, data)

            with patch.object(ss, "atomic_write", side_effect=fail_credits):
                self.assertEqual(
                    ss.cmd_add(str(src), skills, index, lock, assume_yes=True, credits_path=credits),
                    1,
                )

            self.assertFalse((skills / "new-local").exists())
            self.assertEqual((lock.read_bytes(), index.read_bytes(), credits.read_bytes()), before)
            self.assertEqual(ss.cmd_sync(skills, index, True, lock_path=lock, credits_path=credits), 0)

            # Without failure, all four artifacts update cleanly and manual notes stay intact
            self.assertEqual(
                ss.cmd_add(str(src), skills, index, lock, assume_yes=True, credits_path=credits),
                0,
            )
            self.assertTrue((skills / "new-local" / "SKILL.md").exists())
            cred_text = credits.read_text(encoding="utf-8")
            self.assertIn("| `new-local` | `local:new-local` | not yet checked |", cred_text)
            self.assertIn("Keep note.", cred_text)
            self.assertEqual(ss.cmd_sync(skills, index, True, lock_path=lock, credits_path=credits), 0)

    def test_agents_install_does_not_require_credits_or_lockfile(self):
        import subprocess
        import sys

        with tempfile.TemporaryDirectory() as td:
            ws = pathlib.Path(td)
            tool = ws / ".agents" / "tools" / "sync_skills.py"
            tool.parent.mkdir(parents=True)
            tool.write_text((TOOLS_DIR / "sync_skills.py").read_text(encoding="utf-8"), encoding="utf-8")
            skills = ws / ".agents" / "skills"
            make_skill(skills, ss.SUITE_NAME, ss.SUITE_NAME, "Suite.", "[Idx](./references/skills-index.md)")
            make_skill(skills, "clipper", "clipper", "Launcher.")

            self.assertIsNone(ss.detect_credits_path(ws / ".agents", None))
            r_sync = subprocess.run([sys.executable, str(tool)], cwd=ws, capture_output=True, text=True)
            self.assertEqual(r_sync.returncode, 0, r_sync.stdout + r_sync.stderr)
            r_chk = subprocess.run([sys.executable, str(tool), "--check"], cwd=ws, capture_output=True, text=True)
            self.assertEqual(r_chk.returncode, 0, r_chk.stdout + r_chk.stderr)
            self.assertFalse((ws / "docs" / "CREDITS.md").exists())
            self.assertFalse((ws / "skills-lock.json").exists())

    def test_bundler_docs_links_anchors_and_no_stale_map_roadmap_refs(self):
        import re
        import unicodedata

        def gh_slug(heading: str) -> str:
            text = re.sub(r"`([^`]*)`", r"\1", heading)
            text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
            text = unicodedata.normalize("NFKC", text).strip().lower()
            text = re.sub(r"[^\w\s-]", "", text)
            return re.sub(r"\s+", "-", text).strip("-")

        def heading_slugs(md_path: pathlib.Path) -> set[str]:
            slugs: set[str] = set()
            seen: dict[str, int] = {}
            in_fence = False
            for line in md_path.read_text(encoding="utf-8-sig").splitlines():
                if line.strip().startswith(("```", "~~~")):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                m = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
                if m:
                    base = gh_slug(m.group(1))
                    count = seen.get(base, 0)
                    seen[base] = count + 1
                    slugs.add(base if count == 0 else f"{base}-{count}")
            return slugs

        self.assertFalse((REPO_ROOT / "docs" / "MAP.md").exists())
        self.assertFalse((REPO_ROOT / "docs" / "ROADMAP.md").exists())

        doc_files = [
            REPO_ROOT / "README.md",
            REPO_ROOT / "SKILL.md",
            REPO_ROOT / "docs" / "ARCHITECTURE.md",
            REPO_ROOT / "docs" / "CREDITS.md",
            REPO_ROOT / "skills" / "clipper" / "SKILL.md",
            REPO_ROOT / "skills" / ss.SUITE_NAME / "SKILL.md",
        ]
        for doc in doc_files:
            text = ss.strip_code_spans(doc.read_text(encoding="utf-8-sig"))
            for lm in re.finditer(r"\[[^\]]+\]\((?!https?://|mailto:)([^)]+)\)", text):
                raw_target = lm.group(1).strip()
                if raw_target.startswith("<") and raw_target.endswith(">"):
                    raw_target = raw_target[1:-1].strip()
                target = raw_target.split()[0] if raw_target else ""
                path_part, _, frag = target.partition("#")
                path_part = path_part.split("?", 1)[0]
                resolved = doc if not path_part else (doc.parent / path_part).resolve()
                self.assertTrue(resolved.exists(), f"Broken link in {doc.relative_to(REPO_ROOT)}: {target}")
                if frag and resolved.suffix.lower() == ".md":
                    self.assertIn(
                        frag,
                        heading_slugs(resolved),
                        f"Broken anchor in {doc.relative_to(REPO_ROOT)}: {target}",
                    )

        # Installed core skills must never depend on repo docs/
        for core_md in (REPO_ROOT / "skills" / "clipper" / "SKILL.md", REPO_ROOT / "skills" / ss.SUITE_NAME / "SKILL.md"):
            content = core_md.read_text(encoding="utf-8-sig")
            self.assertNotIn("docs/", content)

        # Active bundler files must not reference removed docs/MAP.md or docs/ROADMAP.md
        scan_files = [
            REPO_ROOT / "README.md",
            REPO_ROOT / "SKILL.md",
            REPO_ROOT / "package.json",
            REPO_ROOT / "tools" / "sync_skills.py",
            REPO_ROOT / ".github" / "workflows" / "ci.yml",
            *(REPO_ROOT / "docs").glob("*.md"),
            *(REPO_ROOT / "skills" / "clipper").rglob("*.md"),
            *(REPO_ROOT / "skills" / "clipper").rglob("*.ps1"),
            *(REPO_ROOT / "skills" / ss.SUITE_NAME).glob("*.md"),
            *(REPO_ROOT / "skills" / ss.SUITE_NAME / "references").glob("*.md"),
        ]
        for p in scan_files:
            content = p.read_text(encoding="utf-8-sig", errors="replace")
            self.assertNotRegex(
                content,
                r"(?:docs/)?(?:MAP|ROADMAP)\.md",
                f"Stale reference to MAP.md or ROADMAP.md in {p.relative_to(REPO_ROOT)}",
            )

    def test_g2_missing_credits_detection_rebuild_and_isolation_matrix(self):
        import shutil
        import subprocess
        import sys
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as td:
            base = pathlib.Path(td)
            bundle = base / "bundle"
            (bundle / "tools").mkdir(parents=True)
            shutil.copy2(TOOLS_DIR / "sync_skills.py", bundle / "tools" / "sync_skills.py")
            (bundle / "docs").mkdir()
            (bundle / "skills-lock.json").write_text('{"skills": {}, "version": 2}\n', encoding="utf-8")
            make_skill(bundle / "skills", ss.SUITE_NAME, ss.SUITE_NAME, "Master suite.")
            make_skill(bundle / "skills", "alpha", "alpha", "Alpha skill.")
            tool = bundle / "tools" / "sync_skills.py"
            credits = bundle / "docs" / "CREDITS.md"

            # Note: NO .git folder exists in bundle; detection must be structural.
            self.assertEqual(ss.detect_credits_path(bundle), credits.resolve())

            # Seed index first while CREDITS.md is missing -> normal sync rebuilds CREDITS and notifies user
            r_rebuild = subprocess.run([sys.executable, str(tool)], cwd=bundle, capture_output=True, text=True)
            self.assertEqual(r_rebuild.returncode, 0, r_rebuild.stdout + r_rebuild.stderr)
            self.assertTrue(credits.is_file())
            self.assertIn("Rebuilt missing", r_rebuild.stderr)
            self.assertIn("manual notes", r_rebuild.stderr)

            # Valid bundle repo -> --check and credits --check pass without mutating file
            before_bytes = credits.read_bytes()
            r_chk = subprocess.run([sys.executable, str(tool), "--check"], cwd=bundle, capture_output=True, text=True)
            self.assertEqual(r_chk.returncode, 0, r_chk.stdout + r_chk.stderr)
            r_cred_chk = subprocess.run([sys.executable, str(tool), "credits", "--check"], cwd=bundle, capture_output=True, text=True)
            self.assertEqual(r_cred_chk.returncode, 0, r_cred_chk.stdout + r_cred_chk.stderr)
            self.assertEqual(credits.read_bytes(), before_bytes)

            # Missing CREDITS.md -> BOTH --check and credits --check fail WITHOUT creating file
            credits.unlink()
            r_miss_sync = subprocess.run([sys.executable, str(tool), "--check"], cwd=bundle, capture_output=True, text=True)
            self.assertEqual(r_miss_sync.returncode, 1)
            self.assertIn("CREDITS file missing", r_miss_sync.stderr)
            self.assertIn("restore from Git/backup", r_miss_sync.stderr)
            self.assertFalse(credits.exists())

            r_miss_cred = subprocess.run([sys.executable, str(tool), "credits", "--check"], cwd=bundle, capture_output=True, text=True)
            self.assertEqual(r_miss_cred.returncode, 1)
            self.assertIn("file missing", r_miss_cred.stderr)
            self.assertIn("restore from Git/backup", r_miss_cred.stderr)
            self.assertFalse(credits.exists())

            # Rebuild again, then verify reversed and duplicate markers fail without overwriting
            r_rebuild2 = subprocess.run([sys.executable, str(tool), "credits"], cwd=bundle, capture_output=True, text=True)
            self.assertEqual(r_rebuild2.returncode, 0, r_rebuild2.stdout + r_rebuild2.stderr)
            for label, bad_text in [
                ("reversed", f"Keep\n{ss.CREDITS_END_MARKER}\n{ss.CREDITS_START_MARKER}\n"),
                ("duplicate", f"{ss.CREDITS_START_MARKER}\n{ss.CREDITS_START_MARKER}\n{ss.CREDITS_END_MARKER}\n"),
            ]:
                with self.subTest(marker_case=label):
                    credits.write_text(bad_text, encoding="utf-8")
                    for args in (["--check"], [], ["credits", "--check"], ["credits"]):
                        res = subprocess.run([sys.executable, str(tool), *args], cwd=bundle, capture_output=True, text=True)
                        self.assertEqual(res.returncode, 1)
                        self.assertEqual(credits.read_text(encoding="utf-8"), bad_text)

            # Custom --skills-dir must stay isolated and never touch bundle's CREDITS.md
            credits.unlink()
            ext_skills = base / "other-skills"
            make_skill(ext_skills, ss.SUITE_NAME, ss.SUITE_NAME, "Other suite.")
            r_custom = subprocess.run(
                [sys.executable, str(tool), "--skills-dir", str(ext_skills)],
                cwd=bundle, capture_output=True, text=True,
            )
            self.assertEqual(r_custom.returncode, 0, r_custom.stdout + r_custom.stderr)
            self.assertFalse(credits.exists())
            r_custom_chk = subprocess.run(
                [sys.executable, str(tool), "--skills-dir", str(ext_skills), "--check"],
                cwd=bundle, capture_output=True, text=True,
            )
            self.assertEqual(r_custom_chk.returncode, 0, r_custom_chk.stdout + r_custom_chk.stderr)

            # Explicit --credits-path takes priority even with --skills-dir
            explicit_cred = base / "custom-CREDITS.md"
            r_exp_chk = subprocess.run(
                [sys.executable, str(tool), "--skills-dir", str(ext_skills), "--credits-path", str(explicit_cred), "--check"],
                cwd=bundle, capture_output=True, text=True,
            )
            self.assertEqual(r_exp_chk.returncode, 1)
            self.assertFalse(explicit_cred.exists())
            r_exp_sync = subprocess.run(
                [sys.executable, str(tool), "--skills-dir", str(ext_skills), "--credits-path", str(explicit_cred)],
                cwd=bundle, capture_output=True, text=True,
            )
            self.assertEqual(r_exp_sync.returncode, 0, r_exp_sync.stdout + r_exp_sync.stderr)
            self.assertTrue(explicit_cred.is_file())
            self.assertFalse(credits.exists())

            # Rollback when credits_path did NOT exist beforehand and fails during add
            idx = ss.detect_index_path(bundle / "skills")
            lock = bundle / "skills-lock.json"
            before_lock = lock.read_bytes()
            before_idx = idx.read_bytes()
            src = make_skill(base / "incoming", "beta", "beta", "Beta test skill.")
            orig_write = ss.atomic_write

            def fail_missing_credits(path, data):
                if path == credits:
                    raise PermissionError("credits write failed")
                orig_write(path, data)

            with patch.object(ss, "atomic_write", side_effect=fail_missing_credits):
                rc = ss.cmd_add(str(src), bundle / "skills", idx, lock, assume_yes=True, credits_path=credits)
            self.assertEqual(rc, 1)
            self.assertFalse((bundle / "skills" / "beta").exists())
            self.assertFalse(credits.exists())
            self.assertEqual(lock.read_bytes(), before_lock)
            self.assertEqual(idx.read_bytes(), before_idx)

    def test_g3_skills_catalog_curated_links_and_case_sensitive_paths(self):
        import os
        import re

        def exists_exact_case(path: pathlib.Path) -> bool:
            if not path.exists():
                return False
            resolved = path.resolve()
            rel = resolved.relative_to(REPO_ROOT.resolve())
            cur = REPO_ROOT.resolve()
            for part in rel.parts:
                entries = os.listdir(cur)
                if part not in entries:
                    return False
                cur = cur / part
            return True

        catalog = REPO_ROOT / "skills" / ss.SUITE_NAME / "references" / "skills-catalog.md"
        text = catalog.read_text(encoding="utf-8-sig")
        self.assertIn("[Complete skill index](./skills-index.md)", text)
        self.assertNotIn("Complete Catalog", text)
        self.assertNotIn("Every skill installed", text)
        for heading in re.findall(r"^##\s+.+$", text, flags=re.MULTILINE):
            self.assertNotRegex(heading, r"\(\d+\)\s*$", f"Static count left in heading: {heading}")

        for expected_skill in (
            "cut-video",
            "viral-hooks",
            "shader-glsl",
            "threejs-animation",
            "particle-system",
            "yt-title-optimizer",
            "yt-thumbnail-brief",
        ):
            self.assertIn(f"`{expected_skill}`", text)

        cleaned = ss.strip_code_spans(text)
        links = re.findall(r"\[[^\]]+\]\((?!https?://|#|mailto:)([^)]+)\)", cleaned)
        self.assertGreaterEqual(len(links), 65)
        for raw_target in links:
            target = raw_target.strip().split()[0].split("#", 1)[0].split("?", 1)[0]
            resolved = (catalog.parent / target).resolve()
            self.assertTrue(exists_exact_case(resolved), f"Missing or case-mismatched link in skills-catalog.md: {target}")

        # Zero-Scan: launcher and master must route via skills-index.md, never skills-catalog.md
        for core in (
            REPO_ROOT / "skills" / "clipper" / "SKILL.md",
            REPO_ROOT / "skills" / ss.SUITE_NAME / "SKILL.md",
        ):
            self.assertNotIn("skills-catalog.md", core.read_text(encoding="utf-8-sig"))

    def test_g4_pyyaml_and_stdlib_parser_parity_all_skills_and_edge_cases(self):
        import shutil
        import subprocess
        import sys

        def parse_both(md_text: str):
            fm_yaml = ss.parse_frontmatter(md_text)
            lic_yaml = ss.extract_frontmatter_license(md_text)
            orig_yaml = sys.modules.get("yaml")
            sys.modules["yaml"] = None
            try:
                fm_std = ss.parse_frontmatter(md_text)
                lic_std = ss.extract_frontmatter_license(md_text)
            finally:
                if orig_yaml is not None:
                    sys.modules["yaml"] = orig_yaml
                else:
                    sys.modules.pop("yaml", None)
            return (fm_yaml, lic_yaml), (fm_std, lic_std)

        edge_cases = [
            ("single-line", "---\nname: s1\ndescription: Simple line.\nlicense: MIT\n---\n"),
            ("utf8-bom", "\ufeff---\nname: s2\ndescription: \"Quoted: with colon and \\\"quotes\\\".\"\n---\n"),
            ("single-quoted-multiline", "---\nname: s3\ndescription: 'Line one with ''quote''\n  and line two: ok.'\n---\n"),
            ("double-quoted-multiline", "---\nname: s4\ndescription: \"Line one: alpha\n  line two beta\n  line three.\"\nlicense: \"Apache-2.0\"\n---\n"),
            ("folded-block", "---\nname: s5\ndescription: >-\n  Folded line one: colon\n  folded line two.\n---\n"),
            ("literal-block", "---\nname: s6\ndescription: |-\n  Line A\n  Line B\n---\n"),
        ]
        for label, sample in edge_cases:
            with self.subTest(case=label):
                y_res, s_res = parse_both(sample)
                self.assertEqual(y_res, s_res)

        # Every top-level skill in the actual repository must parse identically
        skills_dir = REPO_ROOT / "skills"
        checked = 0
        for entry in sorted(skills_dir.iterdir(), key=lambda p: p.name.lower()):
            md = entry / "SKILL.md"
            if not entry.is_dir() or not md.exists():
                continue
            checked += 1
            text = md.read_text(encoding="utf-8-sig", errors="replace")
            y_res, s_res = parse_both(text)
            self.assertEqual(y_res, s_res, f"Parser mismatch on {entry.name}")
        self.assertGreaterEqual(checked, 75)

        # Generate full index + credits in separate temp targets via normal Python vs python -S
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            idx_yaml = tmp / "index-yaml.md"
            idx_std = tmp / "index-std.md"
            cred_yaml = tmp / "CREDITS-yaml.md"
            cred_std = tmp / "CREDITS-std.md"
            shutil.copy2(REPO_ROOT / "docs" / "CREDITS.md", cred_yaml)
            shutil.copy2(REPO_ROOT / "docs" / "CREDITS.md", cred_std)

            tool = REPO_ROOT / "tools" / "sync_skills.py"
            lock = REPO_ROOT / "skills-lock.json"
            for exe_args, idx_out, cred_out in [
                ([sys.executable, str(tool)], idx_yaml, cred_yaml),
                ([sys.executable, "-S", str(tool)], idx_std, cred_std),
            ]:
                cmd = [
                    *exe_args,
                    "--skills-dir", str(skills_dir),
                    "--index-path", str(idx_out),
                    "--lock-file", str(lock),
                    "--credits-path", str(cred_out),
                ]
                r1 = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
                self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
                first_idx = idx_out.read_bytes()
                first_cred = cred_out.read_bytes()
                r2 = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
                self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
                self.assertEqual(idx_out.read_bytes(), first_idx)
                self.assertEqual(cred_out.read_bytes(), first_cred)

            self.assertEqual(
                idx_yaml.read_text(encoding="utf-8").replace("\r\n", "\n"),
                idx_std.read_text(encoding="utf-8").replace("\r\n", "\n"),
            )
            self.assertEqual(
                cred_yaml.read_text(encoding="utf-8").replace("\r\n", "\n"),
                cred_std.read_text(encoding="utf-8").replace("\r\n", "\n"),
            )

    def test_p3_every_bundled_skill_has_local_license_and_credits_clean(self):
        lock = json.loads((REPO_ROOT / "skills-lock.json").read_text(encoding="utf-8"))["skills"]
        ext = json.loads((REPO_ROOT / "external-skills.json").read_text(encoding="utf-8"))["skills"]
        skills_dir = REPO_ROOT / "skills"

        # 1. Every single bundled skill folder must have local license evidence (zero unlicensed folders)
        missing_license = []
        bundled_names = []
        for entry in sorted(skills_dir.iterdir(), key=lambda p: p.name.casefold()):
            if not entry.is_dir() or not (entry / "SKILL.md").is_file():
                continue
            bundled_names.append(entry.name)
            has_lic = any((entry / fname).is_file() for fname in ("LICENSE", "LICENSE.txt", "LICENSE.md"))
            if not has_lic:
                missing_license.append(entry.name)
        self.assertEqual(missing_license, [], f"Skills missing local license file: {missing_license}")
        self.assertGreaterEqual(len(bundled_names), 75)

        # 2. All 17 excluded skills are absent from skills/ and skills-lock.json, and present in external-skills.json
        self.assertEqual(len(ext), 17)
        for excluded_name in ext:
            self.assertFalse((skills_dir / excluded_name).exists(), f"Excluded skill still in skills/: {excluded_name}")
            self.assertNotIn(excluded_name, lock, f"Excluded skill still in skills-lock.json: {excluded_name}")

        # 3. Four matched upstream skills are pinned in skills-lock.json with local LICENSE
        for pinned_name in ("moneyprinterturbo-video", "no-slop-motion", "openshorts", "youtube-shorts-generator"):
            self.assertIn(pinned_name, lock)
            self.assertRegex(lock[pinned_name].get("commit", ""), r"^[0-9a-f]{40}$")
            self.assertTrue((skills_dir / pinned_name / "LICENSE").is_file())

        # 4. All chengfeng Apache-2.0 skills carry NOTICE.md alongside LICENSE
        for skill_name, entry in sorted(lock.items()):
            if entry.get("source") == "Agentchengfeng/chengfeng-videocut-skills":
                self.assertTrue((skills_dir / skill_name / "NOTICE.md").is_file(), f"Missing NOTICE.md in {skill_name}")

        # 5. add-sfx includes upstream LICENSE.md and CREDITS.md has zero 'not yet checked' table rows
        self.assertTrue((skills_dir / "add-sfx" / "LICENSE.md").is_file())
        credits_text = (REPO_ROOT / "docs" / "CREDITS.md").read_text(encoding="utf-8")
        self.assertIn("Remotion License (`LICENSE.md`)", credits_text)
        self.assertNotIn("| not yet checked |", credits_text)
        self.assertIn("OFL.txt", credits_text)
        self.assertIn("external-skills.json", credits_text)

    def test_external_skills_manifest_and_opt_in_fetcher(self):
        import subprocess

        spec = importlib.util.spec_from_file_location("fetch_external_skill", TOOLS_DIR / "fetch_external_skill.py")
        fes = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(fes)

        # Installer must never auto-download external skills
        installer_src = (REPO_ROOT / "skills" / "clipper" / "scripts" / "install.ps1").read_text(encoding="utf-8")
        # The local catalog is an exclusion list, never an instruction to fetch.
        self.assertIn("external-skills.json", installer_src)
        self.assertNotIn("Invoke-WebRequest", installer_src)
        self.assertNotIn("fetch_external_skill", installer_src)

        # Validate manifest entries
        manifest_path = REPO_ROOT / "external-skills.json"
        skills = fes.load_manifest(manifest_path)
        self.assertEqual(len(skills), 17)
        for name, entry in skills.items():
            self.assertTrue(entry.get("source"), f"Missing source for {name}")
            self.assertRegex(entry.get("commit", ""), r"^[0-9a-f]{40}$", f"Invalid commit for {name}")
            self.assertTrue(entry.get("skillPath"), f"Missing skillPath for {name}")
            self.assertTrue(entry.get("license"), f"Missing license for {name}")
            self.assertTrue(entry.get("terms"), f"Missing terms for {name}")

        # List command works offline
        listed = []
        self.assertEqual(fes.list_external_skills(manifest_path, print_fn=listed.append), 0)
        self.assertIn("openchatcut", "\n".join(listed))

        # Test opt-in download against a local git repo (no network)
        with tempfile.TemporaryDirectory() as td:
            base = pathlib.Path(td)
            upstream = base / "upstream-repo"
            skill_sub = upstream / "skills" / "demo-ext"
            skill_sub.mkdir(parents=True)
            (skill_sub / "SKILL.md").write_text("---\nname: demo-ext\ndescription: Demo external skill.\n---\n", encoding="utf-8")
            (skill_sub / ".env").write_text("SECRET=skip\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(upstream), "init", "-q", "-b", "main"], check=True)
            subprocess.run(["git", "-C", str(upstream), "config", "user.email", "t@example.com"], check=True)
            subprocess.run(["git", "-C", str(upstream), "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", str(upstream), "add", "."], check=True)
            subprocess.run(["git", "-C", str(upstream), "commit", "-q", "-m", "init"], check=True)
            sha = subprocess.run(["git", "-C", str(upstream), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()

            fake_manifest = base / "external-skills.json"
            fake_manifest.write_text(
                json.dumps({
                    "version": 1,
                    "skills": {
                        "demo-ext": {
                            "source": "example/demo",
                            "sourceType": "github",
                            "commit": sha,
                            "skillPath": "skills/demo-ext/SKILL.md",
                            "license": "AGPL-3.0",
                            "reason": "Copyleft test.",
                            "terms": "Must follow AGPL-3.0.",
                        }
                    },
                }),
                encoding="utf-8",
            )
            dest_skills = base / "skills"
            logs = []

            # Declining terms aborts without creating destination
            rc_decline = fes.fetch_external_skill(
                "demo-ext", fake_manifest, dest_skills,
                accept_terms=False, repo_url_override=str(upstream),
                input_fn=lambda _: "n", print_fn=logs.append,
            )
            self.assertEqual(rc_decline, 1)
            self.assertFalse((dest_skills / "demo-ext").exists())
            self.assertIn("AGPL-3.0", "\n".join(logs))

            # Accepting terms downloads exact pinned commit and strips ignored .env
            rc_ok = fes.fetch_external_skill(
                "demo-ext", fake_manifest, dest_skills,
                accept_terms=True, repo_url_override=str(upstream),
                print_fn=logs.append,
            )
            self.assertEqual(rc_ok, 0)
            self.assertTrue((dest_skills / "demo-ext" / "SKILL.md").is_file())
            self.assertFalse((dest_skills / "demo-ext" / ".env").exists())

            # Re-fetching existing skill refuses overwrite
            rc_dup = fes.fetch_external_skill(
                "demo-ext", fake_manifest, dest_skills,
                accept_terms=True, repo_url_override=str(upstream),
                print_fn=logs.append,
            )
            self.assertEqual(rc_dup, 1)

    def test_f1_add_rejects_symlinks_without_modifying_state(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            outside_file = root / "secret.txt"
            outside_file.write_text("SECRET", encoding="utf-8")
            outside_dir = root / "outside_dir"
            outside_dir.mkdir()
            (outside_dir / "leak.txt").write_text("DIR-SECRET", encoding="utf-8")

            incoming = root / "incoming"
            incoming.mkdir()
            (incoming / "SKILL.md").write_text(
                "---\nname: sym-skill\ndescription: Symlink test.\n---\n",
                encoding="utf-8",
            )
            try:
                os.symlink(outside_file, incoming / "leak.md")
                os.symlink(outside_dir, incoming / "leak_dir", target_is_directory=True)
            except OSError as exc:
                self.skipTest(f"OS refused symlink creation: {exc}")

            skills = root / "skills"
            make_skill(skills, ss.SUITE_NAME, ss.SUITE_NAME, "Master suite.")
            index = ss.detect_index_path(skills)
            lock = root / "skills-lock.json"
            self.assertEqual(ss.cmd_sync(skills, index, False), 0)
            index_before = index.read_bytes()

            logs: list[str] = []
            rc = ss.cmd_add(str(incoming), skills, index, lock, assume_yes=True, print_fn=logs.append)
            self.assertEqual(rc, 1)
            out = "\n".join(logs)
            self.assertIn("leak.md", out)
            self.assertIn("leak_dir/", out)
            self.assertFalse((skills / "sym-skill").exists())
            self.assertFalse(lock.exists())
            self.assertEqual(index.read_bytes(), index_before)

    def test_f1_add_rejects_windows_junction_without_modifying_state(self):
        if os.name != "nt":
            self.skipTest("Windows junction test")
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            outside_dir = root / "outside_dir"
            outside_dir.mkdir()
            (outside_dir / "secret.txt").write_text("SECRET", encoding="utf-8")

            incoming = root / "incoming"
            incoming.mkdir()
            (incoming / "SKILL.md").write_text(
                "---\nname: junc-skill\ndescription: Junction test.\n---\n",
                encoding="utf-8",
            )
            res = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(incoming / "leak_dir"), str(outside_dir)],
                capture_output=True, text=True,
            )
            if res.returncode != 0:
                self.skipTest(f"mklink /J unavailable: {res.stderr.strip()}")

            skills = root / "skills"
            make_skill(skills, ss.SUITE_NAME, ss.SUITE_NAME, "Master suite.")
            index = ss.detect_index_path(skills)
            lock = root / "skills-lock.json"
            self.assertEqual(ss.cmd_sync(skills, index, False), 0)
            index_before = index.read_bytes()

            logs: list[str] = []
            rc = ss.cmd_add(str(incoming), skills, index, lock, assume_yes=True, print_fn=logs.append)
            self.assertEqual(rc, 1)
            self.assertIn("leak_dir/", "\n".join(logs))
            self.assertFalse((skills / "junc-skill").exists())
            self.assertFalse(lock.exists())
            self.assertEqual(index.read_bytes(), index_before)

    def test_f2_sync_refreshes_stale_index_even_with_broken_skill_and_preserves_credits(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            skills = root / "skills"
            make_skill(skills, ss.SUITE_NAME, ss.SUITE_NAME, "Master suite.")
            make_skill(skills, "my-skill", "my-skill", "Valid frontmatter with broken link.", "[bad](./missing.md)")
            index = ss.detect_index_path(skills)
            index.parent.mkdir(parents=True, exist_ok=True)
            index.write_text("**Total skills:** 999\n| `ghost` | old | [`ghost/SKILL.md`](../../ghost/SKILL.md) |\n", encoding="utf-8")
            credits = root / "docs" / "CREDITS.md"
            credits.parent.mkdir(parents=True)
            original_credits = "# Original Credits\n"
            credits.write_text(original_credits, encoding="utf-8")

            # Sync refreshes existing index from readable folders, leaves CREDITS untouched, and still exits 1
            rc = ss.cmd_sync(skills, index, check_only=False, credits_path=credits)
            self.assertEqual(rc, 1)
            idx_text = index.read_text(encoding="utf-8")
            self.assertIn("**Total skills:** 2", idx_text)
            self.assertIn("`my-skill`", idx_text)
            self.assertNotIn("ghost", idx_text)
            self.assertEqual(credits.read_text(encoding="utf-8"), original_credits)

            # --check still fails without mutating a stale index
            stale_text = idx_text + "\nstale\n"
            index.write_text(stale_text, encoding="utf-8")
            self.assertEqual(ss.cmd_sync(skills, index, check_only=True, credits_path=credits), 1)
            self.assertEqual(index.read_text(encoding="utf-8"), stale_text)


if __name__ == "__main__":
    unittest.main()
