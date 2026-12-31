export interface WordToken {
  text: string;
  t: number;
  hl?: 'yellow' | 'red';
}

export interface CapCutCue {
  start: number;
  end: number;
  words: WordToken[];
}

export type FrameRange = readonly [number, number];

export interface CapCutTimeline {
  totalFrames: number;
  hookEndF: number;
  speechEndF: number;
  outroStartF: number;
  fadeOutStartF: number;
  flashStartF?: number;
  flashDurF?: number;
  ltStartF?: number;
  ltDurF?: number;
  impactStartF?: number;
  impactEndF?: number;
  punchEndStartF?: number;
  brollRanges: readonly FrameRange[];
  lightRanges: readonly FrameRange[];
}

export interface SafeRamp {
  inputRange: number[];
  outputRange: number[];
  end: number;
}

/** Strictly ascending opacity ramp for any duration >= 2 frames. */
export const safeRamp = (
  dur: number,
  fade = 8,
  startOpacity = 0
): SafeRamp => {
  const total = Math.max(2, Math.floor(dur));
  if (total <= 3) {
    return {
      inputRange: [0, 1, total],
      outputRange: [startOpacity, 1, 0],
      end: total,
    };
  }
  const half = Math.floor((total - 1) / 2);
  const edge = Math.max(1, Math.min(fade, half));
  return {
    inputRange: [0, edge, total - edge, total],
    outputRange: [startOpacity, 1, 1, 0],
    end: total,
  };
};

export const isLightFrame = (
  frame: number,
  lightRanges: readonly FrameRange[]
): boolean => lightRanges.some(([a, b]) => frame >= a && frame < b);

/** Pick latest started active cue so overlapping boundaries stay crisp. */
export const findActiveCue = (
  cues: readonly CapCutCue[],
  nowSec: number
): CapCutCue | undefined => {
  let best: CapCutCue | undefined;
  for (const cue of cues) {
    if (nowSec >= cue.start && nowSec < cue.end) {
      if (!best || cue.start >= best.start) {
        best = cue;
      }
    }
  }
  return best;
};

/** Returns list of timing/overlap errors; empty array means valid. */
export const validateCapCutTimeline = (t: CapCutTimeline): string[] => {
  const errs: string[] = [];
  if (t.totalFrames <= 0) errs.push('totalFrames must be > 0');
  if (t.hookEndF < 0 || t.hookEndF > t.speechEndF) {
    errs.push('hookEndF must be within [0, speechEndF]');
  }
  if (t.speechEndF > t.totalFrames) {
    errs.push('speechEndF exceeds totalFrames');
  }
  if (t.outroStartF < 0 || t.outroStartF >= t.totalFrames) {
    errs.push('outroStartF must be within [0, totalFrames)');
  }
  if (t.fadeOutStartF < 0 || t.fadeOutStartF > t.totalFrames) {
    errs.push('fadeOutStartF must be within [0, totalFrames]');
  }

  const sorted = [...t.brollRanges].sort((a, b) => a[0] - b[0]);
  for (let i = 0; i < sorted.length; i++) {
    const [a, b] = sorted[i];
    if (b <= a) errs.push(`brollRanges[${i}] has end <= start`);
    if (a < t.hookEndF) {
      errs.push(`brollRanges[${i}] overlaps hook (starts before hookEndF)`);
    }
    if (b > t.fadeOutStartF) {
      errs.push(`brollRanges[${i}] overlaps fadeOutStartF`);
    }
    if (i > 0 && a < sorted[i - 1][1]) {
      errs.push(`brollRanges[${i - 1}] and [${i}] overlap`);
    }
  }

  if (t.ltStartF !== undefined && t.ltDurF !== undefined) {
    const ltA = t.ltStartF;
    const ltB = ltA + t.ltDurF;
    if (t.ltDurF <= 0) errs.push('ltDurF must be > 0');
    if (ltA < t.hookEndF) errs.push('lower-third overlaps hook');
    if (ltB > t.outroStartF) errs.push('lower-third overlaps outro');
    for (const [a, b] of sorted) {
      if (ltA < b && ltB > a) {
        errs.push('lower-third overlaps a B-roll range');
      }
    }
  }
  return errs;
};
