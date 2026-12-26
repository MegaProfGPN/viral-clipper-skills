import importlib.util
import json
import pathlib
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
            self.assertIn("**Jumlah skill:** 2", content)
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


if __name__ == "__main__":
    unittest.main()
