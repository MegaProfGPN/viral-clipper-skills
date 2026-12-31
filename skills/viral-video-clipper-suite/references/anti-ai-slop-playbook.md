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
- **Over light archival paper covers:** switch automatically to dark ink (`#17171A`) with a rounded warm gold pill (`#FFD43B`, radius `10px`) and the same crisp 3-frame ease-out pop (`1.00× → 1.05×`) as dark scenes so subtitle rhythm stays consistent everywhere.
- **Word spacing:** use generous `spaceW = 22px` so active scaled words never touch adjacent words.

---

## 5. Editorial Annotation & Full-Res Cover QA Rules

Root-cause guardrails so misaligned callouts, floating arrows, and bad thumbnails never ship into future clips:

1. **No hardcoded pixel circles over tilted/zoomed photos:** Every `Rough.js` circle or highlight on a Polaroid must use normalized image coordinates `(u, v)` (`0..1`) transformed through the Polaroid's exact `tilt + Ken Burns zoom` matrix using the built-in template helpers `makePolaroidMapper()` and `drawCalloutCircle()` (note: `drawPolaroid()` is a user-defined card wrapper returning that mapper). Measure `(u, v)` on the actual asset instead of guessing canvas pixels.
   ```js
   function drawPolaroid(img, cx, cy, w, h, tilt, imgW, imgH, zoom = 1.0) {
     ctx.save();
     ctx.translate(cx, cy);
     ctx.rotate(tilt);
     ctx.beginPath(); ctx.rect(-w / 2, -h / 2, w, h); ctx.clip();
     const mapper = makePolaroidMapper(cx, cy, w, h, tilt, imgW, imgH, zoom);
     ctx.drawImage(img, -mapper.dw / 2, -mapper.dh / 2, mapper.dw, mapper.dh);
     ctx.restore();
     return mapper;
   }
   const m = drawPolaroid(img, W / 2, 740, 820, 462, -0.025, img.naturalWidth, img.naturalHeight, 1.04);
   drawCalloutCircle(m, 0.59, 0.16, 0.06, 0.11, LOOK.accent, 1, 12, rc);
   ```
2. **No bare `rc.line()` connectors:** Connector lines must use `drawCalloutArrow(fromPt, toPt, ...)` with a tangent-aligned arrowhead anchored cleanly between real element edges. Never leave a slanted stick floating next to unframed text.
3. **Exact text-width underlines:** Use `drawHeadlineUnderline(text, ...)` computed from `ctx.measureText(text).width` instead of fixed pixel lengths that stop awkwardly mid-word.
4. **Reject bad source thumbnails before baking:** Visually inspect every fetched image in `assets/` via `read_file` before building `broll_data.js`. Reject thumbnails with overlapping promo badges (`OUT NOW` stamped over logos), clickbait captions, or AI-slop faces.
5. **Handle foreign NPC/cutscene subtitles cleanly:** Separate speaker speech from background game/NPC dialogue (translate to match clip language, label clearly, or trim unnecessary cutscene lines) so English NPC captions do not pop unexpectedly over Indonesian editorial covers.
6. **Inspect full-res cover stills, not just contact sheets:** Before final delivery, generate full-size stills for every `cover` scene (`node scripts/render.mjs page.html qa --stills <mid1>s,<mid2>s`) and inspect them with `read_file`. Small `320–360px` contact sheet tiles hide clipped faces, bad arrowheads, and promo-badge collisions.
7. **Account for mobile player bottom vignettes:** Dark gradients at the very bottom edge (`y > 1600`) can come from video player UI rather than the MP4. Keep all captions and key badges comfortably inside `y <= 1520` and add subtle editorial grounding without relying on the bottom 360px.
8. **No editing / censorship / "uncut" meta-labels on screen:** Never write behind-the-scenes process labels such as `"KATA KASAR DIPOTONG"`, `"CLEAN CUT"`, `"NO KASAR"`, `"SENSOR"`, `"FILTER AMAN"`, or `"UNCUT"` inside B-roll or motion graphics, and never re-include removed/uncut footage in B-roll thumbnails or animations. Keep every visible label 100% focused on the story content itself.
9. **Frame-exact multicam reframing & cut-boundary QA (`scripts/multicam_guard.py`):** On 16:9 multi-camera podcasts reframed to 9:16, detect visual hard cuts on a 30 fps CFR stream first, then classify each continuous shot by per-shot majority vote. **Never** absorb or override a short real cutaway shot (e.g., a 0.5 s speaker reaction) with a neighboring camera's crop box—that exposes an empty wall/off-speaker frame. Slice shots using exact integer frames (`trim=start_frame=A:end_frame=B`) instead of floating-point `trim=start:end`, and visually inspect a `(cut-1, cut, cut+1)` contact sheet across every camera transition before shipping.
