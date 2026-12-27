#!/usr/bin/env python3
"""
Automatic skill discovery, validation, indexing, and safe onboarding tool.

Supports both repository layouts (`skills/`) and installed layouts (`.agents/skills/`).

Commands:
  python tools/sync_skills.py [--skills-dir PATH]          Regenerate SUITE/references/skills-index.md (and docs/CREDITS.md in repo checkout)
  python tools/sync_skills.py --check [--skills-dir PATH]  Validate names, duplicates, descriptions, relative links, index, and CREDITS freshness
  python tools/sync_skills.py credits [--check]            Regenerate or validate docs/CREDITS.md from skills/ and skills-lock.json
  python tools/sync_skills.py add <folder-or-url> [--skills-dir PATH] [--lock-file PATH] [--yes]
                                                           Inspect contents/scripts, ask confirmation, copy without overwriting,
                                                           update skills-lock.json, skills-index.md (and docs/CREDITS.md in repo checkout)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from urllib.parse import urlparse


SUITE_NAME = "viral-video-clipper-suite"
MAX_DESC_LEN = 1024
SCRIPT_EXTS = {".py", ".js", ".mjs", ".cjs", ".ps1", ".sh", ".bat", ".cmd", ".ts"}
CREDITS_START_MARKER = "<!-- AUTO-GENERATED:CREDITS:START -->"
CREDITS_END_MARKER = "<!-- AUTO-GENERATED:CREDITS:END -->"
LOCAL_PATH_RE = re.compile(r"^(?:[A-Za-z]:[\\/]|/|\\\\|~/|\.\.?[\\/])")
GITHUB_SLUG_RE = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")

# Unambiguous debug, cache, temp, and secret artifacts stripped automatically on skill add/hash/list.
# Media assets and env templates (.env.example/.sample/.template) are preserved.
IGNORE_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
IGNORE_EXTS = {".pyc", ".pyo", ".pyd", ".log", ".tmp", ".bak", ".swp", ".swo"}
IGNORE_FILES = {".ds_store", "thumbs.db"}
IGNORE_PREFIXES = (".sync-", ".candidate-", ".broll-", ".subs-")
ENV_TEMPLATE_NAMES = {".env.example", ".env.sample", ".env.template"}


def is_ignored_name(name: str) -> bool:
    lower = name.casefold()
    if lower in IGNORE_DIRS or lower in IGNORE_FILES or lower.startswith(IGNORE_PREFIXES):
        return True
    if (lower == ".env" or lower.startswith(".env.")) and lower not in ENV_TEMPLATE_NAMES:
        return True
    return pathlib.PurePath(lower).suffix in IGNORE_EXTS


def is_ignored_rel(rel_path: pathlib.Path) -> bool:
    return any(is_ignored_name(part) for part in rel_path.parts)


def make_copy_ignore():
    def _ignore(_dir: str, names: list[str]) -> set[str]:
        return {n for n in names if is_ignored_name(n)}
    return _ignore


def find_debug_artifacts(skills_dir: pathlib.Path) -> list[str]:
    """Find non-bytecode debug/temp/secret artifacts accidentally left inside skills/."""
    found: list[str] = []
    if not skills_dir.is_dir():
        return found
    for p in sorted(skills_dir.rglob("*")):
        rel = p.relative_to(skills_dir)
        lower_parts = tuple(part.casefold() for part in rel.parts)
        # Skip Python bytecode caches created during normal local test execution
        if any(part in ("__pycache__", ".git") for part in lower_parts) or p.suffix.casefold() in (".pyc", ".pyo", ".pyd"):
            continue
        if p.is_dir() and p.name.casefold() in IGNORE_DIRS:
            found.append(f"Debug/vendor directory in skills/: {rel.as_posix()}/")
        elif p.is_file() and not any(part in IGNORE_DIRS for part in lower_parts[:-1]) and is_ignored_name(p.name):
            found.append(f"Debug/secret artifact in skills/: {rel.as_posix()}")
    return found


def find_gitignored_skill_assets(
    repo_root: pathlib.Path,
    skills_dir: pathlib.Path,
    candidate_name: str | None = None,
    candidate_stage: pathlib.Path | None = None,
) -> list[str]:
    """Return skill files that Git would silently omit via .gitignore."""
    if not (repo_root / ".git").exists():
        return []
    try:
        rel_skills = skills_dir.resolve().relative_to(repo_root.resolve())
    except ValueError:
        return []
    if not shutil.which("git"):
        return []

    check_paths: list[str] = []
    if candidate_name is not None and candidate_stage is not None:
        for p in sorted(candidate_stage.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(candidate_stage)
            if is_ignored_rel(rel):
                continue
            check_paths.append((rel_skills / candidate_name / rel).as_posix())
    else:
        for entry in sorted(skills_dir.iterdir(), key=lambda x: x.name.lower()):
            if not entry.is_dir() or entry.name.startswith("."):
                continue
            skill_md = entry / "SKILL.md"
            if not skill_md.exists():
                continue
            text = skill_md.read_text(encoding="utf-8-sig", errors="replace")
            cleaned = strip_code_spans(text)
            for lm in re.finditer(r"\[[^\]]+\]\((?!https?://|#|mailto:)([^)]+)\)", cleaned):
                raw_target = lm.group(1).strip()
                if raw_target.startswith("<") and raw_target.endswith(">"):
                    raw_target = raw_target[1:-1].strip()
                target = raw_target.split()[0] if raw_target else ""
                target = target.split("#", 1)[0].split("?", 1)[0]
                if not target:
                    continue
                resolved = (skill_md.parent / target).resolve()
                if resolved.is_file():
                    try:
                        rel = resolved.relative_to(repo_root.resolve())
                    except ValueError:
                        continue
                    if not is_ignored_rel(rel):
                        check_paths.append(rel.as_posix())

    if not check_paths:
        return []
    # Deduplicate while keeping order
    check_paths = list(dict.fromkeys(check_paths))
    res = subprocess.run(
        ["git", "-C", str(repo_root), "check-ignore", "-z", "--stdin"],
        input=("\0".join(check_paths) + "\0").encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if res.returncode not in (0, 1):
        return []
    ignored = [p for p in res.stdout.decode("utf-8", errors="replace").split("\0") if p]
    return ignored


def detect_skills_dir(repo_root: pathlib.Path, explicit: str | None = None) -> pathlib.Path:
    if explicit:
        return pathlib.Path(explicit).resolve()
    for candidate in (repo_root / "skills", repo_root / ".agents" / "skills"):
        if candidate.is_dir():
            return candidate.resolve()
    return (repo_root / "skills").resolve()


def detect_index_path(skills_dir: pathlib.Path, explicit: str | None = None) -> pathlib.Path:
    if explicit:
        return pathlib.Path(explicit).resolve()
    return skills_dir / SUITE_NAME / "references" / "skills-index.md"


def is_bundle_repo_root(repo_root: pathlib.Path) -> bool:
    """Return True when tools/sync_skills.py lives in a bundle repository layout (not .agents/)."""
    if repo_root.name == ".agents":
        return False
    if not (repo_root / "skills").is_dir():
        return False
    return (
        (repo_root / "docs").is_dir()
        or (repo_root / "skills-lock.json").is_file()
        or (repo_root / "package.json").is_file()
    )


def detect_credits_path(
    repo_root: pathlib.Path,
    explicit: str | None = None,
    *,
    custom_skills_dir: bool = False,
) -> pathlib.Path | None:
    if explicit:
        return pathlib.Path(explicit).resolve()
    if custom_skills_dir or not is_bundle_repo_root(repo_root):
        return None
    return (repo_root / "docs" / "CREDITS.md").resolve()


def _find_double_quote_end(s: str, start: int = 0) -> int:
    """Return index of the first unescaped double quote at or after start, or -1."""
    i = start
    while i < len(s):
        ch = s[i]
        if ch == "\\":
            i += 2
            continue
        if ch == '"':
            return i
        i += 1
    return -1


def _find_single_quote_end(s: str, start: int = 0) -> int:
    """Return index of the closing single quote (skipping '' escapes), or -1."""
    i = start
    while i < len(s):
        if s[i] == "'":
            if i + 1 < len(s) and s[i + 1] == "'":
                i += 2
                continue
            return i
        i += 1
    return -1


def _unescape_double_quoted(text: str) -> str:
    """Decode common YAML double-quoted escape sequences without external deps."""
    simple = {
        "\\": "\\",
        '"': '"',
        "/": "/",
        "n": "\n",
        "r": "\r",
        "t": "\t",
        "b": "\b",
        "f": "\f",
        "0": "\0",
        " ": " ",
    }
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch != "\\" or i + 1 >= n:
            out.append(ch)
            i += 1
            continue
        nxt = text[i + 1]
        if nxt in simple:
            out.append(simple[nxt])
            i += 2
        elif nxt == "x" and i + 3 < n:
            try:
                out.append(chr(int(text[i + 2 : i + 4], 16)))
                i += 4
            except ValueError:
                out.append(ch)
                i += 1
        elif nxt == "u" and i + 5 < n:
            try:
                out.append(chr(int(text[i + 2 : i + 6], 16)))
                i += 6
            except ValueError:
                out.append(ch)
                i += 1
        elif nxt == "U" and i + 9 < n:
            try:
                out.append(chr(int(text[i + 2 : i + 10], 16)))
                i += 10
            except ValueError:
                out.append(ch)
                i += 1
        else:
            out.append(nxt)
            i += 2
    return "".join(out)


def _fold_yaml_segments(segments: list[str], *, handle_escaped_break: bool = False) -> str:
    """Fold YAML multiline scalar lines (single break -> space, blank lines -> newlines)."""
    out: list[str] = []
    blank_run = 0
    skip_next_sep = False
    for idx, seg in enumerate(segments):
        is_last = idx == len(segments) - 1
        if idx == 0:
            cleaned = seg.rstrip(" \t")
        elif is_last:
            cleaned = seg.lstrip(" \t")
        else:
            cleaned = seg.strip(" \t")

        if cleaned == "" and not is_last and idx > 0:
            blank_run += 1
            continue

        if out:
            if skip_next_sep:
                skip_next_sep = False
            elif blank_run > 0:
                out.append("\n" * blank_run)
                blank_run = 0
            elif cleaned != "":
                out.append(" ")

        if handle_escaped_break and not is_last:
            # Count trailing backslashes; odd count means an escaped line break.
            bs = 0
            k = len(cleaned) - 1
            while k >= 0 and cleaned[k] == "\\":
                bs += 1
                k -= 1
            if bs % 2 == 1:
                cleaned = cleaned[:-1]
                skip_next_sep = True

        out.append(cleaned)
    return "".join(out)


def _parse_frontmatter_stdlib(raw: str) -> dict[str, str]:
    """Pure-stdlib YAML frontmatter parser for top-level scalar keys."""
    lines = raw.splitlines()
    result: dict[str, str] = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        km = re.match(r"^([A-Za-z0-9_-]+):(?:\s+(.*)|\s*)$", line)
        if not km:
            i += 1
            continue
        key = km.group(1)
        val = (km.group(2) or "").strip()
        i += 1

        if re.fullmatch(r"[>|][+-]?", val):
            fold = val.startswith(">")
            block: list[str] = []
            while i < len(lines) and (lines[i].startswith((" ", "\t")) or lines[i].strip() == ""):
                block.append(lines[i])
                i += 1
            # Trim trailing empty lines for strip/clip behavior
            while block and block[-1].strip() == "":
                block.pop()
            if fold:
                joined = _fold_yaml_segments([b.strip() for b in block])
            else:
                indents = [len(b) - len(b.lstrip(" ")) for b in block if b.strip()]
                min_indent = min(indents) if indents else 0
                joined = "\n".join(b[min_indent:] if len(b) >= min_indent else "" for b in block)
            result[key] = joined.strip()
            continue

        if val.startswith('"'):
            end_pos = _find_double_quote_end(val, 1)
            if end_pos != -1:
                result[key] = _unescape_double_quoted(val[1:end_pos]).strip()
                continue
            segs = [val[1:]]
            closed = False
            while i < len(lines):
                cur = lines[i]
                i += 1
                end_pos = _find_double_quote_end(cur, 0)
                if end_pos != -1:
                    segs.append(cur[:end_pos])
                    closed = True
                    break
                segs.append(cur)
            if not closed:
                raise ValueError(f"Invalid YAML: unterminated double-quoted value for '{key}'")
            folded = _fold_yaml_segments(segs, handle_escaped_break=True)
            result[key] = _unescape_double_quoted(folded).strip()
            continue

        if val.startswith("'"):
            end_pos = _find_single_quote_end(val, 1)
            if end_pos != -1:
                result[key] = val[1:end_pos].replace("''", "'").strip()
                continue
            segs = [val[1:]]
            closed = False
            while i < len(lines):
                cur = lines[i]
                i += 1
                end_pos = _find_single_quote_end(cur, 0)
                if end_pos != -1:
                    segs.append(cur[:end_pos])
                    closed = True
                    break
                segs.append(cur)
            if not closed:
                raise ValueError(f"Invalid YAML: unterminated single-quoted value for '{key}'")
            folded = _fold_yaml_segments(segs)
            result[key] = folded.replace("''", "'").strip()
            continue

        if val:
            # Support plain unquoted multiline scalars wrapped onto indented lines
            segs = [val]
            j = i
            while j < len(lines):
                if lines[j].startswith((" ", "\t")):
                    segs.append(lines[j])
                    j += 1
                    continue
                if lines[j].strip() == "":
                    # Only include blank line if followed by an indented continuation
                    k = j + 1
                    while k < len(lines) and lines[k].strip() == "":
                        k += 1
                    if k < len(lines) and lines[k].startswith((" ", "\t")):
                        segs.extend(lines[j:k])
                        j = k
                        continue
                break
            i = j
            if len(segs) > 1:
                result[key] = _fold_yaml_segments(segs).strip()
            else:
                result[key] = val.strip()
        else:
            result[key] = ""

    return result


def parse_frontmatter(text: str) -> dict[str, str]:
    """
    Parse YAML frontmatter (`name` and `description`) from a SKILL.md string.
    Uses PyYAML when installed, with a pure-stdlib fallback for zero-dependency runs.
    """
    text = text.lstrip("\ufeff")
    m = re.match(r"^---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.DOTALL)
    if not m:
        raise ValueError("Missing YAML frontmatter delimited by ---")
    raw = m.group(1)

    try:
        import yaml  # type: ignore

        try:
            data = yaml.safe_load(raw)
        except yaml.YAMLError as exc:
            raise ValueError(f"Invalid YAML: {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError("Frontmatter must be a YAML mapping")
        return {
            "name": "" if data.get("name") is None else str(data.get("name")).strip(),
            "description": "" if data.get("description") is None else str(data.get("description")).strip(),
        }
    except ImportError:
        pass

    result = _parse_frontmatter_stdlib(raw)
    return {
        "name": result.get("name", "").strip(),
        "description": result.get("description", "").strip(),
    }


def strip_code_spans(md_text: str) -> str:
    """Remove fenced code blocks and inline code spans before scanning markdown links."""
    no_fences = re.sub(r"```.*?```", "", md_text, flags=re.DOTALL)
    no_tildes = re.sub(r"~~~.*?~~~", "", no_fences, flags=re.DOTALL)
    return re.sub(r"`[^`\r\n]*`", "", no_tildes)


def find_broken_relative_links(md_path: pathlib.Path, md_text: str) -> list[str]:
    cleaned = strip_code_spans(md_text)
    broken: list[str] = []
    for lm in re.finditer(r"\[[^\]]+\]\((?!https?://|#|mailto:)([^)]+)\)", cleaned):
        raw_target = lm.group(1).strip()
        if raw_target.startswith("<") and raw_target.endswith(">"):
            raw_target = raw_target[1:-1].strip()
        # Strip optional markdown link title
        target = raw_target.split()[0] if raw_target else ""
        target = target.split("#", 1)[0].split("?", 1)[0]
        if not target:
            continue
        resolved = md_path.parent / target
        if not resolved.exists():
            broken.append(target)
    return broken


def short_desc(desc: str, max_len: int = 120) -> str:
    single = re.sub(r"\s+", " ", desc).strip().replace("|", "\\|")
    if len(single) <= max_len:
        return single
    cut = single[: max_len - 1].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return (cut if cut else single[: max_len - 1]) + "…"


def scan_skills(skills_dir: pathlib.Path, *, pending_index: pathlib.Path | None = None) -> tuple[list[dict], list[str]]:
    """Scan all skill directories and return (records, validation_errors)."""
    if not skills_dir.is_dir():
        return [], [f"Skills directory not found: {skills_dir}"]

    records: list[dict] = []
    errors: list[str] = []
    seen_names: dict[str, str] = {}

    for entry in sorted(skills_dir.iterdir(), key=lambda p: p.name.lower()):
        if not entry.is_dir() or entry.name.startswith(".") or entry.name == "__pycache__":
            continue
        skill_md = entry / "SKILL.md"
        if not skill_md.exists():
            errors.append(f"Missing SKILL.md in folder: {entry.name}")
            continue
        text = skill_md.read_text(encoding="utf-8-sig", errors="replace")
        try:
            fm = parse_frontmatter(text)
        except ValueError as exc:
            errors.append(f"{entry.name}/SKILL.md: {exc}")
            continue

        name = fm["name"]
        desc = fm["description"]

        if not name:
            errors.append(f"{entry.name}/SKILL.md: frontmatter 'name' is empty")
        elif name != entry.name:
            errors.append(f"Name mismatch: folder '{entry.name}' != frontmatter name '{name}'")

        if name:
            if name in seen_names:
                errors.append(f"Duplicate skill name '{name}' in '{seen_names[name]}' and '{entry.name}'")
            else:
                seen_names[name] = entry.name

        if not desc:
            errors.append(f"{entry.name}/SKILL.md: frontmatter 'description' is empty")
        elif len(desc) > MAX_DESC_LEN:
            errors.append(
                f"{entry.name}/SKILL.md: description length {len(desc)} exceeds {MAX_DESC_LEN} chars"
            )

        for rel in find_broken_relative_links(skill_md, text):
            # The master links to the generated file itself. Defer only that
            # exact target while regenerating, never during --check.
            if pending_index is not None and (skill_md.parent / rel).resolve() == pending_index:
                continue
            errors.append(f"Broken relative link in {entry.name}/SKILL.md -> {rel}")

        records.append({
            "folder": entry.name,
            "name": name or entry.name,
            "description": desc,
            "path": f"{entry.name}/SKILL.md",
            "rel_link": f"../../{entry.name}/SKILL.md",
        })

    return records, errors


def render_index(records: list[dict]) -> str:
    """Render deterministic markdown index for SUITE/references/skills-index.md."""
    lines = [
        "# Auto-Generated Skill Index (`skills-index.md`)",
        "",
        "> This file is generated automatically by `tools/sync_skills.py`. Do not edit manually.",
        "> If a needed skill is not listed, run `python tools/sync_skills.py`.",
        "",
        f"**Total skills:** {len(records)}",
        "",
        "| Name | Short description | Path |",
        "| :--- | :--- | :--- |",
    ]
    for rec in records:
        lines.append(
            f"| `{rec['name']}` | {short_desc(rec['description'])} | [`{rec['path']}`]({rec['rel_link']}) |"
        )
    lines.append("")
    return "\n".join(lines)


def extract_frontmatter_license(text: str) -> str:
    """Extract optional single-line `license` field from SKILL.md frontmatter."""
    text = text.lstrip("\ufeff")
    m = re.match(r"^---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.DOTALL)
    if not m:
        return ""
    raw = m.group(1)
    try:
        import yaml  # type: ignore

        data = yaml.safe_load(raw)
        if isinstance(data, dict) and data.get("license") is not None:
            val = str(data.get("license")).strip()
            return re.sub(r"\s+", " ", val).replace("|", "\\|")
        return ""
    except Exception:
        pass

    try:
        val = _parse_frontmatter_stdlib(raw).get("license", "").strip()
    except ValueError:
        return ""
    return re.sub(r"\s+", " ", val).replace("|", "\\|") if val else ""


def classify_license_text(text: str) -> str | None:
    """Conservatively classify well-known license headers from local file text."""
    head = text[:4000]
    lower = head.lower()
    if "remotion license" in lower:
        return "Remotion License"
    if "apache license" in lower and "version 2.0" in lower:
        return "Apache-2.0"
    if "attribution-noncommercial-sharealike 4.0" in lower or "cc by-nc-sa 4.0" in lower:
        return "CC BY-NC-SA 4.0"
    if "attribution-sharealike 4.0" in lower or "cc by-sa 4.0" in lower:
        return "CC BY-SA 4.0"
    if "creative commons" in lower and ("attribution 4.0" in lower or "cc by 4.0" in lower):
        return "CC BY 4.0"
    if "cc0 1.0" in lower or "creative commons zero" in lower:
        return "CC0-1.0"
    if "mit license" in lower or (
        "permission is hereby granted, free of charge" in lower
        and 'the software is provided "as is"' in lower
    ):
        return "MIT"
    if "isc license" in lower:
        return "ISC"
    if "redistribution and use in source and binary forms" in lower:
        if "neither the name of" in lower or "3-clause" in lower:
            return "BSD-3-Clause"
        return "BSD-2-Clause"
    if "gnu general public license" in lower:
        if "version 3" in lower:
            return "GPL-3.0"
        if "version 2" in lower:
            return "GPL-2.0"
    return None


def detect_skill_license(skill_dir: pathlib.Path, skill_text: str) -> str:
    """Detect local license evidence inside a single skill directory without guessing."""
    license_files: list[pathlib.Path] = []
    notice_files: list[pathlib.Path] = []
    if skill_dir.is_dir():
        for item in sorted(skill_dir.iterdir(), key=lambda p: p.name.casefold()):
            if not item.is_file():
                continue
            if re.match(r"^(?:licen[cs]e|copying)(?:\.[^.]+)?$", item.name, re.IGNORECASE):
                license_files.append(item)
            elif re.match(r"^notice(?:\.[^.]+)?$", item.name, re.IGNORECASE):
                notice_files.append(item)

    if license_files:
        primary = license_files[0]
        raw_text = primary.read_text(encoding="utf-8-sig", errors="replace")
        label = classify_license_text(raw_text)
        proof_files = [f"`{p.name}`" for p in [*license_files, *notice_files]]
        proof = ", ".join(proof_files)
        if label:
            return f"{label} ({proof})"
        return f"see {proof}"

    fm_license = extract_frontmatter_license(skill_text)
    if fm_license:
        return f"{fm_license} (`SKILL.md` frontmatter)"
    return "not yet checked"


def load_lock_skills(lock_path: pathlib.Path | None) -> dict[str, dict]:
    if lock_path is None or not lock_path.exists():
        return {}
    try:
        data = json.loads(lock_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Failed to read lockfile {lock_path}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("skills", {}), dict):
        raise ValueError(f"Invalid lockfile structure in {lock_path}")
    return {str(k): v for k, v in data.get("skills", {}).items() if isinstance(v, dict)}


def classify_lock_entry(skill_name: str, entry: dict | None) -> dict[str, str]:
    """Classify a skill against skills-lock.json without exposing local filesystem paths."""
    if entry is None:
        return {"category": "untracked", "source_key": "", "source_display": "", "commit": "—"}

    source_type = str(entry.get("sourceType", "")).strip().casefold()
    raw_source = str(entry.get("source", "")).strip()
    is_local = (
        source_type == "local"
        or raw_source.casefold().startswith("local:")
        or bool(LOCAL_PATH_RE.match(raw_source))
    )
    if is_local:
        if raw_source.casefold().startswith("local:") and "/" not in raw_source and "\\" not in raw_source:
            safe_marker = raw_source.replace("|", "\\|")
        else:
            safe_marker = f"local:{skill_name}"
        return {
            "category": "local",
            "source_key": safe_marker.casefold(),
            "source_display": f"`{safe_marker}`",
            "commit": "—",
        }

    if source_type == "github" and GITHUB_SLUG_RE.fullmatch(raw_source):
        source_display = f"[`{raw_source}`](https://github.com/{raw_source})"
    elif raw_source:
        safe_source = raw_source.replace("|", "\\|")
        source_display = f"`{safe_source}`"
    else:
        source_display = "—"

    raw_commit = str(entry.get("commit", "")).strip()
    commit_display = f"`{raw_commit[:7]}`" if raw_commit else "—"
    return {
        "category": "external",
        "source_key": raw_source.casefold(),
        "source_display": source_display,
        "commit": commit_display,
    }


def summarize_source_licenses(licenses: list[str]) -> str:
    unique = sorted(set(licenses), key=lambda x: (x == "not yet checked", x.casefold()))
    return "; ".join(unique) if unique else "not yet checked"


def render_credits_section(
    records: list[dict],
    skills_dir: pathlib.Path,
    lock_path: pathlib.Path | None,
) -> str:
    """Render deterministic auto-generated inventory and attribution sections for docs/CREDITS.md."""
    lock_skills = load_lock_skills(lock_path)
    external_items: list[dict[str, str]] = []
    local_items: list[dict[str, str]] = []
    untracked_items: list[dict[str, str]] = []
    active_names: set[str] = set()

    for rec in sorted(records, key=lambda r: r["name"].casefold()):
        name = rec["name"]
        active_names.add(name)
        skill_dir = skills_dir / rec["folder"]
        skill_md = skill_dir / "SKILL.md"
        skill_text = skill_md.read_text(encoding="utf-8-sig", errors="replace") if skill_md.exists() else ""
        lic = detect_skill_license(skill_dir, skill_text)
        info = classify_lock_entry(name, lock_skills.get(name))
        item = {"name": name, "license": lic, **info}
        if info["category"] == "external":
            external_items.append(item)
        elif info["category"] == "local":
            local_items.append(item)
        else:
            untracked_items.append(item)

    orphan_lock_names = sorted(
        (name for name in lock_skills if name not in active_names),
        key=lambda n: n.casefold(),
    )

    by_source: dict[str, dict] = {}
    for item in external_items:
        bucket = by_source.setdefault(
            item["source_key"],
            {"display": item["source_display"], "skills": [], "licenses": []},
        )
        bucket["skills"].append(item["name"])
        bucket["licenses"].append(item["license"])

    sorted_sources = sorted(by_source.items(), key=lambda kv: kv[0])

    lines = [
        "## Inventory Summary",
        "",
        f"- **Total top-level skills (`skills/<name>/SKILL.md`):** {len(records)}",
        f"- **Skills from external sources (`skills-lock.json`):** {len(external_items)} (from {len(sorted_sources)} unique sources)",
        f"- **Skills marked local (`skills-lock.json`):** {len(local_items)}",
        f"- **Skills without a `skills-lock.json` entry:** {len(untracked_items)}",
        "",
        f"## External Sources Summary (`skills-lock.json` — {len(external_items)} Skills)",
        "",
    ]

    if sorted_sources:
        lines.extend([
            "| Source | Count | License | Skills |",
            "| :--- | :---: | :--- | :--- |",
        ])
        for _, group in sorted_sources:
            skill_list = ", ".join(f"`{n}`" for n in sorted(group["skills"], key=lambda s: s.casefold()))
            lic_summary = summarize_source_licenses(group["licenses"])
            lines.append(f"| {group['display']} | {len(group['skills'])} | {lic_summary} | {skill_list} |")
    else:
        lines.append("_No external-source skills recorded in `skills-lock.json`._")

    lines.extend([
        "",
        f"## Local Entries in `skills-lock.json` ({len(local_items)} Skills)",
        "",
    ])
    if local_items:
        lines.extend([
            "| Skill | Source Marker | License |",
            "| :--- | :--- | :--- |",
        ])
        for item in local_items:
            lines.append(f"| `{item['name']}` | {item['source_display']} | {item['license']} |")
    else:
        lines.append("_No local entries recorded in `skills-lock.json`._")

    lines.extend([
        "",
        f"## Skills Without a `skills-lock.json` Entry ({len(untracked_items)} Skills)",
        "",
        "These skills live at top level under `skills/` without a `skills-lock.json` entry. Absence of a lockfile entry does not imply upstream origin or license terms.",
        "",
    ])
    if untracked_items:
        lines.extend([
            "| Skill | License |",
            "| :--- | :--- |",
        ])
        for item in untracked_items:
            lines.append(f"| `{item['name']}` | {item['license']} |")
    else:
        lines.append("_Every skill in `skills/` is tracked in `skills-lock.json`._")

    lines.extend([
        "",
        f"## Full External Skills List (`skills-lock.json` — {len(external_items)} Skills)",
        "",
    ])
    if external_items:
        lines.extend([
            "| Skill | Source | Commit | License |",
            "| :--- | :--- | :--- | :--- |",
        ])
        for item in external_items:
            lines.append(
                f"| `{item['name']}` | {item['source_display']} | {item['commit']} | {item['license']} |"
            )
    else:
        lines.append("_No external entries to display._")

    if orphan_lock_names:
        lines.extend([
            "",
            f"## `skills-lock.json` Entries Without a Directory in `skills/` ({len(orphan_lock_names)} Entries)",
            "",
            "| Lockfile Name | Source Marker |",
            "| :--- | :--- |",
        ])
        for orphan in orphan_lock_names:
            info = classify_lock_entry(orphan, lock_skills.get(orphan))
            lines.append(f"| `{orphan}` | {info['source_display']} |")

    return "\n".join(lines)


def merge_credits_document(existing_text: str | None, generated_section: str) -> str:
    """Replace only the marker-bounded auto-generated block inside CREDITS.md."""
    body = generated_section.replace("\r\n", "\n").strip("\n")
    if existing_text is None:
        return (
            "# Credits & Licenses\n\n"
            "This wrapper repository is licensed under the **MIT License** (see [LICENSE](../LICENSE)). "
            "The wrapper license does **not** automatically apply to third-party skills inside `skills/`.\n\n"
            f"{CREDITS_START_MARKER}\n"
            f"{body}\n"
            f"{CREDITS_END_MARKER}\n"
        )

    normalized = existing_text.replace("\r\n", "\n")
    start_matches = list(re.finditer(rf"^{re.escape(CREDITS_START_MARKER)}[ \t]*$", normalized, re.MULTILINE))
    end_matches = list(re.finditer(rf"^{re.escape(CREDITS_END_MARKER)}[ \t]*$", normalized, re.MULTILINE))
    if len(start_matches) != 1 or len(end_matches) != 1:
        raise ValueError(
            f"CREDITS file must contain exactly one standalone '{CREDITS_START_MARKER}' and one '{CREDITS_END_MARKER}' line"
        )
    start_m = start_matches[0]
    end_m = end_matches[0]
    if start_m.end() > end_m.start():
        raise ValueError("CREDITS auto-generated markers are out of order")

    prefix = normalized[: start_m.end()]
    suffix = normalized[end_m.start() :]
    return f"{prefix}\n{body}\n{suffix}"


def hash_directory(folder: pathlib.Path) -> str:
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        if not p.is_file():
            continue
        rel_path = p.relative_to(folder)
        if is_ignored_rel(rel_path):
            continue
        rel = rel_path.as_posix()
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def is_url(source: str) -> bool:
    parsed = urlparse(source)
    return parsed.scheme in ("http", "https") or source.startswith("git@")


def parse_github_url(url: str) -> tuple[str, str | None, str | None]:
    """
    Parse GitHub repo/tree URL into (clone_url, branch_or_None, subpath_or_None).
    Example: https://github.com/owner/repo/tree/main/skills/my-skill
    """
    m = re.match(r"^(https://github\.com/[^/]+/[^/]+?)(?:\.git)?/tree/([^/]+)/(.*)$", url.rstrip("/"))
    if m:
        return f"{m.group(1)}.git", m.group(2), m.group(3).strip("/")
    m_repo = re.match(r"^(https://github\.com/[^/]+/[^/]+?)(?:\.git)?$", url.rstrip("/"))
    if m_repo:
        return f"{m_repo.group(1)}.git", None, None
    return url, None, None


def is_link_or_reparse(path: pathlib.Path) -> bool:
    """Return True if path is a symlink, junction, or Windows reparse point."""
    try:
        if os.path.islink(path) or path.is_symlink():
            return True
        if hasattr(path, "is_junction") and path.is_junction():
            return True
        if os.name == "nt":
            st = os.lstat(path)
            if getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
                return True
    except OSError:
        return False
    return False


def find_symlinks(root_dir: pathlib.Path) -> list[str]:
    """Find symlink/junction files or directories without following links."""
    found: list[str] = []
    if is_link_or_reparse(root_dir):
        found.append(".")
        return found
    for dirpath, dirnames, filenames in os.walk(root_dir, followlinks=False):
        base = pathlib.Path(dirpath)
        keep_dirs: list[str] = []
        for d in sorted(dirnames):
            dp = base / d
            if is_link_or_reparse(dp):
                found.append(dp.relative_to(root_dir).as_posix() + "/")
            else:
                keep_dirs.append(d)
        dirnames[:] = keep_dirs
        for fn in sorted(filenames):
            fp = base / fn
            if is_link_or_reparse(fp):
                found.append(fp.relative_to(root_dir).as_posix())
    return sorted(found)


def list_skill_contents(skill_dir: pathlib.Path) -> tuple[list[str], list[str]]:
    files: list[str] = []
    scripts: list[str] = []
    if is_link_or_reparse(skill_dir):
        return files, scripts
    for dirpath, dirnames, filenames in os.walk(skill_dir, followlinks=False):
        base = pathlib.Path(dirpath)
        dirnames[:] = [
            d for d in sorted(dirnames)
            if not is_ignored_name(d) and not is_link_or_reparse(base / d)
        ]
        for fn in sorted(filenames):
            p = base / fn
            if is_link_or_reparse(p):
                continue
            rel_path = p.relative_to(skill_dir)
            if is_ignored_rel(rel_path):
                continue
            rel = rel_path.as_posix()
            files.append(rel)
            if p.suffix.lower() in SCRIPT_EXTS:
                scripts.append(rel)
    return files, scripts


def update_skills_lock(
    lock_path: pathlib.Path,
    skill_name: str,
    entry: dict,
) -> None:
    if lock_path.exists():
        data = json.loads(lock_path.read_text(encoding="utf-8"))
    else:
        data = {"skills": {}, "version": 1}
    data.setdefault("skills", {})[skill_name] = entry
    # Keep deterministic sorted keys for clean git diffs
    data["skills"] = dict(sorted(data["skills"].items(), key=lambda kv: kv[0].lower()))
    atomic_write(lock_path, (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def atomic_write(path: pathlib.Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent, prefix=".sync-") as folder:
        pending = pathlib.Path(folder) / path.name
        pending.write_bytes(data)
        pending.replace(path)


def cmd_credits(
    skills_dir: pathlib.Path,
    lock_path: pathlib.Path | None,
    credits_path: pathlib.Path,
    check_only: bool,
) -> int:
    records, errors = scan_skills(skills_dir)
    if errors:
        label = "CREDITS CHECK FAILED" if check_only else "CREDITS SYNC FAILED"
        print(f"{label} ({len(errors)} issue(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    try:
        section = render_credits_section(records, skills_dir, lock_path)
    except ValueError as exc:
        print(f"CREDITS ERROR: {exc}", file=sys.stderr)
        return 1

    if check_only:
        if not credits_path.exists():
            print(
                f"CREDITS CHECK FAILED: file missing: {credits_path} "
                "(restore from Git/backup to preserve manual notes, or run: python tools/sync_skills.py credits)",
                file=sys.stderr,
            )
            return 1
        current = credits_path.read_text(encoding="utf-8")
        try:
            expected = merge_credits_document(current, section)
        except ValueError as exc:
            print(f"CREDITS CHECK FAILED: {credits_path}: {exc}", file=sys.stderr)
            return 1
        if current.replace("\r\n", "\n") != expected.replace("\r\n", "\n"):
            print(
                f"CREDITS CHECK FAILED: file is stale: {credits_path} (run: python tools/sync_skills.py credits)",
                file=sys.stderr,
            )
            return 1
        print(f"CREDITS CHECK OK: {len(records)} skills up to date ({credits_path})")
        return 0

    credits_missing_before = not credits_path.exists()
    existing = credits_path.read_text(encoding="utf-8") if not credits_missing_before else None
    try:
        expected = merge_credits_document(existing, section)
    except ValueError as exc:
        print(f"CREDITS SYNC FAILED: {credits_path}: {exc}", file=sys.stderr)
        return 1
    atomic_write(credits_path, expected.encode("utf-8"))
    if credits_missing_before:
        print(
            f"NOTE: Rebuilt missing {credits_path} from current sources; "
            "restore any lost manual notes from Git or backup, then re-run sync.",
            file=sys.stderr,
        )
    print(f"Wrote {credits_path} ({len(records)} skills)")
    return 0


def cmd_sync(
    skills_dir: pathlib.Path,
    index_path: pathlib.Path,
    check_only: bool,
    *,
    lock_path: pathlib.Path | None = None,
    credits_path: pathlib.Path | None = None,
) -> int:
    rebuilding = not check_only and not index_path.exists()
    records, errors = scan_skills(skills_dir, pending_index=index_path.resolve() if rebuilding else None)
    expected = render_index(records)
    expected_credits: str | None = None

    if credits_path is not None:
        try:
            section = render_credits_section(records, skills_dir, lock_path)
            if credits_path.exists():
                current_credits = credits_path.read_text(encoding="utf-8")
                expected_credits = merge_credits_document(current_credits, section)
            elif not check_only:
                expected_credits = merge_credits_document(None, section)
        except ValueError as exc:
            errors.append(f"CREDITS error ({credits_path}): {exc}")

    if check_only:
        errors.extend(find_debug_artifacts(skills_dir))
        repo_root = skills_dir.resolve().parent
        for ig in find_gitignored_skill_assets(repo_root, skills_dir):
            errors.append(
                f"Git-ignored distribution asset linked in SKILL.md: {ig} "
                "(move under assets/sfx/ or add a narrow .gitignore exception)"
            )
        if not index_path.exists():
            errors.append(f"Index file missing: {index_path} (run: python tools/sync_skills.py)")
        else:
            current = index_path.read_text(encoding="utf-8")
            if current.replace("\r\n", "\n") != expected.replace("\r\n", "\n"):
                errors.append(f"Index file is stale: {index_path} (run: python tools/sync_skills.py)")
        if credits_path is not None:
            if not credits_path.exists():
                errors.append(
                    f"CREDITS file missing: {credits_path} "
                    "(restore from Git/backup to preserve manual notes, or run: python tools/sync_skills.py)"
                )
            elif expected_credits is not None:
                current_credits = credits_path.read_text(encoding="utf-8")
                if current_credits.replace("\r\n", "\n") != expected_credits.replace("\r\n", "\n"):
                    errors.append(f"CREDITS file is stale: {credits_path} (run: python tools/sync_skills.py)")
        if errors:
            print(f"SYNC CHECK FAILED ({len(errors)} issue(s)):", file=sys.stderr)
            for err in errors:
                print(f"  - {err}", file=sys.stderr)
            return 1
        extra = f", credits up to date ({credits_path})" if credits_path is not None else ""
        print(f"SYNC CHECK OK: {len(records)} skills validated, index up to date ({index_path}){extra}")
        return 0

    if errors:
        # When an index already exists (e.g. copied from the bundle into a partial
        # -Pack workspace), refresh it from folders that actually exist with readable
        # frontmatter so stale ghost entries never remain, while still exiting 1.
        # Keep bootstrap (rebuilding=True) untouched and never rewrite CREDITS on error.
        if not rebuilding and index_path.exists():
            atomic_write(index_path, expected.encode("utf-8"))
        print(f"SYNC FAILED ({len(errors)} issues):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        if not rebuilding and index_path.exists():
            print(
                f"NOTE: Refreshed {index_path} from {len(records)} readable skill folder(s); "
                "fix the issue(s) above so --check passes.",
                file=sys.stderr,
            )
        return 1

    credits_missing_before = credits_path is not None and not credits_path.exists()
    atomic_write(index_path, expected.encode("utf-8"))
    if credits_path is not None and expected_credits is not None:
        atomic_write(credits_path, expected_credits.encode("utf-8"))
        if credits_missing_before:
            print(
                f"NOTE: Rebuilt missing {credits_path} from current sources; "
                "restore any lost manual notes from Git or backup, then re-run sync.",
                file=sys.stderr,
            )
    if rebuilding:
        return cmd_sync(skills_dir, index_path, check_only=True, lock_path=lock_path, credits_path=credits_path)
    extra = f" and {credits_path}" if credits_path is not None else ""
    print(f"Wrote {index_path}{extra} ({len(records)} skills)")
    return 0


def refresh_packs(generator, root, lock_path):
    """Write changed pack files and restore earlier writes if one fails."""
    _, generated = generator.build_data(root, lock_path)
    originals = {}
    try:
        for rel, content in generated.items():
            path = root / rel
            before = path.read_bytes() if path.exists() else None
            if before is None or before.decode("utf-8").replace("\r\n", "\n") != content:
                originals[path] = before
                atomic_write(path, content.encode("utf-8"))
    except Exception:
        for path, before in originals.items():
            if before is None:
                path.unlink(missing_ok=True)
            else:
                atomic_write(path, before)
        raise


def cmd_add(
    source: str,
    skills_dir: pathlib.Path,
    index_path: pathlib.Path,
    lock_path: pathlib.Path,
    assume_yes: bool = False,
    input_fn=input,
    print_fn=print,
    credits_path: pathlib.Path | None = None,
    pack: str | None = None,
) -> int:
    tmp_dir: pathlib.Path | None = None
    try:
        commit_sha = None
        lock_source = source
        source_type = "local"
        skill_rel_path = "SKILL.md"

        if is_url(source):
            clone_url, branch, subpath = parse_github_url(source)
            tmp_dir = pathlib.Path(tempfile.mkdtemp(prefix="skill-add-"))
            clone_cmd = ["git", "clone", "--depth", "1"]
            if branch:
                clone_cmd.extend(["--branch", branch])
            clone_cmd.extend([clone_url, str(tmp_dir)])
            res = subprocess.run(clone_cmd, capture_output=True, text=True)
            if res.returncode != 0:
                print_fn(f"ERROR: git clone failed: {res.stderr.strip()}")
                return 1
            sha_res = subprocess.run(
                ["git", "-C", str(tmp_dir), "rev-parse", "HEAD"],
                capture_output=True, text=True,
            )
            if sha_res.returncode != 0:
                print_fn(f"ERROR: git rev-parse failed: {sha_res.stderr.strip()}")
                return 1
            commit_sha = sha_res.stdout.strip()
            src_dir = (tmp_dir / subpath) if subpath else tmp_dir
            skill_rel_path = f"{subpath}/SKILL.md" if subpath else "SKILL.md"
            gh_match = re.match(r"^https://github\.com/([^/]+/[^/]+?)(?:\.git)?$", clone_url)
            lock_source = gh_match.group(1) if gh_match else source
            source_type = "github"
        else:
            raw_src = pathlib.Path(source)
            if is_link_or_reparse(raw_src):
                print_fn(f"ERROR: Source path cannot be a symlink or junction: {raw_src}")
                return 1
            src_dir = raw_src.resolve()
            lock_source = None

        skill_md = src_dir / "SKILL.md"
        if not src_dir.is_dir() or not skill_md.exists():
            print_fn(f"ERROR: Source must be a directory containing SKILL.md: {src_dir}")
            return 1
        symlinks = find_symlinks(src_dir)
        if symlinks:
            print_fn(f"ERROR: Refusing to add skill containing symlink(s)/junction(s) in {src_dir}:")
            for sym in symlinks:
                print_fn(f"  - {sym}")
            return 1

        text = skill_md.read_text(encoding="utf-8-sig", errors="replace")
        try:
            fm = parse_frontmatter(text)
        except ValueError as exc:
            print_fn(f"ERROR: Invalid frontmatter in {skill_md}: {exc}")
            return 1

        skill_name = fm["name"]
        desc = fm["description"]
        if not skill_name:
            print_fn("ERROR: Frontmatter 'name' is empty.")
            return 1
        if lock_source is None:
            lock_source = f"local:{skill_name}"
        if not desc or len(desc) > MAX_DESC_LEN:
            print_fn(f"ERROR: Description must be 1..{MAX_DESC_LEN} chars (got {len(desc)}).")
            return 1

        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", skill_name) or skill_name.endswith("."):
            print_fn("ERROR: Expected a single skill folder name.")
            return 1
        resolved_skills_dir = skills_dir.resolve()
        dest_dir = resolved_skills_dir / skill_name
        if src_dir == resolved_skills_dir or src_dir in resolved_skills_dir.parents:
            print_fn("ERROR: Source cannot contain the installation directory.")
            return 1
        if dest_dir.exists():
            print_fn(f"ERROR: Skill '{skill_name}' already exists at {dest_dir}; refusing to overwrite.")
            return 1

        files, scripts = list_skill_contents(src_dir)
        print_fn(f"Skill candidate: {skill_name}")
        print_fn(f"Source: {source}")
        print_fn(f"Description ({len(desc)} chars): {short_desc(desc, 160)}")
        print_fn(f"Files ({len(files)}):")
        for rel in files:
            print_fn(f"  - {rel}")
        if scripts:
            print_fn(f"Scripts detected ({len(scripts)}):")
            for sc in scripts:
                print_fn(f"  ! {sc}")
        else:
            print_fn("Scripts detected: none")

        if not assume_yes:
            reply = input_fn(f"Install skill '{skill_name}' into {dest_dir}? [y/N]: ").strip().lower()
            if reply not in ("y", "yes"):
                print_fn("Aborted by user.")
                return 1

        skills_dir.mkdir(parents=True, exist_ok=True)
        # Stage at the same depth as the final folder so relative links keep
        # their meaning. Hidden staging folders are ignored by scan_skills.
        with tempfile.TemporaryDirectory(dir=skills_dir, prefix=".candidate-") as tmp:
            stage = pathlib.Path(tmp)
            shutil.copytree(src_dir, stage, dirs_exist_ok=True, ignore=make_copy_ignore())
            records, errors = scan_skills(skills_dir)
            if any(r["name"].casefold() == skill_name.casefold() for r in records):
                errors.append(f"Duplicate skill name: {skill_name}")
            for link in find_broken_relative_links(stage / "SKILL.md", text):
                errors.append(f"Broken relative link in {skill_name}/SKILL.md -> {link}")
            repo_root = skills_dir.resolve().parent
            for ig in find_gitignored_skill_assets(repo_root, skills_dir, skill_name, stage):
                errors.append(
                    f"Asset would be ignored by Git: {ig} "
                    "(remove local export, place small SFX in assets/sfx/, or add a narrow .gitignore exception)"
                )
            if errors:
                for error in errors:
                    print_fn(f"ERROR: {error}")
                return 1

            lock_entry = {
                "computedHash": hash_directory(stage),
                "installMode": "copy",
                "skillPath": skill_rel_path,
                "source": lock_source,
                "sourceType": source_type,
            }
            if commit_sha:
                lock_entry["commit"] = commit_sha
            generator = None
            if (repo_root / "tools/build_packs.py").is_file() and (repo_root / "packs/packs.json").is_file():
                if __package__:
                    from . import build_packs as generator
                else:
                    import build_packs as generator
                catalog = repo_root / "external-skills.json"
                if catalog.is_file() and skill_name in json.loads(catalog.read_text(encoding="utf-8-sig"))["skills"]:
                    raise ValueError("Use fetch_external_skill.py with an explicit workspace for optional skills.")
                target_pack = pack or generator.classify_skill(skill_name, lock_source)
                if target_pack not in {p["id"] for p in generator.PACK_DEFS}:
                    raise ValueError(f"Unknown pack: {target_pack}")
                lock_entry["pack"] = target_pack
            elif pack:
                raise ValueError("--pack requires a bundle with tools/build_packs.py and packs/packs.json")
            old_lock = lock_path.read_bytes() if lock_path.exists() else None
            old_index = index_path.read_bytes() if index_path.exists() else None
            old_credits = credits_path.read_bytes() if (credits_path and credits_path.exists()) else None
            if credits_path is not None and old_credits is not None:
                # Validate CREDITS markers before mutating any state on disk.
                merge_credits_document(old_credits.decode("utf-8"), "")
            if dest_dir.exists():
                print_fn(f"ERROR: Skill '{skill_name}' already exists.")
                return 1
            stage.rename(dest_dir)
            lock_attempted = False
            index_attempted = False
            credits_attempted = False
            try:
                records, errors = scan_skills(skills_dir)
                if errors:
                    raise ValueError("\n".join(errors))
                # Nested .gitignore rules only take effect at the final path.
                ignored = find_gitignored_skill_assets(repo_root, skills_dir, skill_name, dest_dir)
                if ignored:
                    raise ValueError("Asset ignored by Git: " + ", ".join(ignored))
                lock_attempted = True
                update_skills_lock(lock_path, skill_name, lock_entry)
                index_attempted = True
                atomic_write(index_path, render_index(records).encode("utf-8"))
                if credits_path is not None:
                    credits_attempted = True
                    existing_credits = old_credits.decode("utf-8") if old_credits is not None else None
                    updated_credits = merge_credits_document(
                        existing_credits,
                        render_credits_section(records, skills_dir, lock_path),
                    )
                    atomic_write(credits_path, updated_credits.encode("utf-8"))
                if generator:
                    refresh_packs(generator, repo_root, lock_path)
            except Exception as orig_exc:
                rollback_errors = []
                try:
                    if dest_dir.exists() and not stage.exists():
                        dest_dir.rename(stage)
                except OSError as exc:
                    rollback_errors.append(f"folder rollback failed: {exc}")
                if lock_attempted:
                    try:
                        if old_lock is None:
                            lock_path.unlink(missing_ok=True)
                        else:
                            atomic_write(lock_path, old_lock)
                    except OSError as exc:
                        rollback_errors.append(f"lock rollback failed: {exc}")
                if index_attempted:
                    try:
                        if old_index is None:
                            index_path.unlink(missing_ok=True)
                        else:
                            atomic_write(index_path, old_index)
                    except OSError as exc:
                        rollback_errors.append(f"index rollback failed: {exc}")
                if credits_attempted and credits_path is not None:
                    try:
                        if old_credits is None:
                            credits_path.unlink(missing_ok=True)
                        else:
                            atomic_write(credits_path, old_credits)
                    except OSError as exc:
                        rollback_errors.append(f"credits rollback failed: {exc}")
                if rollback_errors:
                    print_fn("ERROR: Rollback issues: " + "; ".join(rollback_errors))
                raise orig_exc
        credits_note = f", credits updated: {credits_path}" if credits_path is not None else ""
        print_fn(f"Added skill '{skill_name}' -> {dest_dir} (lock updated: {lock_path}{credits_note})")
        return 0
    except (OSError, ValueError, shutil.Error) as exc:
        print_fn(f"ERROR: {exc}")
        return 1
    finally:
        if tmp_dir and tmp_dir.exists():
            shutil.rmtree(tmp_dir, ignore_errors=True)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Auto-index, validate, and safely add agent skills.")
    parser.add_argument(
        "command",
        nargs="?",
        default="sync",
        help="Optional subcommand: 'sync' (default), 'credits', or 'add'",
    )
    parser.add_argument("source", nargs="?", default=None, help="Folder path or Git URL (for 'add')")
    parser.add_argument("--check", action="store_true", help="Fail if any skill metadata/link, index, or CREDITS is invalid/stale")
    parser.add_argument("--skills-dir", default=None, help="Path to skills/ or .agents/skills/")
    parser.add_argument("--index-path", default=None, help="Override path to skills-index.md")
    parser.add_argument("--lock-file", default=None, help="Override path to skills-lock.json")
    parser.add_argument("--credits-path", default=None, help="Override path to docs/CREDITS.md")
    parser.add_argument("--pack", help="Primary pack ID for a new bundled skill")
    parser.add_argument("--yes", action="store_true", help="Skip interactive confirmation prompt for 'add'")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = pathlib.Path(__file__).resolve().parent.parent
    skills_dir = detect_skills_dir(repo_root, args.skills_dir)
    index_path = detect_index_path(skills_dir, args.index_path)
    lock_base = repo_root.parent if repo_root.name == ".agents" else repo_root
    lock_path = pathlib.Path(args.lock_file).resolve() if args.lock_file else (lock_base / "skills-lock.json")
    credits_path = detect_credits_path(
        repo_root,
        args.credits_path,
        custom_skills_dir=bool(args.skills_dir),
    )

    if args.command == "add":
        if not args.source:
            print("ERROR: 'add' requires <folder-or-url>", file=sys.stderr)
            return 1
        return cmd_add(
            source=args.source,
            skills_dir=skills_dir,
            index_path=index_path,
            lock_path=lock_path,
            assume_yes=args.yes,
            pack=args.pack,
            credits_path=credits_path,
        )
    if args.command == "credits":
        target_credits = (
            pathlib.Path(args.credits_path).resolve()
            if args.credits_path
            else (repo_root / "docs" / "CREDITS.md").resolve()
        )
        return cmd_credits(
            skills_dir=skills_dir,
            lock_path=lock_path,
            credits_path=target_credits,
            check_only=args.check,
        )
    if args.command != "sync":
        print(f"ERROR: Unknown command '{args.command}'. Use 'sync', 'credits', or 'add'.", file=sys.stderr)
        return 1
    return cmd_sync(
        skills_dir=skills_dir,
        index_path=index_path,
        check_only=args.check,
        lock_path=lock_path,
        credits_path=credits_path,
    )


if __name__ == "__main__":
    sys.exit(main())
