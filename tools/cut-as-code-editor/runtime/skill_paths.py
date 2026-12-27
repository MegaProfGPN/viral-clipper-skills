"""Resolve both the standalone plugin and the flat bundle layout."""
from pathlib import Path


def skills_root():
    editor = Path(__file__).resolve().parents[1]
    for root in (editor / "skills", editor.parent.parent / "skills"):
        if (root / "video-understand/scripts/projectlib.py").is_file():
            return root
    raise RuntimeError("Install video-understand next to the other Cut as Code skills.")


def scripts_for(name):
    return skills_root() / name / "scripts"
