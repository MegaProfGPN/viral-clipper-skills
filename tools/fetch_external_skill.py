#!/usr/bin/env python3
"""
Optional downloader for external third-party skills listed in external-skills.json.

These skills are excluded from the core bundle (due to copyleft, non-commercial,
or missing upstream licenses) and are NEVER downloaded automatically by install.ps1.
The user must review and explicitly accept each upstream skill's terms before downloading.

Commands:
  python tools/fetch_external_skill.py --list
  python tools/fetch_external_skill.py <skill-name> [--skills-dir PATH] [--accept-terms]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

# Reuse ignore filter from sync_skills.py without adding external dependencies
TOOLS_DIR = pathlib.Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
import sync_skills as ss  # noqa: E402


def load_manifest(manifest_path: pathlib.Path) -> dict[str, dict]:
    if not manifest_path.is_file():
        raise ValueError(f"External skills manifest not found: {manifest_path}")
    data = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    skills = data.get("skills")
    if not isinstance(skills, dict):
        raise ValueError(f"Invalid external-skills.json structure: {manifest_path}")
    return skills


def list_external_skills(manifest_path: pathlib.Path, print_fn=print) -> int:
    try:
        skills = load_manifest(manifest_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print_fn(f"ERROR: {exc}")
        return 1
    print_fn(f"Optional external skills ({len(skills)}) in {manifest_path.name}:")
    for name in sorted(skills, key=lambda s: s.casefold()):
        entry = skills[name]
        sha = str(entry.get("commit", ""))[:7] or "-"
        print_fn(
            f"  - {name}: {entry.get('source')} @ {sha} | {entry.get('license', 'unknown')}"
        )
    return 0


def fetch_external_skill(
    skill_name: str,
    manifest_path: pathlib.Path,
    skills_dir: pathlib.Path,
    *,
    accept_terms: bool = False,
    repo_url_override: str | None = None,
    input_fn=input,
    print_fn=print,
) -> int:
    try:
        skills = load_manifest(manifest_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print_fn(f"ERROR: {exc}")
        return 1

    if skill_name not in skills:
        print_fn(f"ERROR: Unknown external skill '{skill_name}'. Run with --list to see available entries.")
        return 1

    entry = skills[skill_name]
    source = str(entry.get("source", "")).strip()
    commit = str(entry.get("commit", "")).strip()
    skill_path = str(entry.get("skillPath", "SKILL.md")).strip()
    lic = str(entry.get("license", "Unknown")).strip()
    reason = str(entry.get("reason", "")).strip()
    terms = str(entry.get("terms", "")).strip()

    if not source or not commit:
        print_fn(f"ERROR: Manifest entry for '{skill_name}' is missing source or commit.")
        return 1

    dest_dir = skills_dir.resolve() / skill_name
    if dest_dir.exists():
        print_fn(f"ERROR: Destination already exists: {dest_dir}; refusing to overwrite.")
        return 1

    repo_url = repo_url_override or f"https://github.com/{source}.git"
    print_fn(f"External skill : {skill_name}")
    print_fn(f"Upstream repo  : https://github.com/{source}")
    print_fn(f"Pinned commit  : {commit}")
    print_fn(f"Upstream path  : {skill_path}")
    print_fn(f"License status : {lic}")
    if reason:
        print_fn(f"Excluded why   : {reason}")
    if terms:
        print_fn(f"Terms          : {terms}")

    if not accept_terms:
        reply = input_fn(
            f"Do you accept the upstream terms above and want to download '{skill_name}' directly from {source}? [y/N]: "
        ).strip().lower()
        if reply not in ("y", "yes"):
            print_fn("Aborted by user (terms not accepted).")
            return 1

    tmp_dir = pathlib.Path(tempfile.mkdtemp(prefix="ext-skill-"))
    try:
        for cmd in (
            ["git", "-C", str(tmp_dir), "init", "--quiet"],
            ["git", "-C", str(tmp_dir), "fetch", "--quiet", "--depth", "1", repo_url, commit],
            ["git", "-C", str(tmp_dir), "checkout", "--quiet", "--detach", commit],
        ):
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0:
                print_fn(f"ERROR: {' '.join(cmd[:4])} failed: {res.stderr.strip()}")
                return 1

        rel_md = pathlib.PurePosixPath(skill_path)
        src_dir = (tmp_dir / pathlib.Path(*rel_md.parts[:-1])) if len(rel_md.parts) > 1 else tmp_dir
        if not (src_dir / "SKILL.md").is_file():
            print_fn(f"ERROR: SKILL.md not found at '{skill_path}' in {source} @ {commit}")
            return 1
        symlinks = ss.find_symlinks(src_dir)
        if symlinks:
            print_fn(f"ERROR: Refusing to download external skill '{skill_name}' containing symlink(s)/junction(s):")
            for sym in symlinks:
                print_fn(f"  - {sym}")
            return 1

        skills_dir.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src_dir, dest_dir, ignore=ss.make_copy_ignore())
        print_fn(f"Downloaded external skill '{skill_name}' -> {dest_dir}")
        print_fn("Next step: run 'python tools/sync_skills.py' (or 'python .agents/tools/sync_skills.py' in a workspace) to update your local index.")
        return 0
    except (OSError, shutil.Error) as exc:
        if dest_dir.exists():
            shutil.rmtree(dest_dir, ignore_errors=True)
        print_fn(f"ERROR: {exc}")
        return 1
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Opt-in downloader for external skills excluded from the core bundle."
    )
    parser.add_argument("skill_name", nargs="?", default=None, help="Skill name from external-skills.json")
    parser.add_argument("--list", action="store_true", help="List available external skills and their license status")
    parser.add_argument("--manifest", default=None, help="Path to external-skills.json")
    parser.add_argument("--skills-dir", default=None, help="Target skills/ or .agents/skills/ directory")
    parser.add_argument("--accept-terms", action="store_true", help="Confirm acceptance of upstream terms non-interactively")
    parser.add_argument("--repo-url", default=None, help=argparse.SUPPRESS)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = TOOLS_DIR.parent
    manifest_path = pathlib.Path(args.manifest).resolve() if args.manifest else (repo_root / "external-skills.json")
    if args.list:
        return list_external_skills(manifest_path)
    if not args.skill_name:
        print("ERROR: Provide <skill-name> or --list.", file=sys.stderr)
        return 1
    skills_dir = ss.detect_skills_dir(repo_root, args.skills_dir)
    return fetch_external_skill(
        args.skill_name,
        manifest_path,
        skills_dir,
        accept_terms=args.accept_terms,
        repo_url_override=args.repo_url,
    )


if __name__ == "__main__":
    sys.exit(main())
