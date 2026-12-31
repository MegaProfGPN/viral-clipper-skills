import React from 'react';
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
} from 'remotion';
import { safeRamp } from './types';

export interface HookLine {
  text: string;
  color?: string;
  size?: number;
}

interface HookPillProps {
  lines: readonly HookLine[];
  durationInFrames: number;
  bottomPx?: number;
}

export const CapCutHookPill: React.FC<HookPillProps> = ({
  lines,
  durationInFrames,
  bottomPx = 372,
}) => {
  const frame = useCurrentFrame();
  const ramp = safeRamp(durationInFrames, 5, 0.92);
  const op = interpolate(frame, ramp.inputRange, ramp.outputRange, {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const scale = interpolate(frame, [0, 6, 10], [0.88, 1.04, 1.0], {
    easing: Easing.out(Easing.cubic),
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill
      style={{
        justifyContent: 'flex-end',
        alignItems: 'center',
        paddingBottom: bottomPx,
        paddingLeft: 64,
        paddingRight: 64,
        opacity: op,
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          transform: `scale(${scale})`,
          backgroundColor: 'rgba(12, 14, 18, 0.88)',
          border: '2px solid rgba(255, 212, 0, 0.55)',
          borderRadius: 24,
          padding: '28px 40px',
          maxWidth: 900,
          boxShadow: '0 18px 48px rgba(0, 0, 0, 0.52)',
          textAlign: 'center',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 8,
        }}
      >
        {lines.map((line, idx) => (
          <span
            key={idx}
            style={{
              fontFamily: 'PoppinsCapCut, sans-serif',
              fontWeight: 800,
              fontSize: line.size ?? 40,
              lineHeight: 1.2,
              color: line.color ?? '#FFFFFF',
              textTransform: 'uppercase',
            }}
          >
            {line.text}
          </span>
        ))}
      </div>
    </AbsoluteFill>
  );
};

export interface PillarItem {
  num: string;
  title: string;
  sub: string;
  delay: number;
}

interface PillarsProps {
  badge: string;
  heading: string;
  items: readonly PillarItem[];
}

export const PillarsBRoll: React.FC<PillarsProps> = ({
  badge,
  heading,
  items,
}) => {
  const frame = useCurrentFrame();
  const enterScale = interpolate(frame, [0, 6], [1.08, 1.0], {
    easing: Easing.out(Easing.cubic),
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill
      style={{ backgroundColor: '#F6F3EC', transform: `scale(${enterScale})` }}
    >
      <div
        style={{
          position: 'absolute',
          top: 252,
          left: 80,
          right: 80,
          display: 'flex',
          flexDirection: 'column',
          gap: 28,
        }}
      >
        <div>
          <div
            style={{
              display: 'inline-block',
              padding: '8px 18px',
              borderRadius: 99,
              backgroundColor: '#14161C',
              color: '#FFD400',
              fontFamily: 'PoppinsCapCut, sans-serif',
              fontWeight: 800,
              fontSize: 19,
              letterSpacing: '1px',
              marginBottom: 14,
            }}
          >
            {badge}
          </div>
          <div
            style={{
              fontFamily: 'PoppinsCapCut, sans-serif',
              fontWeight: 800,
              fontSize: 50,
              lineHeight: 1.15,
              color: '#14161C',
              letterSpacing: '-1px',
            }}
          >
            {heading}
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          {items.map((it) => {
            const op = interpolate(frame, [it.delay, it.delay + 8], [0, 1], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            });
            const y = interpolate(frame, [it.delay, it.delay + 10], [20, 0], {
              easing: Easing.out(Easing.cubic),
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            });
            return (
              <div
                key={it.num}
                style={{
                  opacity: op,
                  transform: `translateY(${y}px)`,
                  display: 'flex',
                  alignItems: 'center',
                  gap: 24,
                  padding: '26px 30px',
                  borderRadius: 20,
                  backgroundColor: '#FFFFFF',
                  border: '2px solid rgba(20,22,28,0.12)',
                  boxShadow: '0 10px 26px rgba(0,0,0,0.06)',
                }}
              >
                <div
                  style={{
                    width: 68,
                    height: 68,
                    borderRadius: 16,
                    backgroundColor: '#FFD400',
                    color: '#14161C',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontFamily: 'PoppinsCapCut, sans-serif',
                    fontWeight: 800,
                    fontSize: 28,
                    flexShrink: 0,
                  }}
                >
                  {it.num}
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                  <span
                    style={{
                      fontFamily: 'PoppinsCapCut, sans-serif',
                      fontWeight: 800,
                      fontSize: 32,
                      lineHeight: 1.18,
                      color: '#14161C',
                    }}
                  >
                    {it.title}
                  </span>
                  <span
                    style={{
                      fontFamily: 'PoppinsCapCut, sans-serif',
                      fontWeight: 700,
                      fontSize: 22,
                      lineHeight: 1.25,
                      color: '#5A5C66',
                    }}
                  >
                    {it.sub}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};

export interface CompareCardSpec {
  label: string;
  title: string;
  accent: string;
  bg: string;
  border: string;
  delay: number;
}

interface CompareProps {
  heading: string;
  highlight: string;
  cards: readonly CompareCardSpec[];
}

export const CompareBRoll: React.FC<CompareProps> = ({
  heading,
  highlight,
  cards,
}) => {
  const frame = useCurrentFrame();
  const enterScale = interpolate(frame, [0, 6], [1.08, 1.0], {
    easing: Easing.out(Easing.cubic),
    extrapolateRight: 'clamp',
  });
  const bgGrad =
    'radial-gradient(ellipse 90% 60% at 50% 42%, #1C202B 0%, #0D0F14 70%)';

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#0E1016',
        backgroundImage: bgGrad,
        transform: `scale(${enterScale})`,
      }}
    >
      <div
        style={{
          position: 'absolute',
          top: 268,
          left: 80,
          right: 80,
          display: 'flex',
          flexDirection: 'column',
          gap: 32,
        }}
      >
        <div
          style={{
            fontFamily: 'PoppinsCapCut, sans-serif',
            fontWeight: 800,
            fontSize: 48,
            lineHeight: 1.18,
            color: '#FFFFFF',
            textAlign: 'center',
          }}
        >
          {heading} <span style={{ color: '#FFD400' }}>{highlight}</span>
        </div>

        {cards.map((card, idx) => {
          const op = interpolate(frame, [card.delay, card.delay + 8], [0, 1], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
          });
          return (
            <div
              key={idx}
              style={{
                opacity: op,
                padding: '34px 36px',
                borderRadius: 22,
                backgroundColor: card.bg,
                border: `2px solid ${card.border}`,
                display: 'flex',
                flexDirection: 'column',
                gap: 8,
                textAlign: 'center',
              }}
            >
              <span
                style={{
                  fontFamily: 'PoppinsCapCut, sans-serif',
                  fontWeight: 800,
                  fontSize: 22,
                  color: card.accent,
                  letterSpacing: '1px',
                }}
              >
                {card.label}
              </span>
              <span
                style={{
                  fontFamily: 'PoppinsCapCut, sans-serif',
                  fontWeight: 800,
                  fontSize: 38,
                  lineHeight: 1.2,
                  color: '#FFFFFF',
                }}
              >
                {card.title}
              </span>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

interface OutroProps {
  quote: string;
  ctaText: string;
  handleText?: string;
  logoSrc?: string;
}

export const CapCutOutroCard: React.FC<OutroProps> = ({
  quote,
  ctaText,
  handleText,
  logoSrc,
}) => {
  const frame = useCurrentFrame();
  const op = interpolate(frame, [4, 16], [0, 1], {
    easing: Easing.out(Easing.cubic),
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const scale = interpolate(frame, [4, 18], [0.95, 1], {
    easing: Easing.out(Easing.cubic),
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#060608',
        justifyContent: 'center',
        alignItems: 'center',
        paddingLeft: 88,
        paddingRight: 88,
        textAlign: 'center',
      }}
    >
      <div
        style={{
          opacity: op,
          transform: `scale(${scale})`,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 28,
          maxWidth: 840,
        }}
      >
        <div
          style={{
            fontFamily: 'PoppinsCapCut, sans-serif',
            fontWeight: 800,
            fontSize: 44,
            lineHeight: 1.3,
            color: '#FFFFFF',
          }}
        >
          {quote}
        </div>
        <div
          style={{
            width: 92,
            height: 5,
            borderRadius: 99,
            backgroundColor: '#FFD400',
          }}
        />
        {logoSrc && (
          <Img
            src={staticFile(logoSrc)}
            style={{ width: 286, height: 'auto', objectFit: 'contain' }}
          />
        )}
        <div
          style={{
            fontFamily: 'PoppinsCapCut, sans-serif',
            fontWeight: 800,
            fontSize: 36,
            lineHeight: 1.25,
            color: '#FFD400',
          }}
        >
          {ctaText}
        </div>
        {handleText && (
          <div
            style={{
              fontFamily: 'PoppinsCapCut, sans-serif',
              fontWeight: 700,
              fontSize: 23,
              color: 'rgba(235, 235, 240, 0.72)',
            }}
          >
            {handleText}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};
