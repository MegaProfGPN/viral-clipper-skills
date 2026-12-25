import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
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
    const rLight = spawnSync(process.execPath, [RENDER_MJS, lightPage, join(dir, 'l'), '--stills', '1.0s'], { encoding: 'utf8' });
    assert.equal(rLight.status, 0, rLight.stderr);
    const lStats = await sampleImageRgb(join(dir, 'l-1.00s.jpg'), 0.3, 0.72, 0.4, 0.08);
    assert.ok(lStats.dark > 200, `Expected dark ink pixels on light cover, got dark=${lStats.dark}`);
    assert.equal(lStats.white, 0, `Did not expect white text on light cover, got white=${lStats.white}`);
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
