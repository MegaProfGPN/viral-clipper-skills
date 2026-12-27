#!/usr/bin/env node
// SUITE/scripts/render.mjs — adapted from talking-head-b-roll/scripts/render.mjs
// Adds a dedicated subtitle layer (window.drawSubtitles(frame)) rendered on ALL frames
// (including speaker-only stretches) and validated in --check (never covers FACE, never runs off-frame),
// eliminating the fake full-span window.SCENES workaround.
//
// Usage:
//   node render.mjs page.html --check [--no-subs]     check b-roll scenes + subtitle FACE/overlap/bounds
//   node render.mjs page.html shot --stills 5s,12s    full frames over the recording (add --face for recording + FACE only)
//   node render.mjs page.html film.jpg --sheet 1      contact sheet every N seconds (--from s --to s)
//   node render.mjs page.html film.mp4 [--no-subs | --require-subtitles]   preflight + render
//   node render.mjs page.html b-roll.webm             alpha layer (VP9)
//   node render.mjs page.html b-roll.mov              alpha layer (ProRes 4444)
import { createRequire } from 'node:module';
import { spawn, execFileSync } from 'node:child_process';
import { writeFileSync, readFileSync, mkdtempSync, rmSync, existsSync } from 'node:fs';
import { resolve, join, parse, dirname } from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { tmpdir } from 'node:os';

async function loadChromium() {
  for (const name of ['playwright-core', 'playwright']) {
    try { return (await import(name)).chromium; } catch {}
    try { return createRequire(process.cwd() + '/')(name).chromium; } catch {}
  }
  throw new Error('playwright-core not found: run `npm i playwright-core` in this folder');
}

const args = process.argv.slice(2);
const opt = name => { const i = args.indexOf(name); return i < 0 ? undefined : (args[i + 1] && !args[i + 1].startsWith('--') ? args[i + 1] : true); };
const pagePath = args[0], outArg = args[1] && !args[1].startsWith('--') ? args[1] : null;
const mode = opt('--check') ? 'check' : opt('--stills') ? 'stills' : opt('--sheet') ? 'sheet' : 'video';
const noSubs = args.includes('--no-subs');
// Strict export runs the same checks as --check, before opening the output.
const strict = args.includes('--require-subtitles');
if (strict && noSubs) { console.error('Choose either --require-subtitles or --no-subs'); process.exit(1); }
if (!pagePath || (mode !== 'check' && !outArg)) { console.error('usage: node render.mjs page.html <film.mp4|b-roll.webm|b-roll.mov|name> [--check [--no-subs]] [--stills 5s,12s [--face]] [--sheet N [--from s --to s]]'); process.exit(1); }

const probeVideo = file => {
  const j = JSON.parse(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'stream=codec_type,width,height,codec_name,duration,start_time:stream_side_data=rotation:format=duration,start_time', '-of', 'json', file]).toString());
  const v = j.streams.find(s => s.codec_type === 'video'), a = j.streams.find(s => s.codec_type === 'audio');
  if (!v) throw new Error('No video stream in ' + file);
  let w = v.width, h = v.height;
  const rot = Math.abs(Number(v.side_data_list?.find(d => d.rotation !== undefined)?.rotation || 0));
  if (rot === 90 || rot === 270) [w, h] = [h, w];
  const vStart = Number(v.start_time), fStart = Number(j.format.start_time);
  const offset = Number.isFinite(vStart) ? vStart - (Number.isFinite(fStart) ? fStart : 0) : 0;
  const duration = Number(v.duration) || Number(j.format.duration) - offset;
  if (!Number.isFinite(duration) || duration <= 0) throw new Error('Invalid video duration in ' + file);
  return { w, h, duration, offset, audio: a?.codec_name || null };
};

const chromium = await loadChromium();
const browser = await (async () => {
  try { return await chromium.launch({ channel: 'chrome' }); } catch { return await chromium.launch(); }
})();
const context = await browser.newContext();
const offlineMode = args.includes('--offline') || process.env.RENDER_BLOCK_NETWORK === '1';
if (offlineMode) {
  await context.setOffline(true);
  await context.route(/^https?:/i, route => route.abort());
}
const page = await context.newPage();
const bundledFontsDir = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'assets', 'fonts');
const bundledFontSpecs = [
  [500, 'PlusJakartaSans-Medium.woff2'],
  [700, 'PlusJakartaSans-Bold.woff2'],
  [800, 'PlusJakartaSans-ExtraBold.woff2'],
];
if (bundledFontSpecs.every(([, f]) => existsSync(join(bundledFontsDir, f)))) {
  const css = bundledFontSpecs.map(([w, f]) => {
    const b64 = readFileSync(join(bundledFontsDir, f)).toString('base64');
    return `@font-face { font-family: 'Plus Jakarta Sans'; font-style: normal; font-weight: ${w}; font-display: block; src: url('data:font/woff2;base64,${b64}') format('woff2'); }`;
  }).join('\n');
  await page.addInitScript(fontCss => {
    const inject = () => {
      if (document.getElementById('bundled-fonts')) return true;
      const target = document.head || document.documentElement;
      if (!target) return false;
      const el = document.createElement('style');
      el.id = 'bundled-fonts';
      el.textContent = fontCss;
      target.appendChild(el);
      return true;
    };
    if (!inject()) {
      const obs = new MutationObserver(() => {
        if (inject()) obs.disconnect();
      });
      obs.observe(document, { childList: true, subtree: true });
      document.addEventListener('DOMContentLoaded', () => { inject(); obs.disconnect(); }, { once: true });
    }
  }, css);
}
const errors = [];
page.on('pageerror', e => errors.push(e.message));
const fonts = [];
page.on('console', m => { if (/^font not loaded/.test(m.text())) fonts.push(m.text()); });
const fail = async msg => { console.error(msg); await browser.close(); process.exit(1); };

const url = q => pathToFileURL(resolve(pagePath)).href + '?' + new URLSearchParams({ render: '1', ...q });
await page.goto(url({}));
await page.evaluate(() => Promise.resolve(window.ready));
const meta = await page.evaluate(() => ({
  IN: window.IN ?? .5,
  OUT: window.OUT ?? .4,
  FRAMES: window.FRAMES,
  FPS: window.FPS,
  VIDEO: window.VIDEO,
  FACE: window.FACE,
  SCENES: window.SCENES,
  W: window.W,
  H: window.H,
  hasDraw: typeof window.draw === 'function',
  hasSubtitles: typeof window.drawSubtitles === 'function',
  subsCount: Array.isArray(window.SUBS) ? window.SUBS.length : 0,
}));
if (!meta.hasDraw || !Number.isSafeInteger(meta.FRAMES) || meta.FRAMES <= 0 || !Number.isFinite(meta.FPS) || meta.FPS <= 0 || !Array.isArray(meta.SCENES)) await fail('page must define window.draw(frame), FRAMES, FPS and SCENES (start from templates/subtitled.html) ' + errors.join('; '));
const failedBatch = join(dirname(resolve(pagePath)), 'assets', '.broll-failed');
if (existsSync(failedBatch)) await fail('B-roll refresh failed. Retry fetch_broll_thumb.py or explicitly restore the previous batch before rendering.');
const failedSubs = join(dirname(resolve(pagePath)), '.subs-failed');
if (!noSubs && existsSync(failedSubs)) await fail('Transcript batch failed or interrupted (.subs-failed). Retry transcribe_clip.py or recover from .subs-recovery-*/previous before subtitled rendering (or pass --no-subs).');
const videoPath = resolve(dirname(resolve(pagePath)), meta.VIDEO);
if (!existsSync(videoPath)) await fail(`VIDEO = '${meta.VIDEO}' not found next to the page (${videoPath})`);
const vid = probeVideo(videoPath);
if (Math.abs(vid.w / vid.h - meta.W / meta.H) > 0.01) await fail(`the page is ${meta.W}x${meta.H} but the video is ${vid.w}x${vid.h}: set W and H to the video's shape`);
const scale = vid.w / meta.W;
const frameCount = Math.max(1, Math.round(vid.duration * meta.FPS));
if (Math.abs(meta.FRAMES - frameCount) > 1) {
  await fail(`DURATION mismatch: page has ${meta.FRAMES} frames, video needs ${frameCount}. Set DURATION to ${vid.duration} s.`);
}
meta.FRAMES = frameCount;
const firstFrame = seconds => Math.ceil(seconds * meta.FPS - 1e-8);
const S = meta.SCENES.map((s, index) => ({ ...s, index }));
for (const s of S) {
  const from = s.speechFrom ?? s.from, to = s.speechTo ?? s.to;
  if (!['overlay', 'cover'].includes(s.kind)) await fail(`scene ${s.index}: use 'overlay' or 'cover'`);
  if (![from, to, s.from, s.to].every(Number.isFinite) || from < 0 || to <= from || to > vid.duration + 1e-6 ||
      s.from < 0 || s.to > vid.duration + 1e-6) {
    await fail(`scene ${s.index}: invalid range ${from}–${to}s for video 0–${vid.duration}s`);
  }
  if (firstFrame(s.from) >= Math.min(frameCount, firstFrame(s.to))) await fail(`scene ${s.index}: no visible frame after visual lead`);
}
S.sort((a, b) => (a.speechFrom ?? a.from) - (b.speechFrom ?? b.from) || a.from - b.from);
for (let i = 1; i < S.length; i++) {
  const prev = S[i - 1], cur = S[i];
  const rawOverlap = (cur.speechFrom ?? cur.from) < (prev.speechTo ?? prev.to) - 1e-6;
  const frameOverlap = firstFrame(cur.from) < Math.min(frameCount, firstFrame(prev.to));
  if (rawOverlap || frameOverlap) await fail(`scenes ${prev.index} and ${cur.index} overlap`);
}
if (scale !== 1) {
  fonts.length = 0;
  await page.goto(url({ scale }));
  await page.evaluate(() => Promise.resolve(window.ready));
}
await page.evaluate(({ frameCount, noSubs }) => {
  window.FRAMES = frameCount;
  if (noSubs) {
    window.SUBS = [];
    window.drawSubtitles = undefined;
  }
}, { frameCount, noSubs });
if (noSubs) { meta.hasSubtitles = false; meta.subsCount = 0; }
const VW = Math.round(meta.W * scale), VH = Math.round(meta.H * scale);
const at = v => String(v).trim().endsWith('s') ? Math.round(parseFloat(v) * meta.FPS) : Number(v);
const secs = f => (f / meta.FPS).toFixed(2) + 's';
const tmp = mkdtempSync(join(tmpdir(), 'br-'));
const done = async code => { rmSync(tmp, { recursive: true, force: true }); await browser.close(); process.exit(code); };

const videoFrame = (f, width) => {
  const file = join(tmp, `v${f}.jpg`);
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-ss', String(vid.offset + f / meta.FPS), '-i', videoPath, '-frames:v', '1', '-vf', `scale=${width}:-2`, '-q:v', '3', file]);
  return 'data:image/jpeg;base64,' + readFileSync(file).toString('base64');
};
await page.evaluate(() => {
  window.__over = async (f, bg, label, width, face) => {
    const src = document.querySelector('canvas');
    const img = new Image(); img.src = bg; await img.decode();
    const c = document.createElement('canvas'); c.width = width; c.height = Math.round(width * src.height / src.width);
    const x = c.getContext('2d');
    x.drawImage(img, 0, 0, c.width, c.height);
    if (f >= 0) {
      window.draw(f);
      if (typeof window.drawSubtitles === 'function') window.drawSubtitles(f);
      x.drawImage(src, 0, 0, c.width, c.height);
    }
    if (face) {
      const [a, b, r, d] = window.FACE; x.save(); x.setLineDash([12, 8]); x.lineWidth = 3; x.strokeStyle = '#ff2d55';
      x.strokeRect(a * c.width, b * c.height, (r - a) * c.width, (d - b) * c.height); x.restore();
    }
    if (label) {
      const s = Math.round(Math.max(16, c.width / 34)); x.font = `700 ${Math.round(s * .7)}px monospace`;
      const w = x.measureText(label).width + s * .6; x.fillStyle = 'rgba(0,0,0,.72)'; x.fillRect(0, 0, w, s * 1.3);
      x.fillStyle = '#fff'; x.textBaseline = 'middle'; x.fillText(label, s * .3, s * .65);
    }
    return c.toDataURL('image/jpeg', .9).split(',')[1];
  };
});
const kindAt = f => meta.SCENES.find(s => f >= firstFrame(s.from) && f < firstFrame(s.to))?.kind || 'speaker';
const over = async (f, width, label, face) => Buffer.from(await page.evaluate(([f, bg, label, width, face]) => window.__over(f, bg, label, width, face), [f, videoFrame(f, width), label, width, face]), 'base64');
const tile = (cols, rows, width, out) => execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', join(tmp, 'f%04d.jpg'), '-vf', `scale=${width}:-2,tile=${cols}x${rows}:padding=6:color=white`, '-frames:v', '1', out]);

// --no-subs disables only subtitle checks. B-roll QC applies to every export.
if (mode === 'check' || strict || mode === 'video') {
  const problems = [], warnings = [], notes = [];
  const dur = meta.FRAMES / meta.FPS;

  // Validate the data from the final (possibly rescaled) page before invoking
  // the canvas callbacks. A malformed phrase must not crash the drawing loop.
  const phrases = noSubs ? [] : await page.evaluate(() =>
    Array.isArray(window.SUBS) ? window.SUBS.map(p => ({
      start: p?.start,
      end: p?.end,
      words: Array.isArray(p?.words) ? p.words.map(w => Array.isArray(w) ? [w[0], w[1]] : null) : null,
    })) : []);
  const EPS = 1e-6;
  const maxEnd = vid.duration + 1 / meta.FPS + EPS;
  for (const [i, p] of phrases.entries()) {
    if (!Number.isFinite(p.start) || !Number.isFinite(p.end) ||
        p.start < 0 || p.end <= p.start || p.start >= vid.duration || p.end > maxEnd) {
      problems.push('No visible subtitles: invalid SUBS[' + i + '] at ' + p.start + '–' + p.end + 's. Check phrase range and video duration.');
      continue;
    }
    if (!Array.isArray(p.words) || p.words.length === 0) {
      problems.push('No visible subtitles: invalid SUBS[' + i + '] has no words.');
      continue;
    }
    let prevWt = -Infinity;
    for (const [j, w] of p.words.entries()) {
      if (!Array.isArray(w) || typeof w[0] !== 'string' || !w[0].trim()) {
        problems.push('Invalid subtitle word text at SUBS[' + i + '].words[' + j + '].');
        continue;
      }
      const wt = w[1];
      if (typeof wt !== 'number' || !Number.isFinite(wt) || wt < 0 || wt < p.start - EPS || wt > p.end + EPS || wt >= vid.duration) {
        problems.push('Invalid word timestamp at SUBS[' + i + '].words[' + j + '] ("' + w[0] + '" at ' + wt + 's; phrase is ' + p.start + '–' + p.end + 's, video 0–' + vid.duration + 's).');
        continue;
      }
      if (j > 0 && wt < prevWt - EPS) {
        problems.push('Word timestamp moves backward at SUBS[' + i + '].words[' + j + '] ("' + w[0] + '" at ' + wt + 's < previous ' + prevWt + 's).');
        continue;
      }
      prevWt = wt;
    }
  }
  if (problems.length) {
    problems.forEach(p => console.error('✗ ' + p));
    await done(2);
  }

  // Pass 1: B-roll scenes only (window.draw)
  // Pass 2: Dedicated subtitle layer (window.drawSubtitles), checked across ALL frames for:
  //   - FACE overlap
  //   - out-of-frame bounds
  //   - collision with B-roll text (on BOTH overlays and covers)
  //   - collision with overlay card pixels (only on 'overlay'; subtitle over 'cover' background is allowed)
  const { broll: r, subs: subFrames } = await page.evaluate(() => {
    const src = document.querySelector('canvas'), Wd = 320, Hd = Math.round(320 * src.height / src.width);
    const c = document.createElement('canvas'); c.width = Wd; c.height = Hd; const x = c.getContext('2d', { willReadFrequently: true });
    const [fa, fb, fr, fd] = window.FACE.map((v, i) => Math.round(v * (i % 2 ? Hd : Wd)));
    const measure = () => {
      x.clearRect(0, 0, Wd, Hd); x.drawImage(src, 0, 0, Wd, Hd);
      const d = x.getImageData(0, 0, Wd, Hd).data; let any = 0, opaque = 0, face = 0, maxY = -1;
      const mask = new Uint8Array(Wd * Hd);
      for (let i = 3, p = 0; i < d.length; i += 4, p++) {
        if (d[i] > 12) { any++; const px = p % Wd, py = (p / Wd) | 0; if (py > maxY) maxY = py; if (d[i] > 60) { mask[p] = 1; if (px >= fa && px < fr && py >= fb && py < fd) face++; } }
        if (d[i] >= 250) opaque++;
      }
      return { any: any / (Wd * Hd), opaque: opaque / (Wd * Hd), face: face / Math.max(1, (fr - fa) * (fd - fb)), maxY: maxY < 0 ? -1 : ((maxY + 1) / Hd) * window.H, mask };
    };
    // Exact full-res bottom-pixel check for subtitle safe zone (includes pill, outline, and pop scale).
    const measureExactBottom = () => {
      const sw = src.width, sh = src.height;
      const d = sctx.getImageData(0, 0, sw, sh).data;
      for (let py = sh - 1; py >= 0; py--) {
        const rowStart = py * sw * 4;
        for (let px = 0; px < sw; px++) {
          if (d[rowStart + px * 4 + 3] > 20) return ((py + 1) / sh) * window.H;
        }
      }
      return -1;
    };
    const broll = [], subs = [];
    const sctx = src.getContext('2d');
    const hasSubs = typeof window.drawSubtitles === 'function';
    const scenes = Array.isArray(window.SCENES) ? window.SCENES : [];
    const firstFrame = seconds => Math.ceil(seconds * window.FPS - 1e-8);
    const kindOf = f => scenes.find(s => f >= firstFrame(s.from) && f < firstFrame(s.to))?.kind || 'speaker';
    for (let f = 0; f < window.FRAMES; f++) {
      window.__texts = []; window.draw(f); const texts = window.__texts; window.__texts = null;
      const bm = measure();
      broll.push({ any: bm.any, opaque: bm.opaque, face: bm.face, texts });
      if (hasSubs) {
        sctx.setTransform(1, 0, 0, 1, 0, 0);
        sctx.clearRect(0, 0, src.width, src.height);
        window.__texts = []; window.drawSubtitles(f); const subTexts = window.__texts; window.__texts = null;
        const sm = measure();
        const exactBottomY = sm.any > 0 ? measureExactBottom() : -1;
        let ovOverlap = 0, subOpaque = 0;
        const isOverlay = kindOf(f) === 'overlay';
        for (let p = 0; p < sm.mask.length; p++) {
          if (sm.mask[p]) {
            subOpaque++;
            if (isOverlay && bm.mask[p]) ovOverlap++;
          }
        }
        subs.push({
          any: sm.any,
          opaque: sm.opaque,
          face: sm.face,
          bottomY: exactBottomY,
          ovOverlapRatio: subOpaque ? ovOverlap / subOpaque : 0,
          ovOverlapPx: ovOverlap,
          texts: subTexts,
        });
      }
    }
    return { broll, subs };
  });

  const t = f => secs(f);
  for (const s of S) {
    const i = s.index;
    const f0 = firstFrame(s.from), f1 = Math.min(r.length, firstFrame(s.to));
    const fr = r.slice(f0, f1);
    if (s.kind === 'cover') {
      const h0 = f0 + Math.ceil((meta.IN + .1) * meta.FPS), h1 = f1 - Math.ceil((meta.OUT + .1) * meta.FPS);
      if (h1 > h0) {
        const leak = r.slice(h0, h1).findIndex(x => x.opaque < .985);
        if (leak >= 0) problems.push(`cover ${s.from}–${s.to}s: at ${t(h0 + leak)} only ${(r[h0 + leak].opaque * 100).toFixed(0)}% of the frame is opaque, so the speaker shows through.`);
      } else {
        // Short cover: hold range collapsed after transition margins. Measure at transition peak inside [f0, f1).
        if (!fr.length) {
          problems.push(`cover ${s.from}–${s.to}s has no frames to verify opacity.`);
        } else {
          let peakOffset = 0;
          for (let k = 1; k < fr.length; k++) {
            if (fr[k].opaque > fr[peakOffset].opaque) peakOffset = k;
          }
          const peakOpaque = fr[peakOffset].opaque;
          if (peakOpaque < .985) {
            problems.push(`cover ${s.from}–${s.to}s is too short for hold margins (IN=${meta.IN}s, OUT=${meta.OUT}s) and its peak opacity at ${t(f0 + peakOffset)} is only ${(peakOpaque * 100).toFixed(0)}%, so the speaker shows through.`);
          } else {
            warnings.push(`cover ${s.from}–${s.to}s is shorter than IN+OUT+0.2s; verified peak opacity ${(peakOpaque * 100).toFixed(0)}% at ${t(f0 + peakOffset)}`);
          }
        }
      }
    } else if (s.kind === 'overlay') {
      const worst = fr.reduce((m, x, k) => x.face > m.v ? { v: x.face, k } : m, { v: 0, k: 0 });
      if (worst.v > .03) problems.push(`overlay ${s.from}–${s.to}s: at ${t(f0 + worst.k)} it covers ${(worst.v * 100).toFixed(0)}% of FACE.`);
      const big = fr.findIndex(x => x.opaque > .985);
      if (big >= 0) problems.push(`overlay ${s.from}–${s.to}s paints the whole frame at ${t(f0 + big)}: that is a cover.`);
      let run = 0, worstRun = 0, atK = 0;
      fr.forEach((x, k) => { if (x.any > .002 && !x.texts.length) { run++; if (run > worstRun) { worstRun = run; atK = k - run + 1; } } else run = 0; });
      if (worstRun / meta.FPS > .6 && fr.some(x => x.texts.length)) warnings.push(`overlay ${s.from}–${s.to}s shows a shape with no words for ${(worstRun / meta.FPS).toFixed(1)} s from ${t(f0 + atK)}`);
      const peak = Math.max(...fr.map(x => x.any));
      if (peak > .4) warnings.push(`overlay ${s.from}–${s.to}s covers ${(peak * 100).toFixed(0)}% of the frame at its largest`);
    }
    if (fr.every(x => x.any === 0)) problems.push(`scene ${i} (${s.from}–${s.to}s) draws nothing`);
  }

  const seen = new Set();
  const checkTextBounds = (framesArr, prefix) => {
    framesArr.forEach((x, f) => {
      for (const tx of x.texts) {
        const [a, b, c, d] = tx.box;
        const m = .03 * Math.min(meta.W, meta.H);
        if (!(a < -2 || b < -2 || c > meta.W + 2 || d > meta.H + 2) && (a < m || b < m || c > meta.W - m || d > meta.H - m) && !seen.has(prefix + 'edge' + tx.text)) {
          seen.add(prefix + 'edge' + tx.text);
          warnings.push(`${prefix}at ${secs(f)} the text "${tx.text.slice(0, 40)}" sits within 3% of the frame's edge`);
        }
        if ((a < -2 || b < -2 || c > meta.W + 2 || d > meta.H + 2) && !seen.has(prefix + 'off' + tx.text)) {
          seen.add(prefix + 'off' + tx.text);
          problems.push(`${prefix}at ${secs(f)} the text "${tx.text.slice(0, 40)}" runs off the frame (x ${a.toFixed(0)}–${c.toFixed(0)}, y ${b.toFixed(0)}–${d.toFixed(0)} in ${meta.W}x${meta.H})`);
        }
      }
      for (let i = 0; i < x.texts.length; i++) for (let j = i + 1; j < x.texts.length; j++) {
        const p = x.texts[i].box, q = x.texts[j].box;
        if (x.texts[i].text === x.texts[j].text) continue;
        const ix = Math.min(p[2], q[2]) - Math.max(p[0], q[0]), iy = Math.min(p[3], q[3]) - Math.max(p[1], q[1]);
        if (ix <= 0 || iy <= 0) continue;
        const small = Math.min((p[2] - p[0]) * (p[3] - p[1]), (q[2] - q[0]) * (q[3] - q[1]));
        const key = prefix + 'ov' + x.texts[i].text + '|' + x.texts[j].text;
        if (ix * iy > .15 * small && !seen.has(key)) {
          seen.add(key);
          problems.push(`${prefix}at ${secs(f)} the text "${x.texts[i].text.slice(0, 30)}" overlaps "${x.texts[j].text.slice(0, 30)}"`);
        }
      }
    });
  };
  checkTextBounds(r, '');

  // Dedicated subtitle layer validation (empty SUBS, FACE overlap, bounds, B-roll text & overlay card collisions)
  let subFramesDrawn = 0;
  if (!noSubs && (!meta.hasSubtitles || meta.subsCount === 0)) {
    problems.push('window.SUBS is empty or missing: run transcribe_clip.py (or pass --no-subs if intentional)');
  }
  if (meta.hasSubtitles && !noSubs) {
    subFramesDrawn = subFrames.filter(x => x.any > 0).length;
    if (meta.subsCount && !subFramesDrawn) problems.push('No visible subtitles in the video. Check SUBS timestamps and drawSubtitles().');
    // Match the template: if two phrases share a boundary, the last active
    // phrase owns that frame. Never credit the same pixels to both phrases.
    const visible = new Set();
    subFrames.forEach((frame, f) => {
      if (!frame.any) return;
      const now = f / meta.FPS;
      for (let i = phrases.length - 1; i >= 0; i--) {
        if (now >= phrases[i].start && now <= phrases[i].end) {
          visible.add(i);
          break;
        }
      }
    });
    phrases.forEach((p, i) => {
      if (!visible.has(i)) problems.push('SUBS[' + i + '] has no visible frame at ' + p.start + '–' + p.end + 's.');
    });
    const worstSubFace = subFrames.reduce((m, x, f) => x.face > m.v ? { v: x.face, f } : m, { v: 0, f: 0 });
    if (worstSubFace.v > .03) {
      problems.push(`subtitle layer covers ${(worstSubFace.v * 100).toFixed(0)}% of FACE at ${t(worstSubFace.f)}. Move subtitles below FACE.`);
    }
    // Check subtitle text vs B-roll text collisions on ALL frames (overlay AND cover)
    subFrames.forEach((sx, f) => {
      const bx = r[f];
      for (const st of sx.texts) for (const bt of bx.texts) {
        const p = st.box, q = bt.box;
        const ix = Math.min(p[2], q[2]) - Math.max(p[0], q[0]);
        const iy = Math.min(p[3], q[3]) - Math.max(p[1], q[1]);
        if (ix <= 0 || iy <= 0) continue;
        const small = Math.min((p[2] - p[0]) * (p[3] - p[1]), (q[2] - q[0]) * (q[3] - q[1]));
        const key = 'subtx' + st.text + '|' + bt.text;
        if (ix * iy > .05 * small && !seen.has(key)) {
          seen.add(key);
          problems.push(`subtitle text "${st.text.slice(0, 30)}" overlaps B-roll text "${bt.text.slice(0, 30)}" at ${secs(f)}`);
        }
      }
    });
    // Check subtitle pixels vs overlay card pixels (covers are explicitly allowed!)
    const worstSubOv = subFrames.reduce(
      (m, x, f) => (x.ovOverlapPx >= 4 && x.ovOverlapRatio > .02 && x.ovOverlapRatio > m.v)
        ? { v: x.ovOverlapRatio, px: x.ovOverlapPx, f }
        : m,
      { v: 0, px: 0, f: 0 },
    );
    if (worstSubOv.v > .02) {
      problems.push(`subtitle collides with overlay card (${(worstSubOv.v * 100).toFixed(0)}% overlap) at ${t(worstSubOv.f)}. Keep overlay cards clear of subtitle zone.`);
    }
    // Check subtitle vertical safe zone (y <= 1520 on 1080x1920, proportional at other portrait resolutions)
    if (meta.H > meta.W) {
      const safeBottom = Math.round(meta.H * (1520 / 1920));
      const worstBottom = subFrames.reduce((m, x, f) => x.bottomY > m.y ? { y: x.bottomY, f } : m, { y: -1, f: 0 });
      if (worstBottom.y > safeBottom + 1) {
        problems.push(`subtitle exceeds bottom safe zone (y=${worstBottom.y.toFixed(0)} > ${safeBottom} in ${meta.W}x${meta.H}) at ${t(worstBottom.f)}. Shorten phrase, move upward, or reduce font size.`);
      }
    }
    checkTextBounds(subFrames, 'subtitle: ');
  }

  const strays = r.map((x, f) => x.any > 0 && kindAt(f) === 'speaker' ? f : -1).filter(f => f >= 0);
  if (strays.length) problems.push(`something is drawn outside every scene, first at ${t(strays[0])}`);

  const tp = opt('--transcript') && opt('--transcript') !== true ? opt('--transcript') : join(dirname(resolve(pagePath)), 'transcript.json');
  let words = null;
  if (existsSync(tp)) ({ words } = JSON.parse(readFileSync(tp, 'utf8')));
  else warnings.push(`no transcript at ${tp}: changes were not checked against word timings (pass --transcript path)`);
  if (words) for (const s of S) for (const [edge, b] of [['starts (speech anchor)', s.speechFrom ?? s.from], ['ends (speech anchor)', s.speechTo ?? s.to]]) {
    if (b <= 0.01 || b >= dur - 0.01) continue;
    const w = words.find(w => b > w.start + .05 && b < w.end - .05);
    if (w) {
      const k = words.indexOf(w), before = w.start, after = w.end;
      problems.push(`${s.kind} ${s.from}–${s.to}s ${edge} at ${b}s, inside the word "${w.text}" (${w.start}–${w.end}s). Move it to a gap: ${before}s or ${after}s.`);
    }
  }

  const stretches = []; let c = 0;
  for (const s of S) { if (s.from > c + .01) stretches.push({ kind: 'speaker', from: c, to: s.from }); stretches.push({ ...s }); c = s.to; }
  if (c < dur - .01) stretches.push({ kind: 'speaker', from: c, to: dur });
  if (stretches[0]?.kind !== 'speaker') warnings.push('the film does not open on the speaker: the viewer meets the person first');
  if (stretches.at(-1)?.kind !== 'speaker') warnings.push('the film does not close on the speaker');
  stretches.forEach((s, i) => {
    const len = s.to - s.from;
    if (s.kind === 'speaker' && i > 0 && i < stretches.length - 1 && len < 1) warnings.push(`only ${len.toFixed(2)} s of the speaker between scenes (${s.from.toFixed(2)}–${s.to.toFixed(2)}s)`);
    if (s.kind === 'speaker' && len > 8.5) warnings.push(`${len.toFixed(1)} s of only the speaker (${s.from.toFixed(2)}–${s.to.toFixed(2)}s)`);
    if (s.kind === 'cover' && (len < 2.5 || len > 8.5)) warnings.push(`cover ${s.from}–${s.to}s lasts ${len.toFixed(1)} s: a cover runs about 3–8 s`);
    if (s.kind === 'cover' && stretches[i + 1]?.kind === 'cover') warnings.push(`covers ${s.from}–${s.to}s and ${stretches[i + 1].from}–${stretches[i + 1].to}s run back to back`);
  });

  const said = (a, b) => words ? words.filter(w => w.start >= a - .05 && w.start < b - .05).map(w => w.text).join(' ') : '';
  const share = k => stretches.filter(s => s.kind === k).reduce((n, s) => n + s.to - s.from, 0);
  notes.push(`${vid.w}x${vid.h}, ${dur.toFixed(2)} s at ${meta.FPS} fps · speaker alone ${share('speaker').toFixed(1)} s, overlays ${share('overlay').toFixed(1)} s, covers ${share('cover').toFixed(1)} s` + (meta.hasSubtitles ? ` · subtitles active on ${subFramesDrawn}/${meta.FRAMES} frames` : ''));
  for (const s of stretches) notes.push(`${s.from.toFixed(2).padStart(6)}–${s.to.toFixed(2).padStart(6)}  ${s.kind.padEnd(7)}  ${said(s.from, s.to).slice(0, 110)}`);
  notes.forEach(n => console.log('  ' + n));
  warnings.forEach(w => console.log('⚠ ' + w));
  fonts.forEach(f => problems.push(`${f}: rendered in another weight or a fallback font`));
  errors.forEach(e => problems.push(`page error: ${e}`));
  problems.forEach(p => console.log('✗ ' + p));
  console.log(problems.length ? `${problems.length} problem(s)` : '✓ covers opaque, overlays & subtitles off FACE, speech anchors between words, no text off frame');
  if (problems.length || mode === 'check') await done(problems.length ? 2 : 0);
}

if (mode === 'stills') {
  for (const f of String(opt('--stills')).split(',').map(at)) {
    const file = `${outArg}-${secs(f)}.jpg`;
    const clamped = Math.min(f, meta.FRAMES - 1);
    if (opt('--face')) {
      writeFileSync(
        file,
        await page.evaluate(
          ([bg, label]) => window.__over(-1, bg, label, 1600, true),
          [videoFrame(clamped, 1600), `${secs(clamped)} FACE`]
        ).then(b => Buffer.from(b, 'base64'))
      );
      console.log(file);
      continue;
    }
    writeFileSync(file, await over(clamped, 1600, `${secs(clamped)} ${kindAt(clamped)}`, false));
    console.log(file);
  }
} else if (mode === 'sheet') {
  const every = opt('--sheet') === true ? 1 : Number(opt('--sheet'));
  const from = opt('--from') !== undefined ? parseFloat(opt('--from')) : 0;
  const to = opt('--to') !== undefined ? parseFloat(opt('--to')) : meta.FRAMES / meta.FPS;
  const frames = []; for (let s = from + (opt('--from') !== undefined ? 0 : every / 2); s < to && frames.length < 80; s += every) frames.push(Math.min(meta.FRAMES - 1, Math.round(s * meta.FPS)));
  const portrait = meta.H > meta.W, cols = portrait ? 6 : 4, width = portrait ? 360 : 640;
  for (const [i, f] of frames.entries()) writeFileSync(join(tmp, `f${String(i).padStart(4, '0')}.jpg`), await over(f, width, `${secs(f)} ${kindAt(f)}`, false));
  tile(Math.min(cols, frames.length), Math.ceil(frames.length / cols), width, outArg);
  console.log(`${frames.length} frames ${secs(frames[0])}–${secs(frames.at(-1))}, every ${every} s -> ${outArg}`);
} else {
  const ext = parse(outArg).ext.toLowerCase();
  if (!['.mp4', '.webm', '.mov'].includes(ext)) await fail('output must end in .mp4 (the finished film), .webm or .mov (the b-roll alone, with alpha)');
  if (ext !== '.mov' && (VW % 2 || VH % 2)) await fail(`the video is ${VW}x${VH}: H.264/VP9 need even width and height`);
  const pipeIn = ['-f', 'image2pipe', '-framerate', String(meta.FPS), '-c:v', 'png', '-i', '-'];
  const film = ['-itsoffset', String(-vid.offset), '-i', videoPath, ...pipeIn,
    '-filter_complex', `[0:v]scale=${VW}:${VH},setsar=1,fps=${meta.FPS}[base];[base][1:v]overlay=0:0:format=auto:eof_action=pass,format=yuv420p[v]`,
    '-map', '[v]', '-map', '0:a?', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-profile:v', 'high',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
    ...(vid.audio === 'aac' ? ['-c:a', 'copy'] : ['-c:a', 'aac', '-b:a', '192k']), '-movflags', '+faststart', '-t', String(frameCount / meta.FPS)];
  const layer = {
    '.webm': [...pipeIn, '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-auto-alt-ref', '0', '-crf', '24', '-b:v', '0', '-row-mt', '1', '-an'],
    '.mov': [...pipeIn, '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', '-vendor', 'apl0', '-an'],
  }[ext];
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', ...(ext === '.mp4' ? film : layer), outArg], { stdio: ['pipe', 'inherit', 'inherit'] });
  let closedFlag = false, code = null; const closed = new Promise(r => ff.on('close', c => { closedFlag = true; code = c; r(); }));
  ff.on('error', e => { console.error('ffmpeg failed to start:', e.message); process.exit(1); });
  ff.stdin.on('error', () => {});
  const blank = Buffer.from(await page.evaluate(() => { const c = document.querySelector('canvas'); c.getContext('2d').clearRect(0, 0, c.width, c.height); return c.toDataURL('image/png').split(',')[1]; }), 'base64');
  const started = Date.now();
  for (let f = 0; f < meta.FRAMES && !closedFlag; f++) {
    let buf;
    if (!meta.hasSubtitles && kindAt(f) === 'speaker') {
      buf = blank;
    } else {
      buf = Buffer.from(await page.evaluate(f => {
        window.draw(f);
        if (typeof window.drawSubtitles === 'function') window.drawSubtitles(f);
        return document.querySelector('canvas').toDataURL('image/png').split(',')[1];
      }, f), 'base64');
    }
    if (!ff.stdin.write(buf)) await Promise.race([new Promise(r => ff.stdin.once('drain', r)), closed]);
    if (f % (meta.FPS * 10) === 0 && f) process.stdout.write(`  ${secs(f)} of ${secs(meta.FRAMES)}\r`);
  }
  ff.stdin.end(); await closed;
  if (meta.FRAMES > meta.FPS * 10) process.stdout.write('\n');
  if (code !== 0) await fail(`ffmpeg exited with code ${code}; ${outArg} is incomplete`);
  const took = ((Date.now() - started) / 1000).toFixed(0);
  if (ext === '.mp4') {
    const o = probeVideo(outArg);
    const outFrames = Number(execFileSync('ffprobe', [
      '-v', 'error', '-select_streams', 'V:0', '-show_entries', 'stream=nb_frames', '-of', 'csv=p=0', outArg
    ]).toString().trim());
    const actualFrames = Number.isSafeInteger(outFrames) && outFrames > 0 ? outFrames : Math.round(o.duration * meta.FPS);
    if (actualFrames !== frameCount) await fail('Output frame count differs from the checked video duration');
    console.log(`rendered ${o.w}x${o.h}, ${o.duration.toFixed(2)} s, sound: ${o.audio || 'none'} (${took} s) -> ${outArg}`);
    if (!o.audio && vid.audio) await fail('the recording has sound but the film does not');
  } else {
    const probe = execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=pix_fmt:stream_tags=alpha_mode', '-of', 'default=nw=1', outArg]).toString();
    if (!(ext === '.webm' ? /alpha_mode=1/.test(probe) : /pix_fmt=yuva/.test(probe))) await fail(`${outArg} was written without an alpha channel`);
    console.log(`rendered alpha layer, ${VW}x${VH} (${took} s) -> ${outArg}`);
  }
}
if (fonts.length) console.warn('✗ ' + fonts.join('; ') + ': rendered in another weight or a fallback font');
if (errors.length) console.warn('page errors:', errors);
await done(0);
