---
name: remotion-capcut-clean
description: >-
  Reusable, zero-paywall "CapCut Clean" editing preset for 9:16 React/Remotion
  videos. Provides modular short-line TypeScript components (Poppins pop-in
  bounce subtitles, crisp dark stroke, yellow/red semantic highlights,
  white flash, fade-to-black, lower-third, zoom-whip B-roll cards, and
  monotonic-ramp/overlap timeline validation) with zero hardcoded paths.
---

# Remotion "CapCut Clean" Preset (`remotion-capcut-clean`)

Drop-in, modular, 100% free **CapCut Clean** motion preset for vertical
`1080×1920` (9:16, 30 fps) Remotion videos. Designed for talking-head,
podcast, and educational clips where credibility matters more than heavy
neon/glitch templates.

## Why Use This Preset

- **Zero Pro paywall / watermark:** Free Google Font (`Poppins` Bold &
  ExtraBold, OFL) and deterministic React keyframes replace locked CapCut
  Pro animations, flashes, and zoom-whip transitions.
- **Short-line modular files:** Every template under `templates/` stays
  concise and easy to adapt per clip (`<= 85` chars/line).
- **Bug-guarded timeline & motion math:**
  - `validateCapCutTimeline()` rejects out-of-bounds or overlapping hook,
    lower-third, B-roll, flash, and fade windows before rendering.
  - `safeRamp()` clamps fade-in/fade-out frames so `interpolate()` never
    crashes on short durations (`inputRange` stays strictly ascending).
  - `isLightFrame()` accepts arbitrary `lightRanges` instead of assuming a
    single fixed B-roll slot.
  - Subtitle cue selection prefers the **latest started active cue** when
    cues touch or slightly overlap, avoiding stale words on screen.
  - Optional logo rendering (`logoSrc?: string`) avoids 404 crashes when a
    project has no logo file.

## Files Included

| File | Purpose |
| :--- | :--- |
| `templates/types.ts` | Types, `safeRamp`, `isLightFrame`, `validateCapCutTimeline` |
| `templates/CapCutMotion.tsx` | `WhiteFlash`, `FadeToBlack`, `BrandLogoTop`, `SpeakerLowerThird` |
| `templates/CapCutSubtitles.tsx` | `CapCutSubtitles` (pop-in bounce, stroke, auto light/dark) |
| `templates/CapCutCards.tsx` | `CapCutHookPill`, `PillarsBRoll`, `CompareBRoll`, `CapCutOutroCard` |
| `templates/index.ts` | Barrel export for clean imports |

## Quick Setup in Any Remotion Project

1. Copy `templates/` into `src/capcutClean/` in your Remotion project.
2. *(Optional, recommended)* Download free OFL `Poppins-Bold.ttf` and
   `Poppins-ExtraBold.ttf` into `public/fonts/` and register `@font-face`
   with `font-family: 'PoppinsCapCut'` (falls back cleanly to `sans-serif`).
3. Define a `CapCutTimeline` object matching your `durationInFrames`, then
   call `validateCapCutTimeline(timeline)` before mounting `<Sequence>`s.
4. Keep audio clean: normalize vocal to `-14 LUFS`, `<= -1.0 dBTP` via
   `ffmpeg-skill/scripts/loudness.py`, and layer subtle SFX (`pop` on hook
   and punchlines, `whoosh` on flash and B-roll cuts).
5. Always verify every spoken word against `faster-whisper` output with
   **verbatim coverage** (do not drop short connecting words or repetitions
   like *"Oh, nggak bisa!"*) and inspect QA stills before final export.

## Safe-Zone Defaults (`1080×1920`, 9:16)

| Element | Vertical Band | Rule |
| :--- | :--- | :--- |
| Top logo pill | `paddingTop: 94` | Clears top nav & B-roll headers (`top: 252`) |
| B-roll cards | `top: 252` | Keep content above `y = 1150` (`>240 px` gap to subs) |
| Lower-third | `bottom: 615` | `>95 px` clear above subtitles |
| Subtitles | `bottom: 392` | Hidden during hook pill and outro |
| Hook pill | `bottom: 372` | Clears TikTok/Reels bottom UI |

## Guardrails

- Never embed third-party copyrighted clips or fonts without proper rights.
- Never hardcode machine-specific paths (`C:\...` or `/Users/...`) in
  reusable templates; pass asset paths via `staticFile()`-relative props.
- **Multicam cut-boundary & anti-empty-wall rule:** When reframing 16:9
  multi-camera podcasts to 9:16, detect visual hard cuts on the 30 fps CFR
  stream and classify per continuous shot — **never** absorb or merge a short
  real cutaway (e.g., a 0.5 s reaction shot) into the previous camera's crop
  box, or the mismatched side crop will expose an empty studio wall. Always
  slice with exact integer frame boundaries (`trim=start_frame=A:end_frame=B`),
  align B-roll exits cleanly onto camera cuts, and visually audit `(cut-1, cut,
  cut+1)` stills at every transition before final export.
- Use **micro-shake** (`<= 7 px`, `<= 9` frames) and **white flash**
  (`<= 6` frames) sparingly on 1–2 punchlines per clip to keep high visual
  trust and avoid photosensitive discomfort.
