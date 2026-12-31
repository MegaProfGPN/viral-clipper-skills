import React from 'react';
import {
  AbsoluteFill,
  Easing,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {
  CapCutCue,
  FrameRange,
  findActiveCue,
  isLightFrame,
} from './types';

interface SubProps {
  cues: readonly CapCutCue[];
  hookEndF: number;
  outroStartF: number;
  lightRanges: readonly FrameRange[];
  bottomPx?: number;
}

export const CapCutSubtitles: React.FC<SubProps> = ({
  cues,
  hookEndF,
  outroStartF,
  lightRanges,
  bottomPx = 392,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (frame < hookEndF || frame >= outroStartF) return null;

  const now = frame / fps;
  const active = findActiveCue(cues, now);
  if (!active || active.words.length === 0) return null;

  const light = isLightFrame(frame, lightRanges);

  return (
    <AbsoluteFill
      style={{
        justifyContent: 'flex-end',
        alignItems: 'center',
        paddingBottom: bottomPx,
        paddingLeft: 76,
        paddingRight: 76,
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'center',
          alignItems: 'baseline',
          gap: '8px 15px',
          maxWidth: 860,
          textAlign: 'center',
        }}
      >
        {active.words.map((w, idx) => {
          const elapsed = now - w.t;
          if (elapsed < -0.04) return null;

          const pop = interpolate(
            elapsed,
            [-0.04, 0.06, 0.14],
            [0.86, 1.07, 1.0],
            {
              easing: Easing.out(Easing.cubic),
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            }
          );
          const op = interpolate(elapsed, [-0.04, 0.04], [0, 1], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
          });

          const isRed = w.hl === 'red';
          const isYellow = w.hl === 'yellow';
          const color = light
            ? '#14161C'
            : isRed
            ? '#FF5252'
            : isYellow
            ? '#FFD400'
            : '#FFFFFF';

          const bg = light
            ? isRed
              ? 'rgba(255, 82, 82, 0.22)'
              : isYellow
              ? '#FFD400'
              : 'transparent'
            : 'transparent';

          const stroke = light
            ? '0px transparent'
            : '2.5px rgba(8, 10, 14, 0.85)';

          const shadow = light
            ? 'none'
            : '0 6px 18px rgba(0,0,0,0.72), 0 2px 4px rgba(0,0,0,0.90)';

          return (
            <span
              key={`${idx}-${w.t}`}
              style={{
                display: 'inline-block',
                opacity: op,
                transform: `scale(${pop})`,
                fontFamily: 'PoppinsCapCut, sans-serif',
                fontWeight: 800,
                fontSize: isRed || isYellow ? 60 : 54,
                lineHeight: 1.18,
                letterSpacing: '-0.6px',
                textTransform: 'uppercase',
                color,
                padding: light && (isYellow || isRed) ? '2px 14px 4px' : 0,
                borderRadius: light && (isYellow || isRed) ? 10 : 0,
                backgroundColor: bg,
                WebkitTextStroke: stroke,
                paintOrder: 'stroke fill',
                textShadow: shadow,
              }}
            >
              {w.text}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
