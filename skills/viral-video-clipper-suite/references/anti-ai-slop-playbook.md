# Anti-AI-Slop Visual & Motion Playbook

Consolidated craft rules from `no-slop-motion`, `motion-doctrine`, `cut-the-curve`, `seam-craft`, `hand-drawn-diagrams`, `find-broll`, `talking-head-b-roll`, `video-motion-graphics`, and `cinematic-camera`.

---

## 1. Killing the "AI-Generated" Look (`no-slop-motion`)

Avoid default AI video clichés:
- **Banned defaults:** neon-on-black glowing cards, generic purple/cyan gradients, identical rounded-rectangle SaaS UI cards floating over the speaker's chest, robotic linear easing, and idle floating/breathing wobble.
- **Human editorial alternatives:**
  - **Archival paper surface (`#F4EFE6`)** with subtle ruled notebook lines and animated low-opacity film/paper grain for full-frame cutaways.
  - **Real authentic artifacts (`find-broll`):** actual YouTube thumbnails, real screenshots, real headlines, and verified metrics — framed like physical printed photos with masking tape corners, gentle tilt (`-1.5°` to `+1.2°`), and slow Ken Burns drift (`1.2–1.8%/s`).
  - **Organic hand-drawn strokes (`Rough.js` + `hand-drawn-diagrams`):** sketchy marker lines, hand-drawn red Sharpie circles around key numbers, cross-hatched (`hachure`) bar charts, and subtle **6 Hz line-boil** (`seed = base + Math.floor(frame / 5)`) while keeping typography rock-steady.
  - **Direct-on-frame overlays:** draw curves and hachure bars directly over a soft dark gradient scrim (`rgba(12,13,17,0.62)`) instead of slapping an opaque white box across the speaker.

---

## 2. Motion Continuity & Easing (`motion-doctrine` & `cut-the-curve`)

- **Mirrored `power4` easing:** fast velocity at entry/exit boundaries (`ease.out = 1 - (1-t)^4`, `ease.in = t^4`), never linear stops.
- **Directional continuity:** pick one dominant flow (leftward or upward reveal) and reserve opposite/Z-axis moves (`inverse-zoom` stamp landing from `1.35× → 1.0×`) exclusively for high-impact payoff beats.
- **No idle wobble:** elements enter with purpose, perform their reveal on the spoken word, hold steadily while read, and exit cleanly.
- **Per-beat visual timing (`talking-head-b-roll`):**
  - *Structure / axes / cards* may lead speech by ~5–6 frames (`VISUAL_LEAD_FRAMES = 6` at 30fps = 200 ms) using `s.now`.
  - *Key facts / numbers / punchlines / reveals* MUST stay gated on `s.audioNow >= wordStart` so answers never spoil early.

---

## 3. Rhythm & Safe-Zone Layout (1080×1920 Vertical 9:16)

- **Rhythm rules:**
  - Open on Speaker (A) so viewers meet the person; close on Speaker (A).
  - Keep pure Speaker (A) stretches ≤ 8 seconds; break them with subtle overlays (B) or full-frame B-roll covers (C).
  - Keep full-frame Covers (C) between 3–8 seconds and never stack two covers back-to-back.
- **Vertical 9:16 Safe Zones:**
  - **Top editorial eyebrow:** `y = 110–185 px` (clean minimal mono label or handwritten margin note).
  - **Speaker `FACE` box:** measure from `look.py` sheet (typically `y = 300–960 px`); overlays must NEVER overlap `FACE`.
  - **Lower-mid graphics / B-roll zone:** `y = 985–1335 px` (over torso/desk, zero face collision).
  - **Subtitle safe zone:** `y = 1385–1520 px`, max line width `840 px` centered (safely above TikTok/Reels/Shorts bottom UI at `y > 1560 px` and clear of right-side action buttons at `x > 920 px`).

---

## 4. Human-Style Subtitles

- **Over dark/real footage:** no bulky black modal box. Use bold sans-serif (`Plus Jakarta Sans 800`, `56px`), tight charcoal outline (`lineWidth: 11`, `lineJoin: 'round'`), soft drop shadow, and highlight the active word in warm gold (`#FFD43B`) with a crisp 3-frame ease-out pop (`1.00× → 1.05×`).
- **Over light archival paper covers:** switch automatically to dark ink (`#17171A`) with a warm yellow highlighter brush swipe (`rgba(253, 224, 71, 0.85)`) behind the active word.
- **Word spacing:** use generous `spaceW = 22px` so active scaled words never touch adjacent words.
