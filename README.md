# Viral Clipper Skills

This repository is a **modular AI agent skill bundle** (for tools like Antigravity) for producing 9:16 short-form videos for TikTok, Instagram Reels, and YouTube Shorts on Windows/PowerShell — spanning **Podcasts**, **Gaming/Livestream VODs**, **Reaction Videos**, **Motion Graphics**, **Generative Media**, and **YouTube/Viral Growth**.

- **Browse the eight modular packs:** [packs/README.md](./packs/README.md)
- **Complete skill inventory (auto-generated):** [skills-index.md](./skills/viral-video-clipper-suite/references/skills-index.md)
- **Architecture, component map & data flow:** [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md)
- **Sources, attributions & licenses:** [docs/CREDITS.md](./docs/CREDITS.md)

---

## Modular Skill Packs (`packs/`)

Skills stay **flat** under `skills/<name>/SKILL.md` so Antigravity, `tools/sync_skills.py`, `install.ps1`, and relative links work out of the box. Each of the eight packs includes its required companions. The [generated catalog](./packs/README.md) shows current counts.

| Pack | Folder | Best For |
| :--- | :--- | :--- |
| 🎬 **Core Pipeline & Clipper Suite** | [`packs/core/`](./packs/core/README.md) | Launcher, FFmpeg QC, Whisper subtitles, cut-as-code, B-roll, audio/color mastering |
| 🎙️ **Podcast & Multi-Speaker** | [`packs/podcast/`](./packs/podcast/README.md) | Multi-speaker framing, diarization, ASR/transcription, ADR, dubbing, stem cleanup |
| 🎮 **Gaming & Livestream VODs** | [`packs/gaming/`](./packs/gaming/README.md) | Twitch/YouTube/Kick VOD clipping, facecam/gameplay split, chat spikes, OBS replay |
| 😮 **Reaction & Commentary** | [`packs/reaction/`](./packs/reaction/README.md) | Dual-source PiP/split layouts, audio offset sync, laughter peak detection |
| ✨ **Motion Graphics, 3D & Code Video** | [`packs/motion-graphics/`](./packs/motion-graphics/README.md) | HyperFrames, Remotion, Manim, Motion Canvas, Three.js, shaders, titles |
| 🎞️ **Animation Principles & UI Motion** | [`packs/animation-principles/`](./packs/animation-principles/README.md) | Disney's 12 principles, timing, easing, staging, UX/web/framework motion |
| 🤖 **Generative Media & AI Providers** | [`packs/generative-media/`](./packs/generative-media/README.md) | AI video/image/voice/music/SFX/avatar workflows, cinematography, media QA |
| 📈 **Growth, Hooks & YouTube Packaging** | [`packs/growth-youtube/`](./packs/growth-youtube/README.md) | Viral hooks, TikTok/Reels/Shorts scripts, captions/CTAs, YouTube SEO & repurposing |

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

- **Git**: fetches this bundle repository and adds/updates skills.
- **FFmpeg**: cuts video, processes audio, renders outputs, and validates final files.
- **Node.js (≥ 18)**: runs the `render.mjs` renderer.
- **Google Chrome**: used by Playwright to render HTML Canvas pages into video frames.
- **Python (3.10+)**: runs transcription, B-roll, skill sync, and video check scripts.
- **uv**: creates the `.venv` virtual environment and installs Python packages quickly.

---

## Installation

> Note: Do not run installation commands without your own approval or without reviewing the repository source.

### Local Bundle Installation (from Repository Root)

Clone the repository (or extract a bundle archive) that includes [skills/clipper/scripts/install.ps1](./skills/clipper/scripts/install.ps1). Run the installer from the **repository root**, then install Node/Python dependencies inside your **Antigravity project workspace**:

```powershell
# 1. Clone the bundle repository
git clone https://github.com/MegaProfGPN/viral-clipper-skills.git
Set-Location -LiteralPath viral-clipper-skills

# 2. Install all bundled skills into your Antigravity project workspace
$project = Read-Host 'Antigravity project folder'
.\skills\clipper\scripts\install.ps1 -Workspace $project

# Or install only one modular pack (always includes core launcher, suite, ffmpeg-skill & companions)
.\skills\clipper\scripts\install.ps1 -Workspace $project -Pack podcast
.\skills\clipper\scripts\install.ps1 -Workspace $project -Pack gaming
.\skills\clipper\scripts\install.ps1 -Workspace $project -Pack reaction

# 3. Switch to your Antigravity project workspace
Set-Location -LiteralPath $project

# 4. Install Node dependencies (renderer and optional hand-drawn graphics)
npm init -y; npm install playwright-core roughjs

# 5. Create Python .venv and install required packages
uv venv .venv --python 3.13
uv pip install --python .venv\Scripts\python.exe faster-whisper yt-dlp pysrt numpy pyyaml Pillow
```

### Installing the Global `/clipper` Launcher (`~/.gemini/config/skills`)

To enable `/clipper` in any new Antigravity workspace without manually cloning the bundle first, copy only the `clipper` launcher skill into `~/.gemini/config/skills/clipper` from the repository root:

```powershell
$globalClipper = Join-Path $HOME '.gemini\config\skills\clipper'
New-Item -ItemType Directory -Force -Path $globalClipper | Out-Null
Copy-Item -LiteralPath '.\skills\clipper\SKILL.md' -Destination $globalClipper -Force
New-Item -ItemType Directory -Force -Path (Join-Path $globalClipper 'scripts') | Out-Null
Copy-Item -LiteralPath '.\skills\clipper\scripts\install.ps1' -Destination (Join-Path $globalClipper 'scripts') -Force
```

When invoked from that standalone global folder (where `tools/sync_skills.py` is not beside `skills/`), `install.ps1` asks for confirmation, clones branch `main` to a temporary directory, displays the cloned commit SHA, runs the bundle installer into your target project, regenerates the workspace index, and removes the temporary clone.

### Git Installation (Pinned Commit SHA)

To install directly from GitHub into the current workspace (or `-Workspace $project`), supply `-Revision` with a full published 40-character commit SHA:

```powershell
.\skills\clipper\scripts\install.ps1 -Workspace $project -Revision <40-char-commit-sha>
```

The installer creates a unique temporary directory, stops if Git fails, and cleans up after itself. For unpublished local changes, use a local bundle checkout instead.

### Safe Updates (`-UpdateCore`) and Repair (`-Repair`)

Local installation preserves already-installed skills and private `.env` files, and reports any skill with missing files. Every install mode automatically runs `.agents/tools/sync_skills.py` and `--check` at the end (preferring workspace `.venv\Scripts\python.exe`) so user-created skills remain in `skills-index.md`.

- **Repair missing skill files without overwriting edits or `.env`:**
  ```powershell
  .\skills\clipper\scripts\install.ps1 -Workspace $project -Repair
  ```
- **Update only the core launcher (`clipper`), master skill (`viral-video-clipper-suite`), and `.agents/tools/sync_skills.py`:**
  ```powershell
  .\skills\clipper\scripts\install.ps1 -Workspace $project -UpdateCore
  ```
  Before overwriting the core files, the installer saves backups to `.agents/clipper-backups/<guid>/`, leaves all other sub-skills untouched, and re-runs workspace `sync_skills.py` so local user skills stay indexed. Review local edits to the two core skills before updating and restore custom changes from backup if needed.
- If automatic sync warns (for example, Python is not yet installed), run manually from your **Antigravity workspace** (does not require the repository's `docs/` folder or `skills-lock.json`):
  ```powershell
  python .agents/tools/sync_skills.py
  python .agents/tools/sync_skills.py --check
  ```

---

## Usage (`/clipper`)

Open your Antigravity project workspace and type `/clipper` in chat (or verify `.agents\skills\viral-video-clipper-suite\SKILL.md` exists). Following the **Zero-Scan** rule, the agent reads the master skill and selects only the needed sub-skills from [skills-index.md](./skills/viral-video-clipper-suite/references/skills-index.md).

**Example prompt:**

```text
/clipper
Create one vertical 9:16 clip (30-45 seconds) from https://youtu.be/VIDEO_ID.
Add faster-whisper subtitles, real B-roll where relevant, -14 LUFS audio, and compress it ready for Reels.
```

---

## Workflow & Exporting from a Workspace

1. **Ingest**: fetch metadata and download the selected segment via `yt-dlp`.
2. **Cut & Crop 9:16**: check framing (`look.py`), trim (`cut.py`), reframe to 1080×1920 (`fit.py --fit crop`), and normalize loudness (`loudness.py -I -14`).
3. **Transcribe**: generate `transcript.json`, `sub_phrases.json`, and `sub_data.js` with `transcribe_clip.py`.
4. **B-Roll**: pick a real thumbnail candidate and build `assets/broll_data.js` with `fetch_broll_thumb.py`.
5. **Mix Audio**: combine speech with music/SFX (`sidechaincompress`) targeting `-14 LUFS`, `-1.0 dBTP`.
6. **Render & Check**: build `page.html` from `templates/subtitled.html`, run `render.mjs --check` and `--stills`, then render MP4.
7. **Export**: compress with `compress_reels.ps1` and verify the final file with `check.py --platform reels`.

The component map, script flags, intermediate files, and recovery details live in [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md#1-core-component-map-and-dependencies).

Run render and export commands from your **Antigravity project workspace**:

```powershell
$suite = '.agents/skills/viral-video-clipper-suite'
node "$suite/scripts/render.mjs" page.html film_master.mp4 --require-subtitles
if ($LASTEXITCODE -ne 0) { throw 'Render failed' }
& "$suite/scripts/compress_reels.ps1" -InputPath film_master.mp4 -OutputPath film_reels.mp4
if ($LASTEXITCODE -ne 0) { throw 'Export or validation failed' }
```

**Operational rules and safeguards:**

- Match `FPS` and `DURATION` to the video stream (1-frame tolerance) and customize or remove the sample scene in `templates/subtitled.html`. For videos intentionally without subtitles, pass `--no-subs` during both check and export.
- Direct MP4, MOV, and WebM exports always check B-roll coverage and text/FACE bounds; `--no-subs` disables only the subtitle layer. Every requested subtitle phrase (and per-word timing) must be valid and appear in at least one frame (up to 1-frame final tail tolerance).
- A B-roll refresh creates `assets/.broll-failed` before the first download and clears it only after success (cancellations/Ctrl+C leave the marker). Run one refresh at a time per `assets` directory. To inspect thumbnails visually before publishing `broll_data.js`, run `fetch_broll_thumb.py` with `--preview` (writes to `assets/.broll-preview/`), review them, then re-run the same selection without `--preview`. The publisher verifies the preview hash and uses the reviewed JPEG. It resolves older absolute paths against the active asset folder. Missing or damaged retained images stop publication. Retry every key listed in `.broll-failed` together.
- Transcription writes `transcript.json`, `sub_phrases.json`, and `sub_data.js` as one atomic batch guarded by `.subs-failed` and `.subs-recovery-*/previous`. Subtitled renders are blocked while `.subs-failed` exists (`--no-subs` still works).
- If rollback fails, close any application holding the files open, recover from the reported `assets/.broll-recovery-*/previous` (or `.subs-recovery-*/previous`) directory, verify manifests and media together, then retry the full batch or remove the marker only after verification.
- Compression converts SDR pixels to BT.709. When color tags are missing, the script warns and uses the single recognized standard or BT.709; pass `-UntaggedColor smpte170m` or `bt470bg` to override. A BT.2020 matrix with missing transfer or primaries is rejected before any fallback. Confirm the source profile and normalize/tone-map HDR footage to SDR first.
- If the validator script is in a custom location, pass `-CheckScript <path>`. `-SkipCheck` skips validation and emits an explicit `UNCHECKED` warning.

---

## Adding Skills, Synchronization & Testing

All skill registration and repository documentation sync commands run from the **repository root** (`viral-clipper-skills`), not inside a video project workspace:

```powershell
# 1. Pick a primary pack for new sources. Known sources may omit --pack.
python tools/sync_skills.py add <folder-or-url> --pack gaming

# 2. Regenerate index + CREDITS auto-generated sections (or check without modifying files)
python tools/sync_skills.py
python tools/sync_skills.py --check

# Optional: regenerate or check docs/CREDITS.md only
python tools/sync_skills.py credits
python tools/sync_skills.py credits --check
python tools/build_packs.py --check
python -S tools/build_packs.py --check
```

- Include the regenerated `packs/` files in your commit. Confirm `add` and `--check` succeed before committing (`skills/`, `skills-lock.json`, `skills/viral-video-clipper-suite/references/skills-index.md`, and `docs/CREDITS.md`). Invalid candidates or write failures roll back cleanly without modifying existing files. If `docs/CREDITS.md` is ever deleted accidentally, restore it from Git (`git checkout -- docs/CREDITS.md`) or backup first so manual notes are preserved before re-running sync.
- To copy newly added skills into an **existing Antigravity workspace** (without requiring `-UpdateCore`, which is only for updating the core launcher/master skills and `sync_skills.py`), run `install.ps1` from the bundle root, then regenerate and verify the workspace index from the target workspace (default `install.ps1` preserves existing `viral-video-clipper-suite` and its previous `skills-index.md`):

```powershell
# From the bundle repository root, after adding and validating the new skill
$project = Read-Host 'Existing Antigravity workspace'
$project = (Resolve-Path -LiteralPath $project -ErrorAction Stop).ProviderPath
& .\skills\clipper\scripts\install.ps1 -Workspace $project -ErrorAction Stop

# From the target workspace (prefers workspace .venv Python when available)
Push-Location -LiteralPath $project
try {
    $py = if (Test-Path -LiteralPath '.venv\Scripts\python.exe' -PathType Leaf) { '.venv\Scripts\python.exe' } else { 'python' }
    & $py .agents/tools/sync_skills.py
    if ($LASTEXITCODE -ne 0) { throw 'Workspace index regeneration failed' }
    & $py .agents/tools/sync_skills.py --check
    if ($LASTEXITCODE -ne 0) { throw 'Workspace validation failed' }
} finally {
    Pop-Location
}
```

- Local media exports (`*.mp4`, `*.wav`, `*.mp3`, etc.) remain gitignored across the repo. Small distributable SFX assets belong under `skills/<skill-name>/assets/sfx/` (`.wav`/`.mp3` are narrowly un-ignored there). `sync_skills.py add` and `--check` reject any skill file that `.gitignore` would silently omit from `git add skills/`. Verify packaged contents from the Git index with `git ls-files skills/<skill-name>/`.

### Running Tests (from Repository Root)

Activate a Python environment that includes `Pillow` and `PyYAML`, then run:

```powershell
python tools/sync_skills.py --check
python tools/sync_skills.py credits --check
python -S tools/sync_skills.py --check
python tools/build_packs.py --check
npm test
npm run test:render
npm run test:integration
```

Media tests require Chrome, Node, Playwright, FFmpeg, and ffprobe. Installer tests explicitly execute `powershell.exe` (5.1) and `pwsh` (7); missing shells are skipped locally, while Windows CI requires both and Python CI covers 3.10 and 3.13.

---

## Troubleshooting

1. **`ffmpeg` not recognized**: ensure `ffmpeg.exe` is in `PATH` or reopen PowerShell after installing via WinGet (`Gyan.FFmpeg`).
2. **`playwright-core not found`**: run `npm install playwright-core roughjs` inside the same project folder where `render.mjs` is invoked.
3. **Chrome not found**: install Google Chrome in the default location, or run `npx playwright-core install chromium` once.
4. **PyAV `metadata_errors` during transcription**: always run `transcribe_clip.py` with `.venv\Scripts\python.exe`, which uses an FFmpeg PCM pipe.
5. **`render.mjs --check` fails for empty `window.SUBS` or collision**: run `transcribe_clip.py` first (or pass `--no-subs`), then move overlays clear of `FACE` and the subtitle safe zone.

---

## Optional local MCP checks

Run from a trusted development clone with Python 3.10+, Pillow, PyYAML and PowerShell 7. Keep the MCP environment separate from the video project.

```powershell
$repo = (Get-Location).Path
$python = (Get-Command python).Source
$mcp = Join-Path $env:TEMP "clipper-checks-venv"
uv venv $mcp --python 3.13
$bridge = Join-Path $mcp "Scripts/python.exe"
uv pip install --python $bridge "mcp>=1.12,<2"
& $bridge tools/clipper_mcp.py --collect --repo $repo --python $python
```

For an MCP stdio host, use the same executable and absolute script path without `--collect`. The server exposes `revision`, `regression`, `chat_spikes` and `caption_dependency`. These tools execute the clone's scripts in temporary workspaces. Inspect individual test statuses, CLI exit codes and the initial and final revision. The collector can successfully transport evidence of a failed test.

## Optional External Skills (`external-skills.json`)

Third-party skills with copyleft, non-commercial, or missing upstream licenses (`remotion-dev/skills`, `super-video-maker`, `openchatcut`, and `manimgl-best-practices`) are **not bundled** and are **never downloaded automatically** by `install.ps1`. They are cataloged with pinned upstream commits in [external-skills.json](./external-skills.json).

To inspect their terms and optionally download a skill directly from its upstream repository after accepting its terms:

```powershell
# List available external skills and license status
python tools/fetch_external_skill.py --list

# Review upstream terms and download one skill directly from source
python tools/fetch_external_skill.py <skill-name> --skills-dir "$project\.agents\skills"
```

---

## Credits and License

This wrapper repository is licensed under the **MIT License** (see [LICENSE](./LICENSE)). The wrapper license does **not** automatically apply to third-party skills inside `skills/`.

- Every bundled skill folder ships with its local license file (`LICENSE`, `LICENSE.txt`, or `LICENSE.md`, plus `NOTICE.md` where required).
- **`add-sfx`** (`remotion-dev/remotion`) is distributed under the **Remotion License** (`skills/add-sfx/LICENSE.md`): free for individuals and companies within Remotion's free-tier limit (up to 3 employees); larger companies require a Remotion Company License.
- **Offline subtitle font**: `Plus Jakarta Sans` (`500`/`700`/`800`) is bundled under the **SIL Open Font License 1.1** (`skills/viral-video-clipper-suite/assets/fonts/OFL.txt`).
- Live inventory counts, upstream GitHub commits from [`skills-lock.json`](./skills-lock.json), and per-skill license evidence are maintained automatically in [docs/CREDITS.md](./docs/CREDITS.md).
