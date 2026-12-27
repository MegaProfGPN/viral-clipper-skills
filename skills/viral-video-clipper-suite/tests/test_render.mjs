import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';

const HERE = dirname(fileURLToPath(import.meta.url));
const SUITE = resolve(HERE, '..');
const RENDER_MJS = join(SUITE, 'scripts', 'render.mjs');
const TEMPLATE_HTML = join(SUITE, 'templates', 'subtitled.html');

function makeEnv(prefix) {
  const dir = mkdtempSync(join(tmpdir(), prefix));
  const video = join(dir, 'talk_mixed.mp4');
  // 4s solid dark blue 1080x1920 @30fps video + silent 48kHz audio
  execFileSync('ffmpeg', [
    '-v', 'error', '-y',
    '-f', 'lavfi', '-i', 'color=c=#112233:s=1080x1920:r=30:d=4',
    '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo',
    '-t', '4', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
    video,
  ]);
  const transcript = {
    duration: 4.0,
    fps: 30,
    words: [
      { text: 'Halo', start: 0.6, end: 1.0 },
      { text: 'dunia.', start: 1.0, end: 1.6 },
    ],
  };
  writeFileSync(join(dir, 'transcript.json'), JSON.stringify(transcript, null, 2));
  return dir;
}

function writeSubs(dir, subs) {
  writeFileSync(join(dir, 'sub_data.js'), `window.SUBS = ${JSON.stringify(subs)};\n`);
}

function loadTemplate() {
  return readFileSync(TEMPLATE_HTML, 'utf8')
    .replace('const FPS = 30, DURATION = 30;', 'const FPS = 30, DURATION = 4;');
}

function runCheck(pagePath, extraArgs = []) {
  return spawnSync(process.execPath, [RENDER_MJS, pagePath, '--check', ...extraArgs], {
    encoding: 'utf8',
  });
}

async function sampleImageRgb(jpgPath, xFrac, yFrac, wFrac, hFrac) {
  const req = createRequire(process.cwd() + '/');
  let chromium;
  try { chromium = (await import('playwright-core')).chromium; } catch { chromium = req('playwright-core').chromium; }
  let browser;
  try { browser = await chromium.launch({ channel: 'chrome' }); } catch { browser = await chromium.launch(); }
  try {
    const page = await browser.newPage();
    const b64 = readFileSync(jpgPath).toString('base64');
    return await page.evaluate(async ([b64, xf, yf, wf, hf]) => {
      const img = new Image();
      img.src = 'data:image/jpeg;base64,' + b64;
      await img.decode();
      const c = document.createElement('canvas');
      c.width = img.naturalWidth;
      c.height = img.naturalHeight;
      const ctx = c.getContext('2d');
      ctx.drawImage(img, 0, 0);
      const sx = Math.round(xf * c.width);
      const sy = Math.round(yf * c.height);
      const sw = Math.max(1, Math.round(wf * c.width));
      const sh = Math.max(1, Math.round(hf * c.height));
      const d = ctx.getImageData(sx, sy, sw, sh).data;
      let minLum = 255, maxLum = 0, sumR = 0, sumG = 0, sumB = 0, bright = 0, dark = 0, gold = 0, white = 0;
      const n = sw * sh;
      for (let i = 0; i < d.length; i += 4) {
        const lum = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
        if (lum < minLum) minLum = lum;
        if (lum > maxLum) maxLum = lum;
        if (lum > 180) bright++;
        if (lum < 70) dark++;
        if (d[i] > 210 && d[i + 1] > 180 && d[i + 2] < 120) gold++;
        if (d[i] > 245 && d[i + 1] > 245 && d[i + 2] > 245) white++;
        sumR += d[i]; sumG += d[i + 1]; sumB += d[i + 2];
      }
      return { minLum, maxLum, meanR: sumR / n, meanG: sumG / n, meanB: sumB / n, bright, dark, gold, white };
    }, [b64, xFrac, yFrac, wFrac, hFrac]);
  } finally {
    await browser.close();
  }
}

test('A1a: --check fails when subtitle collides with B-roll text', () => {
  const dir = makeEnv('tr-a1a-');
  try {
    writeSubs(dir, [{ start: 1.0, end: 2.2, words: [['Halo', 1.0], ['dunia.', 1.4]] }]);
    let html = loadTemplate().replace(
      "{ from: 2.0, to: 5.0, kind: 'overlay', draw: keyword('Contoh', 'catatan singkat', 2.2) }",
      "{ from: 0.6, to: 2.6, kind: 'overlay', draw: lowText() }"
    ).replace(
      'function keyword(',
      `function lowText() {
        return (lt, s) => {
          ctx.fillStyle = '#EAE2D3';
          ctx.font = '800 54px "Plus Jakarta Sans"';
          ctx.textAlign = 'center';
          ctx.fillText('TABRAKAN', W / 2, 1460);
          ctx.textAlign = 'left';
        };
      }
      function keyword(`
    );
    const page = join(dir, 'page.html');
    writeFileSync(page, html);
    const res = runCheck(page);
    assert.equal(res.status, 2, `Expected exit 2, got ${res.status}\n${res.stdout}\n${res.stderr}`);
    assert.match(res.stdout, /subtitle.*(overlap|collid|tabrak)/i);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('A1b: --check fails when subtitle collides with overlay card (no text overlap)', () => {
  const dir = makeEnv('tr-a1b-');
  try {
    writeSubs(dir, [{ start: 1.0, end: 2.2, words: [['Halo', 1.0], ['dunia.', 1.4]] }]);
    let html = loadTemplate().replace(
      "{ from: 2.0, to: 5.0, kind: 'overlay', draw: keyword('Contoh', 'catatan singkat', 2.2) }",
      "{ from: 0.6, to: 2.6, kind: 'overlay', draw: lowCard() }"
    ).replace(
      'function keyword(',
      `function lowCard() {
        return () => {
          ctx.fillStyle = '#EAE2D3';
          ctx.fillRect(100, 1340, 880, 260);
          ctx.fillStyle = '#18181B';
          ctx.font = '700 32px "Plus Jakarta Sans"';
          ctx.fillText('Kartu Atas', 140, 1385);
        };
      }
      function keyword(`
    );
    const page = join(dir, 'page.html');
    writeFileSync(page, html);
    const res = runCheck(page);
    assert.equal(res.status, 2, `Expected exit 2, got ${res.status}\n${res.stdout}\n${res.stderr}`);
    assert.match(res.stdout, /subtitle.*overlay/i);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('A1c: --check passes when subtitle sits on a cover background (no text collision)', () => {
  const dir = makeEnv('tr-a1c-');
  try {
    writeSubs(dir, [{ start: 1.0, end: 2.2, words: [['Halo', 1.0], ['dunia.', 1.4]] }]);
    let html = loadTemplate().replace(
      "{ from: 2.0, to: 5.0, kind: 'overlay', draw: keyword('Contoh', 'catatan singkat', 2.2) }",
      "{ from: 0.6, to: 3.4, kind: 'cover', tone: 'light', draw: myCover() }"
    ).replace(
      'function keyword(',
      `function myCover() {
        return () => {
          ctx.fillStyle = '#EAE2D3';
          ctx.fillRect(0, 0, W, H);
          ctx.fillStyle = '#18181B';
          ctx.font = '800 64px "Plus Jakarta Sans"';
          ctx.textAlign = 'center';
          ctx.fillText('COVER TITLE', W / 2, 500);
          ctx.textAlign = 'left';
        };
      }
      function keyword(`
    );
    const page = join(dir, 'page.html');
    writeFileSync(page, html);
    const res = runCheck(page);
    assert.equal(res.status, 0, `Expected exit 0, got ${res.status}\n${res.stdout}\n${res.stderr}`);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('A2a: --check fails when window.SUBS is empty', () => {
  const dir = makeEnv('tr-a2a-');
  try {
    writeSubs(dir, []);
    let html = loadTemplate().replace(
      "{ from: 2.0, to: 5.0, kind: 'overlay', draw: keyword('Contoh', 'catatan singkat', 2.2) }",
      "{ from: 0.6, to: 2.6, kind: 'overlay', draw: keyword('Contoh', 'catatan singkat', 1.0) }"
    );
    const page = join(dir, 'page.html');
    writeFileSync(page, html);
    const res = runCheck(page);
    assert.equal(res.status, 2, `Expected exit 2, got ${res.status}\n${res.stdout}\n${res.stderr}`);
    assert.match(res.stdout, /SUBS/i);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('A2b: --check --no-subs passes when window.SUBS is empty', () => {
  const dir = makeEnv('tr-a2b-');
  try {
    writeSubs(dir, []);
    let html = loadTemplate().replace(
      "{ from: 2.0, to: 5.0, kind: 'overlay', draw: keyword('Contoh', 'catatan singkat', 2.2) }",
      "{ from: 0.6, to: 2.6, kind: 'overlay', draw: keyword('Contoh', 'catatan singkat', 1.0) }"
    );
    const page = join(dir, 'page.html');
    writeFileSync(page, html);
    const res = runCheck(page, ['--no-subs']);
    assert.equal(res.status, 0, `Expected exit 0, got ${res.status}\n${res.stdout}\n${res.stderr}`);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('A4: subtitled.html cover tone dark renders gold/light subtitle; light renders dark ink + highlighter', async () => {
  const dir = makeEnv('tr-a4-');
  try {
    writeSubs(dir, [{ start: 0.5, end: 3.5, words: [['HALO', 0.5], ['TEST', 1.8]] }]);
    const darkHtml = loadTemplate().replace(
      "{ from: 2.0, to: 5.0, kind: 'overlay', draw: keyword('Contoh', 'catatan singkat', 2.2) }",
      "{ from: 0.0, to: 4.0, kind: 'cover', tone: 'dark', draw: () => { ctx.fillStyle = '#0F172A'; ctx.fillRect(0, 0, W, H); } }"
    );
    const darkPage = join(dir, 'dark.html');
    writeFileSync(darkPage, darkHtml);
    const rDark = spawnSync(process.execPath, [RENDER_MJS, darkPage, join(dir, 'd'), '--stills', '1.0s'], { encoding: 'utf8' });
    assert.equal(rDark.status, 0, rDark.stderr);
    const dStats = await sampleImageRgb(join(dir, 'd-1.00s.jpg'), 0.3, 0.72, 0.4, 0.08);
    assert.ok(dStats.white > 100, `Expected white inactive word on dark cover, got white=${dStats.white}`);
    assert.ok(dStats.gold > 100, `Expected gold active word on dark cover, got gold=${dStats.gold}`);

    const lightHtml = loadTemplate().replace(
      "{ from: 2.0, to: 5.0, kind: 'overlay', draw: keyword('Contoh', 'catatan singkat', 2.2) }",
      "{ from: 0.0, to: 4.0, kind: 'cover', tone: 'light', draw: () => { ctx.fillStyle = '#EAE2D3'; ctx.fillRect(0, 0, W, H); } }"
    );
    const lightPage = join(dir, 'light.html');
    writeFileSync(lightPage, lightHtml);
    const rLight = spawnSync(process.execPath, [RENDER_MJS, lightPage, join(dir, 'l'), '--stills', '0.50s,0.57s,0.90s'], { encoding: 'utf8' });
    assert.equal(rLight.status, 0, rLight.stderr);
    const lStats = await sampleImageRgb(join(dir, 'l-0.90s.jpg'), 0.3, 0.72, 0.4, 0.08);
    assert.ok(lStats.dark > 200, `Expected dark ink pixels on light cover, got dark=${lStats.dark}`);
    assert.ok(lStats.gold > 1500, `Expected gold rounded pill behind active word on light cover, got gold=${lStats.gold}`);
    assert.equal(lStats.white, 0, `Did not expect white text on light cover, got white=${lStats.white}`);

    // Verify scale pop increases gold pill coverage across pop frames and pill corners are rounded (not hard square)
    const popStart = await sampleImageRgb(join(dir, 'l-0.50s.jpg'), 0.3, 0.72, 0.4, 0.08);
    const popEnd = await sampleImageRgb(join(dir, 'l-0.90s.jpg'), 0.3, 0.72, 0.4, 0.08);
    assert.ok(popEnd.gold > popStart.gold, `Expected gold pill area to grow during pop (start=${popStart.gold}, end=${popEnd.gold})`);

    // Measure actual gold bbox and confirm corners are paper color (#EAE2D3), not gold (rounded corners)
    const pillCheck = await (async () => {
      const req = createRequire(process.cwd() + '/');
      let chromium;
      try { chromium = (await import('playwright-core')).chromium; } catch { chromium = req('playwright-core').chromium; }
      let browser;
      try { browser = await chromium.launch({ channel: 'chrome' }); } catch { browser = await chromium.launch(); }
      try {
        const page = await browser.newPage();
        const b64 = readFileSync(join(dir, 'l-0.90s.jpg')).toString('base64');
        return await page.evaluate(async b64 => {
          const img = new Image(); img.src = 'data:image/jpeg;base64,' + b64; await img.decode();
          const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
          const x = c.getContext('2d'); x.drawImage(img, 0, 0);
          const d = x.getImageData(0, Math.round(c.height * 0.72), c.width, Math.round(c.height * 0.08)).data;
          const h = Math.round(c.height * 0.08), w = c.width;
          const isGold = (px, py) => {
            const i = (py * w + px) * 4;
            return d[i] > 210 && d[i + 1] > 180 && d[i + 2] < 120;
          };
          let x0 = w, x1 = 0, y0 = h, y1 = 0;
          for (let py = 0; py < h; py++) for (let px = 0; px < w; px++) {
            if (isGold(px, py)) { if (px < x0) x0 = px; if (px > x1) x1 = px; if (py < y0) y0 = py; if (py > y1) y1 = py; }
          }
          return {
            x0, x1, y0, y1,
            topLeftCornerGold: isGold(x0, y0),
            topRightCornerGold: isGold(x1, y0),
            botLeftCornerGold: isGold(x0, y1),
            botRightCornerGold: isGold(x1, y1),
            midEdgeGold: isGold(Math.round((x0 + x1) / 2), y0 + 2),
          };
        }, b64);
      } finally { await browser.close(); }
    })();
    assert.ok(pillCheck.midEdgeGold, 'Expected gold along pill top edge midpoint');
    assert.ok(!pillCheck.topLeftCornerGold && !pillCheck.topRightCornerGold && !pillCheck.botLeftCornerGold && !pillCheck.botRightCornerGold,
      `Expected rounded corners on gold pill, got ${JSON.stringify(pillCheck)}`);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('A5: --stills --face only renders recording and FACE box (no overlay or subtitles)', async () => {
  const dir = makeEnv('tr-a5-');
  try {
    writeSubs(dir, [{ start: 0.5, end: 3.5, words: [['SUBTITLE', 0.5]] }]);
    const html = loadTemplate().replace(
      "{ from: 2.0, to: 5.0, kind: 'overlay', draw: keyword('Contoh', 'catatan singkat', 2.2) }",
      "{ from: 0.5, to: 3.5, kind: 'overlay', draw: keyword('OVERLAY', 'kartu krem', 0.5) }"
    );
    const page = join(dir, 'page.html');
    writeFileSync(page, html);
    const r = spawnSync(process.execPath, [RENDER_MJS, page, join(dir, 'face'), '--stills', '1.5s', '--face'], { encoding: 'utf8' });
    assert.equal(r.status, 0, r.stderr);
    // Overlay zone (y=1040..1230 => ~0.55..0.63) must remain dark background (#112233), NOT cream (#EAE2D3)
    const ovStats = await sampleImageRgb(join(dir, 'face-1.50s.jpg'), 0.25, 0.56, 0.5, 0.06);
    assert.equal(ovStats.bright, 0, `Overlay card leaked into --stills --face! bright=${ovStats.bright}`);
    // Subtitle zone (y=1420..1500 => ~0.73..0.79) must remain dark background, NOT bright white/gold
    const subStats = await sampleImageRgb(join(dir, 'face-1.50s.jpg'), 0.25, 0.73, 0.5, 0.06);
    assert.equal(subStats.bright, 0, `Subtitle leaked into --stills --face! bright=${subStats.bright}`);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('A5b: subtitled.html comment documents real scripts/render.mjs --face command', () => {
  const rawTpl = readFileSync(TEMPLATE_HTML, 'utf8');
  assert.match(rawTpl, /node scripts\/render\.mjs page\.html face --stills 2s --face/);
});

function makeShortEnv(prefix, w = 180, h = 320, d = 1) {
  const dir = mkdtempSync(join(tmpdir(), prefix));
  execFileSync('ffmpeg', [
    '-v', 'error', '-y',
    '-f', 'lavfi', '-i', `color=c=black:s=${w}x${h}:r=30:d=${d}`,
    '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo',
    '-t', String(d), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
    join(dir, 'talk_mixed.mp4'),
  ]);
  return dir;
}

test('E3: .subs-failed blocks subtitled check/export while --no-subs still succeeds', () => {
  const dir = makeShortEnv('tr-e3-');
  try {
    writeSubs(dir, [{ start: 0.1, end: 0.8, words: [['Halo', 0.1]] }]);
    writeFileSync(join(dir, '.subs-failed'), 'interrupted');
    const html = readFileSync(TEMPLATE_HTML, 'utf8')
      .replace(/<link rel="stylesheet".*?>/, '')
      .replace(/const FONTS = .*?;/, 'const FONTS = [];')
      .replace('DURATION = 30;', 'DURATION = 1;')
      .replace(/const SCENES = \[[\s\S]*?\];/, 'const SCENES = [];');
    const page = join(dir, 'p.html');
    writeFileSync(page, html);
    const out = join(dir, 'out.mp4');
    const rCheck = runCheck(page);
    assert.equal(rCheck.status, 1);
    assert.match(rCheck.stderr, /\.subs-failed/);
    const rExp = spawnSync(process.execPath, [RENDER_MJS, page, out, '--require-subtitles'], { encoding: 'utf8' });
    assert.equal(rExp.status, 1);
    assert.equal(spawnSync('cmd', ['/c', 'if', 'exist', out, 'exit', '9']).status, 0);
    const rNoSubs = runCheck(page, ['--no-subs']);
    assert.equal(rNoSubs.status, 0, rNoSubs.stdout + rNoSubs.stderr);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('E4: short half-opaque cover fails check and export before creating output; opaque short cover passes with warning', () => {
  const dir = makeShortEnv('tr-e4-');
  try {
    const baseHtml = readFileSync(TEMPLATE_HTML, 'utf8')
      .replace(/<link rel="stylesheet".*?>/, '')
      .replace(/const FONTS = .*?;/, 'const FONTS = [];')
      .replace('DURATION = 30;', 'DURATION = 1;');
    const halfHtml = baseHtml.replace(
      /const SCENES = \[[\s\S]*?\];/,
      `const SCENES = [{from:0.3,to:0.8,kind:'cover',tone:'light',draw:()=>{ctx.fillStyle='#fff';ctx.fillRect(0,0,W,H/2);}}];`
    );
    const pageHalf = join(dir, 'half.html');
    writeFileSync(pageHalf, halfHtml);
    writeSubs(dir, [{ start: 0.1, end: 0.9, words: [['OK', 0.1]] }]);

    for (const flags of [['--no-subs'], []]) {
      const rCheck = runCheck(pageHalf, flags);
      assert.equal(rCheck.status, 2, `Expected exit 2 for half cover ${flags}: ${rCheck.stdout}\n${rCheck.stderr}`);
      assert.match(rCheck.stdout, /peak opacity/i);
      const outMp4 = join(dir, 'blocked.mp4');
      const rExp = spawnSync(process.execPath, [RENDER_MJS, pageHalf, outMp4, ...flags], { encoding: 'utf8' });
      assert.equal(rExp.status, 2);
      assert.equal(spawnSync('cmd', ['/c', 'if', 'exist', outMp4, 'exit', '9']).status, 0);
    }

    const fullHtml = baseHtml.replace(
      /const SCENES = \[[\s\S]*?\];/,
      `const SCENES = [{from:0.3,to:0.8,kind:'cover',tone:'light',draw:()=>{ctx.fillStyle='#fff';ctx.fillRect(0,0,W,H);}}];`
    );
    const pageFull = join(dir, 'full.html');
    writeFileSync(pageFull, fullHtml);
    const rFull = runCheck(pageFull, ['--no-subs']);
    assert.equal(rFull.status, 0, rFull.stdout + rFull.stderr);
    assert.match(rFull.stdout, /verified peak opacity/i);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('E5: rotated text bounding box transforms all four corners', () => {
  const dir = makeShortEnv('tr-e5-');
  try {
    const base = readFileSync(TEMPLATE_HTML, 'utf8')
      .replace(/<link rel="stylesheet".*?>/, '')
      .replace(/const FONTS = .*?;/, 'const FONTS = [];')
      .replace('DURATION = 30;', 'DURATION = 1;');
    const makePage = (name, drawBody) => {
      const p = join(dir, name);
      writeFileSync(p, base.replace(/const SCENES = \[[\s\S]*?\];/, `const SCENES = [{from:0.2,to:0.9,kind:'overlay',draw:()=>{${drawBody}}}];`));
      return p;
    };
    // Exact reproduction from audit: translate(-35,1200) + rotate(+45°)
    const rPos = runCheck(makePage('rot_pos.html', `ctx.save();ctx.translate(-35,1200);ctx.rotate(Math.PI/4);ctx.font='bold 130px Arial';ctx.fillStyle='#fff';ctx.fillText('HEBAT',0,0);ctx.restore();`), ['--no-subs']);
    assert.equal(rPos.status, 2, rPos.stdout);
    assert.match(rPos.stdout, /runs off the frame/i);

    // Negative rotation off right edge
    const rNeg = runCheck(makePage('rot_neg.html', `ctx.save();ctx.translate(W-60,1200);ctx.rotate(-Math.PI/4);ctx.font='bold 130px Arial';ctx.fillStyle='#fff';ctx.fillText('HEBAT',0,0);ctx.restore();`), ['--no-subs']);
    assert.equal(rNeg.status, 2, rNeg.stdout);
    assert.match(rNeg.stdout, /runs off the frame/i);

    // Scaled text off bottom edge
    const rScale = runCheck(makePage('scaled_bot.html', `ctx.save();ctx.textBaseline='top';ctx.translate(300,H-30);ctx.scale(2,2);ctx.font='bold 60px Arial';ctx.fillStyle='#fff';ctx.fillText('TEKS',0,0);ctx.restore();`), ['--no-subs']);
    assert.equal(rScale.status, 2, rScale.stdout);
    assert.match(rScale.stdout, /runs off the frame/i);

    // Rotated text off top edge
    const rTop = runCheck(makePage('rot_top.html', `ctx.save();ctx.translate(300,30);ctx.rotate(-0.35);ctx.font='bold 80px Arial';ctx.fillStyle='#fff';ctx.fillText('ATAS',0,0);ctx.restore();`), ['--no-subs']);
    assert.equal(rTop.status, 2, rTop.stdout);
    assert.match(rTop.stdout, /runs off the frame/i);

    // Valid rotated text fully inside frame passes
    const rOk = runCheck(makePage('rot_ok.html', `ctx.save();ctx.translate(420,1250);ctx.rotate(-0.2);ctx.font='bold 56px Arial';ctx.fillStyle='#fff';ctx.fillText('AMAN',0,0);ctx.restore();`), ['--no-subs']);
    assert.equal(rOk.status, 0, rOk.stdout);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('E6: per-word timestamps reject invalid, negative, backward, and out-of-phrase times while allowing equal times', () => {
  const dir = makeShortEnv('tr-e6-');
  try {
    const html = readFileSync(TEMPLATE_HTML, 'utf8')
      .replace(/<link rel="stylesheet".*?>/, '')
      .replace(/const FONTS = .*?;/, 'const FONTS = [];')
      .replace('DURATION = 30;', 'DURATION = 1;')
      .replace(/const SCENES = \[[\s\S]*?\];/, 'const SCENES = [];');
    const page = join(dir, 'p.html');
    writeFileSync(page, html);

    const badCases = [
      [{ start: 0.1, end: 1.03, words: [['Halo', 0.1], ['late', 1.02]] }],
      [{ start: 0.1, end: 0.8, words: [['Halo', 0.1], ['teman', 9]] }],
      [{ start: 0.1, end: 0.8, words: [['Halo', -0.1]] }],
      [{ start: 0.1, end: 0.8, words: [['Halo', 0.5], ['teman', 0.3]] }],
      [{ start: 0.1, end: 0.8, words: [['Halo', 0.05]] }],
      [{ start: 0.1, end: 0.8, words: [['Halo', 0.85]] }],
      [{ start: 0.1, end: 0.8, words: [['Halo', null]] }],
    ];
    for (const subs of badCases) {
      writeSubs(dir, subs);
      const r = runCheck(page);
      assert.equal(r.status, 2, `Expected exit 2 for ${JSON.stringify(subs)}\n${r.stdout}\n${r.stderr}`);
      assert.match(r.stderr + r.stdout, /SUBS\[0\]\.words\[\d+\]/);
    }

    // Equal timestamps (shared/translated words) and 1-frame end tolerance pass
    writeSubs(dir, [{ start: 0.1, end: 1 + 1 / 30, words: [['Halo', 0.1], ['teman', 0.1], ['dunia', 0.9]] }]);
    const rOk = runCheck(page);
    assert.equal(rOk.status, 0, rOk.stdout + rOk.stderr);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('E7: 1-to-4-line subtitle blocks stay within y <= 1520 on light and dark 1080x1920 covers', () => {
  const dir = makeShortEnv('tr-e7-', 1080, 1920, 1);
  try {
    const base = readFileSync(TEMPLATE_HTML, 'utf8').replace('DURATION = 30;', 'DURATION = 1;');
    const phrases = [
      [['Satu', 0.1]],
      [['Dua', 0.1], ['kata', 0.25], ['pendek', 0.4]],
      [['Pemerintah', 0.1], ['membatasi', 0.2], ['perjalanan', 0.3], ['jauh', 0.4]],
      [['Pemerintah', 0.1], ['mempertimbangkan', 0.2], ['pembatasan', 0.3], ['perjalanan', 0.4], ['internasional', 0.5]],
    ];
    for (const tone of ['light', 'dark']) {
      const bg = tone === 'light' ? '#F4EFE6' : '#0F172A';
      const page = join(dir, `e7-${tone}.html`);
      writeFileSync(page, base.replace(
        /const SCENES = \[[\s\S]*?\];/,
        `const SCENES = [{from:0,to:1,kind:'cover',tone:'${tone}',draw:()=>{ctx.fillStyle='${bg}';ctx.fillRect(0,0,W,H);}}];`
      ));
      for (const words of phrases) {
        writeSubs(dir, [{ start: 0.1, end: 0.9, words }]);
        const r = runCheck(page);
        assert.equal(r.status, 0, `E7 failed for ${tone} ${words.length} words:\n${r.stdout}\n${r.stderr}`);
      }
    }

    // Confirm renderer QC rejects a subtitle pushed deliberately below y=1520
    const badPage = join(dir, 'e7-low.html');
    writeFileSync(badPage, base
      .replace(/const SCENES = \[[\s\S]*?\];/, `const SCENES = [];`)
      .replace('const safeBottom = isPortrait ? Math.round(H * (1520 / 1920)) : Math.round(H * 0.94);', 'const safeBottom = 1800;')
      .replace('const preferredCenterY = isPortrait ? Math.round(H * (1460 / 1920)) : Math.round(H * 0.86);', 'const preferredCenterY = 1700;')
    );
    writeSubs(dir, [{ start: 0.1, end: 0.9, words: [['Turun', 0.1]] }]);
    const rLow = runCheck(badPage);
    assert.equal(rLow.status, 2, rLow.stdout);
    assert.match(rLow.stdout, /bottom safe zone/i);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('P4: bundled Plus Jakarta Sans 500/700/800 + OFL.txt loads offline from any project folder', () => {
  const fontsDir = join(SUITE, 'assets', 'fonts');
  assert.ok(existsSync(join(fontsDir, 'OFL.txt')), 'Missing SUITE/assets/fonts/OFL.txt');
  for (const file of [
    'PlusJakartaSans-Medium.woff2',
    'PlusJakartaSans-Bold.woff2',
    'PlusJakartaSans-ExtraBold.woff2',
  ]) {
    assert.ok(existsSync(join(fontsDir, file)), `Missing bundled font file: ${file}`);
  }

  const tpl = readFileSync(TEMPLATE_HTML, 'utf8');
  assert.doesNotMatch(tpl, /fonts\.googleapis\.com/i, 'subtitled.html must not depend on Google Fonts');

  // Copy subtitled.html into an unrelated temporary project folder and run render.mjs --check with network blocked
  const dir = makeShortEnv('tr-p4-offline-', 1080, 1920, 1);
  try {
    writeSubs(dir, [{ start: 0.1, end: 0.9, words: [['Offline', 0.1], ['Font', 0.4]] }]);
    const page = join(dir, 'page.html');
    writeFileSync(
      page,
      tpl
        .replace('const FPS = 30, DURATION = 30;', 'const FPS = 30, DURATION = 1;')
        .replace(/const SCENES = \[[\s\S]*?\];/, 'const SCENES = [];')
    );
    const res = spawnSync(process.execPath, [RENDER_MJS, page, '--check'], {
      encoding: 'utf8',
      env: { ...process.env, RENDER_BLOCK_NETWORK: '1' },
    });
    assert.equal(res.status, 0, `Offline render --check failed:\n${res.stdout}\n${res.stderr}`);
    assert.doesNotMatch(res.stdout + res.stderr, /font not loaded/i);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('F7: subtitle overlay collision reducer filters px >= 4 and ratio > 0.02 before picking max ratio', () => {
  const src = readFileSync(RENDER_MJS, 'utf8');
  const m = src.match(/const worstSubOv = (subFrames\.reduce\([\s\S]*?\));/);
  assert.ok(m, 'worstSubOv reducer not found in render.mjs');
  const evalWorst = new Function('subFrames', `return ${m[1]};`);
  const frames = [
    { ovOverlapRatio: 1.0, ovOverlapPx: 3 },
    { ovOverlapRatio: 0.6, ovOverlapPx: 900 },
  ];
  const worst = evalWorst(frames);
  assert.deepEqual(worst, { v: 0.6, px: 900, f: 1 });
  assert.deepEqual(evalWorst([{ ovOverlapRatio: 1.0, ovOverlapPx: 3 }]), { v: 0, px: 0, f: 0 });
});

test('Cut review clamps nudges, resets deleted playback and confirms uncertain cuts', async () => {
  const { chromium } = createRequire(import.meta.url)('playwright-core');
  const dir = mkdtempSync(join(tmpdir(), 'clip-review-'));
  const generator = resolve(SUITE, '../cut-video/make_review.py');
  let browser;
  try {
    execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'color=s=320x180:r=25:d=4',
      '-f', 'lavfi', '-i', 'anoisesrc=color=white:amplitude=0.45:duration=4:sample_rate=16000:seed=123',
      '-c:v', 'libx264', '-c:a', 'aac', join(dir, 'proxy.mp4')]);
    // Use an uncompressed test track to avoid encoder-specific peaks.
    execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i',
      'anoisesrc=color=white:amplitude=0.45:duration=4:sample_rate=16000:seed=123',
      join(dir, 'audio.wav')]);
    browser = await chromium.launch({channel: 'chrome'});
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', err => errors.push(err.message));
    await page.addInitScript(() => {
      Object.defineProperty(navigator, 'clipboard', {value: {
        writeText: async text => { window.decisions = JSON.parse(text); },
      }});
    });
    async function load(keeps) {
      writeFileSync(join(dir, 'keeps.json'), JSON.stringify(keeps));
      execFileSync('python', [generator, dir], {env: {...process.env, PYTHONUTF8: '0'}});
      await page.goto(pathToFileURL(join(dir, 'review.html')).href);
      await page.waitForSelector('.blk');
    }
    await load([[0,1,'first'], [1.1,3.8,'second']]);
    await page.locator('.blk[data-bi="0"] .r').click();
    await page.keyboard.press('Shift+ArrowRight');
    await page.click('#copy');
    assert.deepEqual(await page.evaluate(() => window.decisions.keeps), [[0,1.1],[1.1,3.8]]);
    await page.click('#card1 .play');
    const paused = await page.evaluate(() => {
      cutRange(1.1, 4, 0);
      v.dispatchEvent(new Event('timeupdate'));
      return v.paused;
    });
    assert.ok(paused);
    await load([[0,4,'continuous']]);
    let warning = '';
    page.once('dialog', async dialog => { warning = dialog.message(); await dialog.dismiss(); });
    await page.click('#cutall');
    assert.match(warning, /%/);
    await page.click('#copy');
    assert.deepEqual(await page.evaluate(() => window.decisions.keeps), [[0,4]]);
    assert.deepEqual(errors, []);
  } finally {
    await browser?.close();
    rmSync(dir, { recursive: true, force: true });
  }
});
