#!/usr/bin/env python3
"""
Generate and validate modular category packs under packs/.

Keeps skills/<name>/ flat for Antigravity, tools/sync_skills.py, install.ps1,
and relative cross-skill links while providing navigable category folders:
  packs/README.md
  packs/packs.json
  packs/<pack-id>/README.md

Commands:
  python tools/build_packs.py          Regenerate packs/README.md, packs/packs.json, and packs/<id>/README.md
  python tools/build_packs.py --check  Verify packs/ is up to date and covers 100% of skills/
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
LOCK_PATH = REPO_ROOT / "skills-lock.json"

REQUIRED_FOR_PACK_INSTALL = [
    "clipper",
    "viral-video-clipper-suite",
    "ffmpeg-skill",
]

PACK_DEFS = [
    {
        "id": "core",
        "title": "Core Pipeline & Clipper Suite",
        "emoji": "🎬",
        "summary": "Launcher, master Zero-Scan orchestrator, FFmpeg cutting/reframing/QC, faster-whisper subtitles, cut-as-code pipeline, authentic B-roll, audio mixing, color grading, CapCut editing, and optional clipper engines.",
        "recommended_with": ["podcast", "gaming", "reaction"],
    },
    {
        "id": "podcast",
        "title": "Podcast & Multi-Speaker",
        "emoji": "🎙️",
        "summary": "Podcast production, talking-head recuts, active-speaker 9:16 reframing, transcription/ASR providers, stem separation, noise cleanup, ADR/dialogue editing, dubbing, and accessible captions.",
        "recommended_with": ["core", "growth-youtube"],
    },
    {
        "id": "gaming",
        "title": "Gaming & Livestream VODs",
        "emoji": "🎮",
        "summary": "Twitch, YouTube Live, and Kick VOD clipping, facecam/gameplay split layouts, chat replay download & spike detection, OBS replay buffer automation, livestream production, and game trailers/design.",
        "recommended_with": ["core", "reaction"],
    },
    {
        "id": "reaction",
        "title": "Reaction & Commentary",
        "emoji": "😮",
        "summary": "Dual-source reaction compositing (PiP, 50/50 split, 35/65 stacked), audio offset sync, laughter peak detection, performance direction, and video understanding/reference analysis.",
        "recommended_with": ["core", "gaming"],
    },
    {
        "id": "motion-graphics",
        "title": "Motion Graphics, 3D & Code Video",
        "emoji": "✨",
        "summary": "HyperFrames HTML-to-video blocks, Remotion compositions, Manim explainers, Motion Canvas scenes, Three.js/WebGL/GLSL shaders, charts, lower-thirds, kinetic typography, and hand-drawn diagrams.",
        "recommended_with": ["core", "animation-principles"],
    },
    {
        "id": "animation-principles",
        "title": "Animation Principles & UI Motion",
        "emoji": "🎞️",
        "summary": "Structured reference guides for Disney's 12 animation principles across timing, easing, staging, emotion, roles, skill levels, web/CSS/GSAP/Framer Motion, and industry patterns.",
        "recommended_with": ["motion-graphics"],
    },
    {
        "id": "generative-media",
        "title": "Generative Media & AI Providers",
        "emoji": "🤖",
        "summary": "Production workflows and provider guides for AI video, image, voice/TTS, music, SFX, avatars, lip-sync, 3D assets, editing/montage craft, cinematography, and QA/provenance.",
        "recommended_with": ["core", "motion-graphics"],
    },
    {
        "id": "growth-youtube",
        "title": "Growth, Hooks & YouTube Packaging",
        "emoji": "📈",
        "summary": "Viral short-form hooks, TikTok/Reels/Shorts scripts & captions, CTAs, YouTube titles/descriptions/thumbnails, content planning, audience insights, channel optimization, and repurposing.",
        "recommended_with": ["core", "podcast", "gaming", "reaction"],
    },
]

# Explicit primary assignments for curated domain packs
PRIMARY_PODCAST = {
    "clipsai",
    "podcast-production",
    "talking-head-podcast-recut",
    "talking-head-b-roll",
    "dialogue-editing-adr",
    "audiobook-production",
    "assemblyai-transcription",
    "deepgram-speech",
    "amazon-transcribe",
    "elevenlabs-scribe",
    "google-cloud-speech",
    "nvidia-speech-nim",
    "azure-speech",
    "captions-media-accessibility",
    "localization-dubbing-production",
    "elevenlabs-dubbing-voice-conversion",
    "audioshake-stem-separation",
    "nvidia-maxine-audio-effects",
}

PRIMARY_GAMING = {
    "ai-stream-clipper",
    "chat-spike-finder",
    "obs-replay-control",
    "opensource-clipping",
    "twitch-downloader",
    "game-trailer-production",
    "livestream-event-production",
    "game-designer",
    "game-development",
    "gaming-entertainment",
}

PRIMARY_REACTION = {
    "reaction-video-composer",
    "laughter-peak-detector",
    "performance-direction",
    "reference-media-analysis",
    "twelvelabs-video-understanding",
    "precise-video-description",
    "video-description-oversight",
}

PRIMARY_CORE_EXTRA = {
    "clipper",
    "viral-video-clipper-suite",
    "ffmpeg-skill",
    "faster-whisper",
    "cut-video",
    "video-editing",
    "color-grading",
    "color-grading-finishing",
    "find-broll",
    "capcut-edit",
    "add-sfx",
    "openverse-sfx",
    "soundtrack",
    "audio-mixing-mastering",
    "youtube-clipper",
    "shorts",
    "youtube-shorts-generator",
    "openshorts",
    "moneyprinterturbo-video",
    "ffmpeg-media-finishing",
}

# Cross-listed companion skills shown inside a pack's README and installed by install.ps1 -Pack <id>
ALSO_IN = {
    "podcast": [
        "opensource-clipping",
        "laughter-peak-detector",
        "faster-whisper",
        "audio-mixing-mastering",
        "video-add-captions",
        "video-to-shorts",
        "video-add-b-roll",
        "find-broll",
        "cut-video",
        "openverse-sfx",
        "soundtrack",
    ],
    "gaming": [
        "laughter-peak-detector",
        "reaction-video-composer",
        "faster-whisper",
        "youtube-clipper",
        "video-to-shorts",
        "video-add-captions",
        "audio-mixing-mastering",
        "openverse-sfx",
        "soundtrack",
        "shorts",
    ],
    "reaction": [
        "ai-stream-clipper",
        "chat-spike-finder",
        "opensource-clipping",
        "twitch-downloader",
        "obs-replay-control",
        "faster-whisper",
        "video-add-captions",
        "video-to-shorts",
        "audio-mixing-mastering",
        "openverse-sfx",
        "soundtrack",
    ],
    "growth-youtube": [
        "youtube-clipper",
        "video-to-shorts",
        "video-add-captions",
        "shorts",
    ],
}

CORE_SOURCES = {
    "WhiteTowerAI/cut-as-code",
    "Agentchengfeng/chengfeng-videocut-skills",
}
MOTION_SOURCES = {
    "heygen-com/hyperframes",
    "Liamrjohnston/remotion-motion-graphics-skill",
    "charlie947/motion-graphics-skills",
    "iart-ai/motion-skills",
    "iart-ai/webgl-animation-skills",
    "VideoZero/skills",
    "adithya-s-k/manim_skill",
    "ferndesk/no-slop-motion",
    "nexu-io/open-design",
}
GROWTH_SOURCES = {
    "sergebulaev/youtube-skills",
    "vyralcontent/content-skills",
    "kostja94/marketing-skills",
}

NATIVE_UPSTREAM = {
    "ai-stream-clipper": ("arcticloud/ai-stream-clipper", "5d800b27699e162b831dd89fedc24a112c37bad6", "MIT"),
    "chat-spike-finder": ("xenova/chat-downloader", "94ed3fe9dd2af8f193ea5b25adc7509a8cbb0e63", "MIT"),
    "clipsai": ("ClipsAI/clipsai", "", "MIT"),
    "laughter-peak-detector": ("jrgillick/laughter-detection", "5d5e0327916959d832d95ffbef5f484efc93d799", "MIT"),
    "obs-replay-control": ("Elektordi/obs-websocket-py", "5099bbd6930d204000cbb12e7e290e087d138206", "MIT"),
    "opensource-clipping": ("NaufalRizqullah/opensource-clipping", "d85b7f3bea39e1b24f3003a4f7d4f950bda011d8", "MIT"),
    "reaction-video-composer": ("Zulko/moviepy", "211e4b15f6ce4f34a6a9efbfff40590e43a68f77", "MIT"),
    "twitch-downloader": ("lay295/TwitchDownloader", "1c89b320fdc5abf7d5089ae74121aa2538592560", "MIT"),
    "clipper": ("MegaProfGPN/viral-clipper-skills", "", "MIT"),
    "remotion-capcut-clean": ("MegaProfGPN/viral-clipper-skills", "", "MIT"),
    "viral-video-clipper-suite": ("MegaProfGPN/viral-clipper-skills", "", "MIT"),
}


def detect_license(skill_dir: pathlib.Path) -> str:
    for fname in ("LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE"):
        p = skill_dir / fname
        if p.is_file():
            txt = p.read_text(encoding="utf-8", errors="ignore")
            low = txt.lower()
            if "remotion license" in low:
                return "Remotion License"
            if "apache license" in low:
                return "Apache-2.0"
            if "mit license" in low or "permission is hereby granted, free of charge" in low:
                return "MIT"
    return "Unknown"


def extract_description(skill_md: pathlib.Path) -> str:
    if __package__:
        from .sync_skills import parse_frontmatter
    else:
        from sync_skills import parse_frontmatter
    data = parse_frontmatter(skill_md.read_text(encoding="utf-8-sig"))
    return " ".join(data["description"].split())


REQUIRES = {
    "video-add-captions": ["video-understand"],
    "video-to-shorts": ["video-understand"],
    "video-add-b-roll": ["video-understand"],
}


def with_dependencies(names, available):
    ordered = dict.fromkeys(names)
    done = set()

    def visit(name, trail):
        if name in trail:
            raise ValueError("Cyclic skill dependency: " + " -> ".join((*trail, name)))
        if name not in available:
            raise ValueError(f"Missing pack dependency: {name}")
        if name in done:
            return
        ordered[name] = None
        for requirement in REQUIRES.get(name, ()):
            visit(requirement, (*trail, name))
        done.add(name)

    for name in names:
        visit(name, ())
    return list(ordered)


def short_desc(text: str, limit: int = 120) -> str:
    text = text.replace("|", "\\|").strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def classify_skill(name: str, source: str) -> str:
    if name in PRIMARY_PODCAST:
        return "podcast"
    if name in PRIMARY_GAMING:
        return "gaming"
    if name in PRIMARY_REACTION:
        return "reaction"
    if name in PRIMARY_CORE_EXTRA or source in CORE_SOURCES:
        return "core"
    if source in GROWTH_SOURCES:
        return "growth-youtube"
    if name == "remotion-capcut-clean" or source in MOTION_SOURCES:
        return "motion-graphics"
    if source == "dylantarre/animation-principles":
        return "animation-principles"
    if source == "calesthio/generative-media-skills":
        return "generative-media"
    raise ValueError(f"Unclassified skill: {name} (source={source}). Specify --pack <id> on add.")


def build_data(root=REPO_ROOT, lock_path=LOCK_PATH) -> tuple[dict, dict[str, str]]:
    lock = json.loads(lock_path.read_text(encoding="utf-8"))["skills"]
    catalog = root / "external-skills.json"
    external = json.loads(catalog.read_text(encoding="utf-8-sig"))["skills"] if catalog.exists() else {}
    skill_dirs = sorted(
        (p for p in (root / "skills").iterdir() if p.name not in external and p.is_dir() and (p / "SKILL.md").is_file()),
        key=lambda p: p.name.lower(),
    )

    skills_meta = {}
    pack_members: dict[str, list[str]] = {pd["id"]: [] for pd in PACK_DEFS}

    for sdir in skill_dirs:
        name = sdir.name
        lock_entry = lock.get(name, {})
        source = lock_entry.get("source") or NATIVE_UPSTREAM.get(name, ("MegaProfGPN/viral-clipper-skills", "", "MIT"))[0]
        commit = lock_entry.get("commit") or NATIVE_UPSTREAM.get(name, ("", "", "MIT"))[1]
        lic = detect_license(sdir)
        desc = extract_description(sdir / "SKILL.md")
        primary = lock_entry.get("pack") or classify_skill(name, source)
        if primary not in pack_members:
            raise ValueError(f"Unknown pack {primary!r} for {name}")
        pack_members[primary].append(name)
        skills_meta[name] = {
            "source": source,
            "commit": commit[:7] if commit else "",
            "license": lic,
            "primary_pack": primary,
            "description": desc,
        }

    # Validate ALSO_IN references exist
    for pid, companions in ALSO_IN.items():
        for cname in companions:
            if cname not in skills_meta:
                raise ValueError(f"ALSO_IN[{pid}] references unknown skill: {cname}")

    packs_manifest = {
        "version": 1,
        "layout": "flat-skills-with-modular-packs",
        "total_skills": len(skills_meta),
        "required_for_pack_install": REQUIRED_FOR_PACK_INSTALL,
        "packs": {},
    }
    for pd in PACK_DEFS:
        pid = pd["id"]
        primary = sorted(pack_members[pid], key=str.lower)
        companions = [c for c in ALSO_IN.get(pid, []) if c not in primary]
        selected = REQUIRED_FOR_PACK_INSTALL + primary + companions
        install_skills = with_dependencies(selected, skills_meta)
        companions.extend(n for n in install_skills if n not in selected)
        packs_manifest["packs"][pid] = {
            "title": pd["title"],
            "emoji": pd["emoji"],
            "summary": pd["summary"],
            "primary_count": len(primary),
            "companion_count": len(companions),
            "primary_skills": primary,
            "companion_skills": companions,
            "install_skills": install_skills,
            "recommended_with": pd["recommended_with"],
        }

    # Generate file contents map (relative to REPO_ROOT)
    files: dict[str, str] = {}
    files["packs/packs.json"] = json.dumps(packs_manifest, indent=2, ensure_ascii=False) + "\n"

    # Root packs/README.md
    root_lines = [
        "# Modular Skill Packs (`packs/`)",
        "",
        "This repository keeps **`skills/<name>/SKILL.md` flat** so Antigravity, `tools/sync_skills.py`, `install.ps1`, relative cross-skill links, and CI all continue working without breakage.",
        "",
        f"At the same time, every single skill (**{len(skills_meta)} total**) is organized into **8 browsable modular packs** below. Click any pack folder to view its curated skills, upstream repos, licenses, and companion skills — or install just one pack with `install.ps1 -Pack <name>`.",
        "",
        "## Pack Overview",
        "",
        "| Pack | Folder | Primary Skills | Companion Skills | Focus |",
        "| :--- | :--- | :---: | :---: | :--- |",
    ]
    for pd in PACK_DEFS:
        pid = pd["id"]
        info = packs_manifest["packs"][pid]
        root_lines.append(
            f"| {pd['emoji']} **{pd['title']}** | [`packs/{pid}/`](./{pid}/README.md) | {info['primary_count']} | {info['companion_count']} | {pd['summary']} |"
        )
    root_lines.extend([
        "",
        f"**Total unique skills across all 8 packs:** `{len(skills_meta)}` (zero unmapped, zero duplicate primary entries).",
        "",
        "## Installing a Single Pack (Windows / PowerShell)",
        "",
        "```powershell",
        f"# Install all {len(skills_meta)} skills (default)",
        ".\\skills\\clipper\\scripts\\install.ps1 -Workspace $project",
        "",
        "# Install only one modular pack (always includes core launcher + suite + ffmpeg-skill + companions)",
        ".\\skills\\clipper\\scripts\\install.ps1 -Workspace $project -Pack podcast",
        ".\\skills\\clipper\\scripts\\install.ps1 -Workspace $project -Pack gaming",
        ".\\skills\\clipper\\scripts\\install.ps1 -Workspace $project -Pack reaction",
        "```",
        "",
        "Available `-Pack` values: `all`, " + ", ".join(f"`{pd['id']}`" for pd in PACK_DEFS) + ".",
        "",
        "## Regenerating & Validating Packs",
        "",
        "```powershell",
        "python tools/build_packs.py",
        "python tools/build_packs.py --check",
        "```",
        "",
        "Source of truth for license evidence and pinned upstream commits: **[docs/CREDITS.md](../docs/CREDITS.md)** and **[skills-lock.json](../skills-lock.json)**.",
        "",
    ])
    files["packs/README.md"] = "\n".join(root_lines)

    # Individual packs/<id>/README.md
    for pd in PACK_DEFS:
        pid = pd["id"]
        info = packs_manifest["packs"][pid]
        lines = [
            f"# {pd['emoji']} {pd['title']} Pack (`packs/{pid}`)",
            "",
            pd["summary"],
            "",
            f"- **Primary skills:** {info['primary_count']}",
            f"- **Companion skills (cross-listed):** {info['companion_count']}",
            f"- **Recommended with:** " + ", ".join(f"[`{r}`](../{r}/README.md)" for r in pd["recommended_with"]),
            f"- **Install this pack only:** `.\\skills\\clipper\\scripts\\install.ps1 -Workspace $project -Pack {pid}`",
            "",
            "---",
            "",
            "## Primary Skills",
            "",
            "| Skill | Upstream Repo | Commit | License | Summary |",
            "| :--- | :--- | :---: | :--- | :--- |",
        ]
        for sname in info["primary_skills"]:
            m = skills_meta[sname]
            src = m["source"]
            src_md = f"[`{src}`](https://github.com/{src})" if "/" in src else f"`{src}`"
            commit_md = f"`{m['commit']}`" if m["commit"] else "—"
            lines.append(
                f"| [`{sname}`](../../skills/{sname}/SKILL.md) | {src_md} | {commit_md} | {m['license']} | {short_desc(m['description'])} |"
            )

        if info["companion_skills"]:
            lines.extend([
                "",
                "## Companion Skills (Cross-Listed from Other Packs)",
                "",
                "These skills live under another primary pack but are automatically included when installing with `-Pack " + pid + "`.",
                "",
                "| Skill | Primary Pack | Upstream Repo | License | Summary |",
                "| :--- | :--- | :--- | :--- | :--- |",
            ])
            for sname in info["companion_skills"]:
                m = skills_meta[sname]
                src = m["source"]
                src_md = f"[`{src}`](https://github.com/{src})" if "/" in src else f"`{src}`"
                pp = m["primary_pack"]
                lines.append(
                    f"| [`{sname}`](../../skills/{sname}/SKILL.md) | [`{pp}`](../{pp}/README.md) | {src_md} | {m['license']} | {short_desc(m['description'])} |"
                )

        lines.extend([
            "",
            "---",
            "",
            "← Back to [All Packs](../README.md) · [Main README](../../README.md) · [Architecture](../../docs/ARCHITECTURE.md) · [Credits & Licenses](../../docs/CREDITS.md)",
            "",
        ])
        files[f"packs/{pid}/README.md"] = "\n".join(lines)

    return packs_manifest, files


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Verify packs/ files are up to date without writing.")
    args = parser.parse_args()

    try:
        manifest, files = build_data()
    except ValueError as exc:
        print(f"PACKS FAILED: {exc}", file=sys.stderr)
        return 1

    if args.check:
        stale = []
        for rel, expected in sorted(files.items()):
            p = REPO_ROOT / rel
            if not p.is_file():
                stale.append(f"MISSING: {rel}")
            elif p.read_text(encoding="utf-8") != expected:
                stale.append(f"STALE: {rel}")
        if stale:
            print("PACKS CHECK FAILED:")
            for item in stale:
                print(f"  - {item}")
            return 1
        print(f"PACKS CHECK OK: {len(manifest['packs'])} packs covering {manifest['total_skills']} skills.")
        return 0

    for rel, content in sorted(files.items()):
        p = REPO_ROOT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8", newline="\n")

    print(f"Generated {len(files)} files across {len(manifest['packs'])} packs ({manifest['total_skills']} unique skills):")
    for pid, info in manifest["packs"].items():
        print(f"  - packs/{pid}: {info['primary_count']} primary + {info['companion_count']} companion")
    return 0


if __name__ == "__main__":
    sys.exit(main())
