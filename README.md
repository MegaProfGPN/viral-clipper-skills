# Viral Clipper Skills

This repository is an AI agent **skill bundle** (for tools like Antigravity) containing 84 skills for producing 9:16 short-form videos for TikTok, Instagram Reels, and YouTube Shorts. It is built for creators, editors, and Windows/PowerShell users who want to cut videos, generate subtitles, add B-roll, and export upload-ready clips with agent assistance.

---

## Prerequisites

Make sure all six tools are installed before you start. Run these commands in PowerShell to verify their versions:

```powershell
git --version
ffmpeg -version | Select-Object -First 1
node --version
python --version
uv --version
(Get-Item "C:\Program Files\Google\Chrome\Application\chrome.exe").VersionInfo.ProductVersion
```

- **Git**: fetches this bundle repository and updates skills.
- **FFmpeg**: cuts video, processes audio, renders outputs, and validates final files.
- **Node.js (≥ 18)**: runs the `render.mjs` renderer.
- **Google Chrome**: used by Playwright to render HTML Canvas pages into video frames.
- **Python (3.10+)**: runs transcription, B-roll, skill sync, and video check scripts.
- **uv**: creates the `.venv` virtual environment and installs Python packages quickly.

---

## Installation

Extract the latest ZIP or use a checkout that includes the [installer](skills/clipper/scripts/install.ps1). Open PowerShell at the bundle root and select an existing project folder. Local installation preserves already-installed skills. To update the launcher and master skill, add `-UpdateCore`. The installer saves backups to `.agents/clipper-backups/` and does not overwrite other sub-skills.

```powershell
$project = Read-Host 'Antigravity project folder'
.\skills\clipper\scripts\install.ps1 -Workspace $project
Set-Location -LiteralPath $project

# 2. Install Node dependencies (for the renderer and optional hand-drawn graphics)
npm init -y; npm install playwright-core roughjs

# 3. Create Python .venv and install required packages
uv venv .venv --python 3.13
uv pip install --python .venv\Scripts\python.exe faster-whisper yt-dlp pysrt numpy pyyaml Pillow
```

> Note: Do not run installation commands without your own approval or without reviewing the repository source. Technical details for every script are documented in [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md).

---

### Updates and Checks

- For projects with an older version, run `.\skills\clipper\scripts\install.ps1 -Workspace $project -UpdateCore` from the bundle root. Review any local changes to the two core skills before updating, and restore custom edits from the backup if needed.
- The installer includes `.agents/tools/sync_skills.py`. Verify with `python .agents/tools/sync_skills.py --check`. If the index is missing or stale, run the command without `--check` to regenerate it, then verify again.
- The Git option takes `-Revision` with a full 40-character published commit SHA. The installer creates a unique temporary directory and stops if Git fails. For unpublished changes, use a local bundle.
- From the repository root, run tests with `npm test`, `npm run test:render`, and `npm run test:integration`. Activate a virtual environment that includes `Pillow` and `PyYAML`. Media tests use Chrome, Node, Playwright, FFmpeg and ffprobe. The installer tests explicitly run powershell.exe (5.1) and pwsh (7). Missing shells are skipped locally. Windows CI requires both, and Python CI covers 3.10 and 3.13.

## Usage

To verify that Antigravity loads the skills, open the project folder and type `/clipper` in chat (or confirm `.agents\skills\viral-video-clipper-suite\SKILL.md` exists). The agent reads the master skill and selects sub-skills from [skills-index.md](./skills/viral-video-clipper-suite/references/skills-index.md).

**Example prompt:**

```text
/clipper
Create one vertical 9:16 clip (30-45 seconds) from https://youtu.be/VIDEO_ID.
Add faster-whisper subtitles, real B-roll where relevant, -14 LUFS audio, and compress it ready for Reels.
```

---

## Workflow

1. **Ingest**: fetch metadata and download the selected segment via `yt-dlp`.
2. **Cut & Crop 9:16**: check framing (`look.py`), trim (`cut.py`), reframe to 1080×1920 (`fit.py --fit crop`), and normalize loudness (`loudness.py -I -14`).
3. **Transcribe**: generate `transcript.json`, `sub_phrases.json`, and `sub_data.js` with `transcribe_clip.py`.
4. **B-Roll**: pick a real thumbnail candidate and build `assets/broll_data.js` with `fetch_broll_thumb.py`.
5. **Mix Audio**: combine speech with music/SFX (`sidechaincompress`) targeting `-14 LUFS`, `-1.0 dBTP`.
6. **Render & Check**: build `page.html` from `templates/subtitled.html`, run `render.mjs --check` and `--stills`, then render MP4.
7. **Export**: compress with `compress_reels.ps1` and verify the final file with `check.py --platform reels`.

The file map and technical details for each script live in [docs/MAP.md](./docs/MAP.md) and [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md).

---

### Exporting from a Workspace

Use the latest template, match `FPS` and `DURATION` to the video, and customize or remove the sample scene. The duration tolerance is one frame. For videos without subtitles, replace `--require-subtitles` with `--no-subs` during both check and export.

```powershell
$suite = '.agents/skills/viral-video-clipper-suite'
node "$suite/scripts/render.mjs" page.html film_master.mp4 --require-subtitles
if ($LASTEXITCODE -ne 0) { throw 'Render failed' }
& "$suite/scripts/compress_reels.ps1" -InputPath film_master.mp4 -OutputPath film_reels.mp4
if ($LASTEXITCODE -ne 0) { throw 'Export or validation failed' }
```

- Direct MP4, MOV and WebM exports always check B-roll coverage and text bounds. --no-subs skips only the subtitle layer. Every requested subtitle phrase must have a valid time range and appear in at least one frame. A final tail of up to one frame is tolerated.
- A refresh creates assets/.broll-failed before the first download and clears it only after success. A cancellation also leaves the marker. Run only one refresh at a time per assets directory. To inspect thumbnails visually before publishing `broll_data.js`, run `fetch_broll_thumb.py` with `--preview` (saves candidate JPEGs to `assets/.broll-preview/` without touching live manifests), review them, then re-run without `--preview`.
- Transcription writes `transcript.json`, `sub_phrases.json`, and `sub_data.js` as one atomic batch guarded by `.subs-failed` and `.subs-recovery-*/previous`. Subtitled renders are blocked while `.subs-failed` exists (`--no-subs` still works).
- If rollback fails, the error lists the files requiring recovery. Close applications holding the files open. Recover from the reported assets/.broll-recovery-*/previous directory and verify both manifests and JPEGs together. Retry the complete batch, or clear the marker manually only after verifying the restored batch.
- Compression converts SDR pixels to BT.709. When color tags are missing, the script warns and uses the single recognized standard or BT.709; pass `-UntaggedColor smpte170m` or `bt470bg` to override. A BT.2020 matrix with missing transfer or primaries is rejected before any fallback. Confirm the source profile and normalize to SDR first. HDR footage needs tone mapping.
- If the validator script is missing, pass `-CheckScript` with the correct path. `-SkipCheck` produces an unchecked output with an explicit warning.

## Adding Skills

Add new skills **inside your clone of this repository** (`viral-clipper-skills`), not directly inside a video project folder:

```powershell
python tools/sync_skills.py add <folder-or-url>
python tools/sync_skills.py --check
git add skills/ skills-lock.json skills/viral-video-clipper-suite/references/skills-index.md
git commit -m "feat: add skill <skill-name>"
git push origin main
```

Confirm both `add` and `--check` succeed before committing. Re-run the installer to copy newly added skills, then regenerate the workspace index. Invalid candidates are rejected without modifying the index or lockfile.

Local media exports (`*.mp4`, `*.wav`, `*.mp3`, etc.) remain gitignored across the repo. Small distributable SFX assets belong under `skills/<skill-name>/assets/sfx/` (`.wav`/`.mp3` are narrowly un-ignored there). `sync_skills.py add` and `--check` reject any skill file that `.gitignore` would silently omit from `git add skills/`. Verify packaged contents from the Git index with `git ls-files skills/<skill-name>/`.

---

## Troubleshooting

1. **`ffmpeg` not recognized**: ensure `ffmpeg.exe` is in `PATH` or reopen PowerShell after installing via WinGet (`Gyan.FFmpeg`).
2. **`playwright-core not found`**: run `npm install playwright-core roughjs` inside the same project folder where `render.mjs` is invoked.
3. **Chrome not found**: install Google Chrome in the default location, or run `npx playwright-core install chromium` once.
4. **PyAV `metadata_errors` during transcription**: always run `transcribe_clip.py` with `.venv\Scripts\python.exe`, which uses an FFmpeg PCM pipe.
5. **`render.mjs --check` fails for empty `window.SUBS` or collision**: run `transcribe_clip.py` first (or pass `--no-subs`), then move overlays clear of `FACE` and the subtitle safe zone.

---

## Credits and License

This wrapper repository is licensed under the **MIT License** (see [LICENSE](./LICENSE)). **77 skills** come from 25 GitHub repositories recorded in [`skills-lock.json`](./skills-lock.json), and **7 skills** live locally in `skills/` without a lockfile entry.

Individual skill licenses are only recorded when a `LICENSE` file exists inside the skill folder; otherwise they are marked **`belum dicek`** (not yet checked). See [docs/CREDITS.md](./docs/CREDITS.md) for the full source and license list.
