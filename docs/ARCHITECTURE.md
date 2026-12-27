# Architecture, Component Map & Data Flow (`viral-clipper-skills`)

This document is the single technical reference for the bundler architecture, core component map, dependencies, repository vs. Antigravity installation paths, validation rules, and backup/recovery mechanisms.

The full list of skills (core and optional) is not duplicated here; its single source of truth is **[skills/viral-video-clipper-suite/references/skills-index.md](../skills/viral-video-clipper-suite/references/skills-index.md)**, generated automatically by `tools/sync_skills.py`. For the 5 optional external clipper engines (`shorts`, `clipsai`, `youtube-shorts-generator`, `openshorts`, `moneyprinterturbo-video`), see **[clipper-engines.md](../skills/viral-video-clipper-suite/references/clipper-engines.md)**. For source attributions and licenses, see **[docs/CREDITS.md](./CREDITS.md)**.

---

## 1. Core Component Map and Dependencies

### 1.1 Core `SUITE` Components (`skills/viral-video-clipper-suite`)

| Stage | Component / Script | Role |
| :--- | :--- | :--- |
| Auto-Registry & Docs | `tools/sync_skills.py` + `tools/build_packs.py` + `.github/workflows/ci.yml` | Scans top-level skill frontmatter (`skills/` or `.agents/skills/`), generates `SUITE/references/skills-index.md`, `packs/` modular catalogs (`packs.json` + per-pack READMEs), and the auto-generated section of `docs/CREDITS.md`, validates `--check`, and safely onboards new skills (`add`). |
| Launcher & Installer | `skills/clipper/SKILL.md` + `skills/clipper/scripts/install.ps1` | Cross-workspace `/clipper` entry point plus local (`-SourceSkills`), modular (`-Pack <id>`), and Git (`-Revision <40-char SHA>`) installer with sub-skill protection, `-Repair`, and `-UpdateCore` backups. |
| Orchestration | `SUITE/SKILL.md` + `SUITE/references/*` | Zero-Scan 9:16 workflow, auto-generated index (`skills-index.md`), visual rules (`anti-ai-slop-playbook.md`), audio/subtitle specs (`audio-subtitle-specs.md`), and optional engines (`clipper-engines.md`). |
| Ingest | `youtube-clipper` (concepts) + `yt-dlp` (CLI) | Fetches metadata, initial captions, and 1080p clip segments (`--download-sections`). |
| Framing, Cut, Crop & Audio QC | `skills/ffmpeg-skill/scripts/` (`look.py`, `cut.py`, `fit.py`, `loudness.py`, `check.py`) | Contact-sheet inspection, precise cutting, 9:16 reframing (`--aspect 9:16 --fit crop`), loudness normalization (`-I -14`), and platform validation (`--platform reels`). |
| Transcript & Subtitles | `SUITE/scripts/transcribe_clip.py` | Local word-level transcription via `faster-whisper` + FFmpeg PCM pipe -> atomic `transcript.json`, `sub_phrases.json`, and `sub_data.js` (`window.SUBS`). |
| Authentic B-Roll | `SUITE/scripts/fetch_broll_thumb.py` + `find-broll` | Lists candidates (title/channel/URL), preview mode (`--preview`), downloads real thumbnails (`> 15000` bytes, Pillow-decoded), and writes `assets/broll_meta.json` + `assets/broll_data.js`. |
| Template & Render | `SUITE/templates/subtitled.html` + `SUITE/scripts/render.mjs` | 9:16 Canvas 2D template (`sub_data.js`, `broll_data.js`, `cover` `tone: 'light' \| 'dark'`) and local Playwright renderer with subtitles drawn on every frame plus preflight QC (`--check`, `--stills`, `--sheet`). |
| Compression & Export | `SUITE/scripts/compress_reels.ps1` | H.264 High `yuv420p` `bt709` `+faststart` encoding plus required validation via `ffmpeg-skill/scripts/check.py --platform reels` (unless `-SkipCheck`). |
| Testing | `SUITE/tests/` (`test_suite_scripts.py`, `test_sync_skills.py`, `test_render.mjs`, `integration.py`) | Python unit tests (`unittest`), Node E2E renderer tests (`node --test`), and offline Windows integration tests (including PS 5.1 & PS 7 installer checks). |

### 1.2 External Dependencies (Windows / PowerShell)

| Dependency | Requirement | Purpose |
| :--- | :--- | :--- |
| **FFmpeg + FFprobe** (e.g., WinGet `Gyan.FFmpeg`) | Required | All video/audio stages, PCM pipe in `transcribe_clip.py`, `render.mjs`, and `compress_reels.ps1`. |
| **Python 3.10+** (`.venv\Scripts\python.exe`) | Required | Runs `transcribe_clip.py`, `fetch_broll_thumb.py`, `tools/sync_skills.py`, `ffmpeg-skill/scripts/*`, and unit/integration tests. |
| Core Python packages (`faster-whisper`, `yt-dlp`, `pysrt`, `numpy`, `Pillow`) | Required (media pipeline) | Local transcription, YouTube ingest, and B-roll image verification/conversion (`Pillow`). |
| Python package `pyyaml` | Recommended / Required in CI | Full YAML frontmatter parsing in `tools/sync_skills.py` (including multiline descriptions). Without `pyyaml`, a stdlib fallback handles simple frontmatter. |
| **uv** | Optional (recommended) | Fast `.venv` creation and Python package installation. |
| **Node.js >= 18** + `playwright-core` (`^1.66.0`) | Required (HTML rendering) | Runs `SUITE/scripts/render.mjs` and `npm run test:render`. |
| **Google Chrome / Chromium** | Required (HTML rendering) | Headless browser used by Playwright to capture Canvas 2D frames. |
| `roughjs` (`^4.6.6`) | Optional | Available in `package.json` for custom hand-drawn Canvas graphics (`templates/subtitled.html` does not load it by default). |
| **Git** | Required (repo / Git install) | Bundle fetch (`install.ps1 -Revision`), `sync_skills.py add <url>`, and ignored-asset checks (`git check-ignore`). |
| **PowerShell 5.1 (`powershell.exe`) / PowerShell 7 (`pwsh`)** | Required (Windows) | Runs `install.ps1` and `compress_reels.ps1`. Windows CI verifies both shells. |

---

## 2. Repository vs. Installed Antigravity Workspace Paths

The repository uses a **hybrid flat + modular packs** layout:
- **`skills/<name>/SKILL.md` stays flat** so Antigravity, `tools/sync_skills.py`, `install.ps1`, relative cross-skill links, and CI all work unchanged.
- **`packs/<pack-id>/README.md` + `packs/packs.json`** group every single skill into **8 navigable domain packs** (`core`, `podcast`, `gaming`, `reaction`, `motion-graphics`, `animation-principles`, `generative-media`, `growth-youtube`), generated and verified by `tools/build_packs.py --check`.

The **Zero-Scan** rule ensures an installed workspace agent only reads `skills/clipper/SKILL.md` -> `skills/viral-video-clipper-suite/SKILL.md` -> `references/skills-index.md`, then loads 1–3 relevant sub-skills. Installed workspaces do **not** depend on the repository's `docs/` folder or `packs/` folder after installation, and do **not** require `docs/CREDITS.md` or the repository `skills-lock.json`.

| Role | Repository Checkout (`viral-clipper-skills`) | Installed Antigravity Workspace (after `install.ps1`) |
| :--- | :--- | :--- |
| Skill directories | `skills/<name>/SKILL.md` | `.agents/skills/<name>/SKILL.md` |
| Master skill | `skills/viral-video-clipper-suite/SKILL.md` | `.agents/skills/viral-video-clipper-suite/SKILL.md` |
| Auto-generated index | `skills/viral-video-clipper-suite/references/skills-index.md` | `.agents/skills/viral-video-clipper-suite/references/skills-index.md` |
| Sync tool | `tools/sync_skills.py` | `.agents/tools/sync_skills.py` |
| Default lockfile | `<repo-root>/skills-lock.json` | `<workspace-root>/skills-lock.json` (created only on `add`) |
| `docs/CREDITS.md` | Updated and validated automatically by `tools/sync_skills.py` | Not used and not required |
| `-UpdateCore` backups | N/A (bundle source) | `.agents/clipper-backups/<guid>/` |

---

## 3. End-to-End Data Pipeline

```text
YouTube / Local
  |  (yt-dlp --download-sections)
  v
raw_clip.mp4
  |  (ffmpeg-skill: look.py -> cut.py -> fit.py --aspect 9:16 --fit crop -> loudness.py -I -14 -> 30fps)
  v
talk_30fps.mp4 ------------------------+--------------------------+
  |                                    |                          |
  | (SUITE/scripts/transcribe_clip.py) | (fetch_broll_thumb.py)   | (ffmpeg sidechaincompress
  v                                    v                          |  + bgm.wav + sfx.wav)
transcript.json                  assets/<key>.jpg                 v
sub_phrases.json                 assets/broll_meta.json [MANUAL] talk_mixed.mp4
sub_data.js (window.SUBS)        assets/broll_data.js             |
  |                                    |                          |
  +------------------+-----------------+--------------------------+
                     v
        page.html (from SUITE/templates/subtitled.html)
                     |  (SUITE/scripts/render.mjs --check -> --stills -> render)
                     v
             film_master.mp4
                     |  (SUITE/scripts/compress_reels.ps1)
                     v
             film_reels.mp4 --> ffmpeg-skill/scripts/check.py --platform reels
```

---

## 4. Script Details, Validation, Backups & Recovery

### 4.1 `tools/sync_skills.py` (Index, Validation, Credits & Onboarding)
- **Skill discovery**: Scans only top-level `<skills-dir>/<name>/SKILL.md` directories (nested `SKILL.md` files are ignored), supports UTF-8 BOM, and uses `PyYAML` when available with a stdlib fallback supporting single-line, multiline quoted, and folded/literal block frontmatter values so both parser paths produce identical index and credits outputs.
- **Bundle vs. `.agents/` detection**: Repository bundle checkouts are detected structurally from the tool's location (`tools/sync_skills.py` next to `skills/` and repo metadata, not `.agents/`), without depending on `docs/CREDITS.md` or `.git` existing. Installed `.agents/` workspaces and custom `--skills-dir` invocations never require or modify repository `docs/CREDITS.md` unless `--credits-path` is passed explicitly.
- **Commands**:
  - `python tools/sync_skills.py [--skills-dir PATH] [--index-path PATH] [--lock-file PATH] [--credits-path PATH]`: Regenerates `skills-index.md` (and the auto-generated block of `docs/CREDITS.md` in bundle repository checkouts). During initial index bootstrap, only the link to the generated index itself is deferred while all other relative links are still validated. If `docs/CREDITS.md` is missing, sync rebuilds it from current sources and notifies the user to restore any lost manual notes from Git or backup first.
  - `python tools/sync_skills.py --check [...]`: Fails without modifying files if there is a folder-vs-frontmatter `name` mismatch, duplicate name, empty or `> 1024`-char description, broken relative link in `SKILL.md`, debug/secret artifact (case-insensitive `.env*` except `.env.example`/`.sample`/`.template`, `.log`, `.tmp`, `.bak`, `.pytest_cache`, etc.), distribution asset hidden by `.gitignore`, missing/stale index, or missing/stale/malformed `docs/CREDITS.md` (in bundle repo checkouts).
  - `python tools/sync_skills.py credits [--check] [--credits-path PATH]`: Regenerates or checks only the marker-bounded auto-generated block (`<!-- AUTO-GENERATED:CREDITS:START -->` ... `<!-- AUTO-GENERATED:CREDITS:END -->`) in `docs/CREDITS.md` from actual `skills/`, `skills-lock.json`, and local license evidence without overwriting manual notes outside the markers. If `docs/CREDITS.md` is deleted in a real checkout, restore it from Git (`git checkout -- docs/CREDITS.md`) or backup first to keep manual attributions before regenerating.
  - `python tools/sync_skills.py add <folder-or-url> [--yes]`: Lists files and scripts, prompts for confirmation, strips debug/cache/secret artifacts, refuses overwrites, validates relative links and `.gitignore`, copies into `skills/<name>/`, updates `skills-lock.json` (recording local sources as `local:<name>` with no absolute paths), updates `skills-index.md`, and updates `docs/CREDITS.md` (in bundle repo checkouts).
- **Recovery (`add` rollback)**: All writes (`skills/<name>/`, `skills-lock.json`, `skills-index.md`, and `docs/CREDITS.md` when active) run transactionally; any validation or write failure restores the candidate folder, lockfile, index, and credits file to their previous state (including removing a newly created `CREDITS.md` if none existed beforehand).

### 4.2 `skills/clipper/scripts/install.ps1` (Install, Backups & Recovery)
- **Parameters**: `-Workspace` (defaults to current working directory), `-SourceSkills` (`Local` set, defaults to `..\..` relative to the script), `-Revision <40-char SHA>` (`Git` set), `-Pack` (`all` [default] or any of the 8 pack IDs in `packs/packs.json`), `-Repair`, `-Yes`, and `-UpdateCore`.
- **Safety & cleanup**: Git mode creates a unique temporary directory under system temp and removes it in a `finally` block (safe for 8.3 paths on PS 5.1; never deletes user-supplied paths). `Copy-CleanSkillTree` strips personal `.env*`, logs, caches, and vendor folders while preserving `.env.example`/`.sample`/`.template`.
- **Adding skills vs. `-UpdateCore` backup**: Default installs copy only missing skill directories and preserve all existing skills (including `viral-video-clipper-suite` and its existing `references/skills-index.md`). When adding newly bundled skills to an existing workspace, `-UpdateCore` is **not** required: run `install.ps1 -Workspace <project>`, then run `python .agents/tools/sync_skills.py` followed by `python .agents/tools/sync_skills.py --check` inside `<project>`. Use `-UpdateCore` only when intentionally updating the two core skills (`clipper`, `viral-video-clipper-suite`) and `.agents/tools/sync_skills.py` (when its hash differs); previous copies are backed up to `.agents/clipper-backups/<guid>/` while personal configs such as destination `.env` files are preserved. Restore custom edits from the backup folder and verify with `python .agents/tools/sync_skills.py --check`.

### 4.3 `SUITE/scripts/transcribe_clip.py`
- **Options**: `input_video output_dir [language] [model_size] [initial_prompt] [--max-gap 0.7] [--tail-pad 0.2]`.
- **Behavior**: Runs `faster-whisper` over an FFmpeg PCM pipe (using `-select_streams V:0` to skip `attached_pic` and avoid Windows PyAV bugs), aligns PCM start to video frame zero, keeps negative numbers separated, compares gaps in milliseconds, merges continuation tokens (`-`, `.`, `,`, `%`, `nya`), and bridges inter-phrase gaps `<= --max-gap` (otherwise ends at `word_end + --tail-pad`).
- **Atomic batch & recovery**: Writes `transcript.json`, `sub_phrases.json`, and `sub_data.js` as one atomic batch guarded by `.subs-failed` (created before starting, removed only on success). On failure or interruption, previous files are restored or preserved in `.subs-recovery-*/previous`; subtitled renders are blocked while `.subs-failed` exists (`--no-subs` remains allowed).

### 4.4 `SUITE/scripts/fetch_broll_thumb.py`
- **Options**: `assets_dir items... [--pick N] [--interactive] [--preview]`.
- **Behavior**: Displays candidates (title, channel, URL), supports `key#idx` selection, sanitizes keys to safe JS identifiers (`BROLL_<KEY>`), and rejects collisions. Pillow verifies and decodes JPEG/PNG/WebP (compositing RGBA/palette alpha onto white before JPEG conversion and re-checking `> 15000` bytes post-conversion). Diagnostics go to `stderr` including on Python 3.10.
- **Preview & recovery**: `--preview` writes candidates to `assets/.broll-preview/` without modifying live manifests (`broll_data.js` / `broll_meta.json`). Live refreshes create `assets/.broll-failed` before the first download and clear it only after success; interruptions (including Ctrl+C) leave the marker in place. If rollback fails on locked files, valid backups remain in `assets/.broll-recovery-*/previous`.

### 4.5 `SUITE/templates/subtitled.html` & `SUITE/scripts/render.mjs`
- **Template**: 9:16 Canvas 2D template optionally loading `sub_data.js` and `assets/broll_data.js`, supporting `tone: 'light' | 'dark'` on `cover` scenes, proportional `safeBottom` auto-lift/shrink, and no default `Rough.js` import.
- **`render.mjs` modes**:
  - `node render.mjs page.html --check [--no-subs]`
  - `node render.mjs page.html <prefix> --stills 5s,12s [--face] [--no-subs]`
  - `node render.mjs page.html <prefix> --sheet N [--from s --to s]`
  - `node render.mjs page.html <film.mp4|b-roll.webm|b-roll.mov> [--no-subs | --require-subtitles]`
- **QC validation**: Draws subtitles (`window.drawSubtitles`) on every frame at `frame / FPS`, rejects `.subs-failed` (unless `--no-subs`) and `assets/.broll-failed`, validates `DURATION` (1-frame tolerance), validates per-phrase and per-word `window.SUBS` timestamps (every phrase must appear in at least one frame), checks short-cover peak opacity, checks subtitle collisions against B-roll text/overlay cards (`cover` permitted), checks `FACE` box clearance, checks frame bounds (including rotated text), and verifies output MP4 `nb_frames`. `--no-subs` disables only the subtitle layer; B-roll and `FACE` checks still run.

### 4.6 `SUITE/scripts/compress_reels.ps1`
- **Parameters**: `-InputPath`, `-OutputPath`, `-Crf` (default `24`), `-MaxRate` (default `3500k`), `-CheckScript`, `-SkipCheck`, `-UntaggedColor` (`bt709` | `smpte170m` | `bt470bg`).
- **Behavior**: Selects video stream `V:0`, rejects Dolby Vision (`dv_profile`/`DOVI`), HDR, and incomplete BT.2020 matrices before applying color assumptions, pads odd dimensions before `colorspace`, converts SDR pixels to `bt709` (`yuv420p`, H.264 High, `+faststart`), and prefers `$env:CLIPPER_PYTHON` then `.venv\Scripts\python.exe` to run `ffmpeg-skill/scripts/check.py --platform reels`. The validator must exist before encoding unless `-SkipCheck` is supplied.

### 4.7 CI & Test Suite
- **`.github/workflows/ci.yml`**: On every push/PR to `main` and `fix/**`, runs `python tools/sync_skills.py --check` and Python `unittest` on Ubuntu (Python 3.10 & 3.13), plus PowerShell 5.1 syntax checks (`install.ps1`, `compress_reels.ps1`), `npm run test:render`, `powershell.exe` + `pwsh` verification, and `npm run test:integration` on Windows.
- **Historical fix log**: Prior audit and bug-fix batches are tracked directly in Git history (`git log`).

---

## 5. Intermediate Files Inventory

| Intermediate File | Producer | Consumer in Repo | Format | Status |
| :--- | :--- | :--- | :--- | :--- |
| `raw_clip.mp4` | `yt-dlp` / local source | `ffmpeg-skill` (`look.py`, `cut.py`, `fit.py`) | MP4 (H.264/VP9 + AAC) | Connected |
| `look` contact sheet (`.png`) | `ffmpeg-skill/scripts/look.py` | Human / AI agent (visual inspection) | PNG | Manual |
| `talk_30fps.mp4` | `ffmpeg-skill` (`fit.py --fit crop`, `loudness.py -I -14`) + 30fps | `transcribe_clip.py`, FFmpeg audio mix | MP4 (1080x1920, 30fps) | Connected |
| `transcript.json` | `SUITE/scripts/transcribe_clip.py` | `SUITE/scripts/render.mjs --check` | JSON (`duration`, `fps`, `engine`, `words[]`) | Connected |
| `sub_phrases.json` | `SUITE/scripts/transcribe_clip.py` | Manual phrase inspection / editing | JSON array `{start, end, words[]}` | Optional (manual) |
| `sub_data.js` | `SUITE/scripts/transcribe_clip.py` | `SUITE/templates/subtitled.html` (`window.SUBS`) | JS (`window.SUBS = [...]`) | **Connected** |
| `.subs-failed`, `.subs-recovery-*/previous` | `SUITE/scripts/transcribe_clip.py` | `SUITE/scripts/render.mjs` (guard & recovery) | Marker / batch backup | Internal (temp) |
| `assets/<key>.jpg` | `SUITE/scripts/fetch_broll_thumb.py` | `fetch_broll_thumb.py` (atomic base64 encode) | JPEG (`> 15000` bytes) | Internal |
| `assets/.broll-preview/` | `SUITE/scripts/fetch_broll_thumb.py --preview` | Visual review before live publish | Candidate JPEGs | Optional (preview) |
| `assets/.broll-failed`, `assets/.broll-recovery-*/previous` | `SUITE/scripts/fetch_broll_thumb.py` | `SUITE/scripts/render.mjs` (guard & recovery) | Marker / batch backup | Internal (temp) |
| `assets/broll_meta.json` | `SUITE/scripts/fetch_broll_thumb.py` | Credit/title/URL/views reference (manual) | JSON dict per `key` | Manual (credits) |
| `assets/broll_data.js` | `SUITE/scripts/fetch_broll_thumb.py` | `SUITE/templates/subtitled.html` (`<script src>`) | JS (`window.BROLL_<KEY> = "data:..."`) | **Connected** |
| `bgm.wav`, `sfx.wav` | `soundtrack` / `openverse-sfx` / local | FFmpeg `sidechaincompress` mix | Stereo WAV | Optional |
| `talk_mixed.mp4` | FFmpeg mix (`audio-subtitle-specs.md`) | `page.html` (`window.VIDEO`) & `SUITE/scripts/render.mjs` | MP4 (1080x1920, AAC) | Connected |
| `page.html` | Built from `SUITE/templates/subtitled.html` | `SUITE/scripts/render.mjs` (Playwright `file://`) | HTML + Canvas 2D | **Connected** |
| `film_master.mp4` | `SUITE/scripts/render.mjs` | `SUITE/scripts/compress_reels.ps1` | MP4 (CRF 18 + audio copy) | Connected |
| `film_reels.mp4` | `SUITE/scripts/compress_reels.ps1` | `ffmpeg-skill/scripts/check.py` (`.venv`) & `look.py` | MP4 (H.264 High, `bt709`, `+faststart`) | Final output |

## Bundle consistency checks

- `tools/build_packs.py` expands the declared dependency graph in a stable order. A missing prerequisite or cycle stops generation. The installer checks all selected pack members before copying any files. It excludes names in `external-skills.json` even when a local copy exists.
- `sync_skills.py add --pack <id>` records the primary pack in `skills-lock.json`. Pack files, CREDITS and the index are updated in the registration transaction. Standalone workspace sync still runs without the pack generator.
- YouTube skills share offline files under `yt-repurposer/support/`. The editor locates script dependencies in either the plugin or bundle layout and loads optional motion graphics support on demand.
- `tools/clipper_mcp.py` is an optional local stdio adapter for diagnostics. The installer and runtime do not depend on an MCP server.
