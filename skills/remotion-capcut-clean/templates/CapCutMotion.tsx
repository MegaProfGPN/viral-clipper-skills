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

interface FlashProps {
  durationInFrames?: number;
  maxOpacity?: number;
}

export const WhiteFlash: React.FC<FlashProps> = ({
  durationInFrames = 6,
  maxOpacity = 0.72,
}) => {
  const frame = useCurrentFrame();
  const end = Math.max(2, durationInFrames);
  const peak = Math.min(1, end - 1);
  const op = interpolate(frame, [0, peak, end], [0, maxOpacity, 0], {
    easing: Easing.out(Easing.cubic),
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#FFFFFF',
        opacity: op,
        pointerEvents: 'none',
      }}
    />
  );
};

interface FadeProps {
  durationInFrames?: number;
}

export const FadeToBlack: React.FC<FadeProps> = ({
  durationInFrames = 12,
}) => {
  const frame = useCurrentFrame();
  const end = Math.max(1, durationInFrames);
  const op = interpolate(frame, [0, end], [0, 1], {
    easing: Easing.inOut(Easing.cubic),
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#060608',
        opacity: op,
        pointerEvents: 'none',
      }}
    />
  );
};

interface LogoProps {
  logoSrc?: string;
  darkTheme: boolean;
  fadeOutStartF: number;
  width?: number;
}

export const BrandLogoTop: React.FC<LogoProps> = ({
  logoSrc,
  darkTheme,
  fadeOutStartF,
  width = 224,
}) => {
  const frame = useCurrentFrame();
  if (!logoSrc || frame >= fadeOutStartF) return null;

  const startFade = Math.max(0, fadeOutStartF - 8);
  const endFade = Math.max(startFade + 1, fadeOutStartF);
  const op = interpolate(frame, [startFade, endFade], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const bg = darkTheme
    ? 'rgba(10, 12, 16, 0.54)'
    : 'rgba(18, 20, 26, 0.94)';
  const border = darkTheme
    ? '1px solid rgba(255,255,255,0.16)'
    : '1px solid rgba(20,20,24,0.20)';

  return (
    <AbsoluteFill
      style={{
        alignItems: 'center',
        paddingTop: 94,
        opacity: op,
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          padding: darkTheme ? '10px 24px' : '12px 26px',
          borderRadius: 999,
          backgroundColor: bg,
          border,
          boxShadow: '0 8px 24px rgba(0,0,0,0.32)',
        }}
      >
        <Img
          src={staticFile(logoSrc)}
          style={{ width, height: 'auto', objectFit: 'contain' }}
        />
      </div>
    </AbsoluteFill>
  );
};

interface LowerThirdProps {
  name: string;
  role: string;
  durationInFrames: number;
  bottomPx?: number;
}

export const SpeakerLowerThird: React.FC<LowerThirdProps> = ({
  name,
  role,
  durationInFrames,
  bottomPx = 615,
}) => {
  const frame = useCurrentFrame();
  const ramp = safeRamp(durationInFrames, 8);
  const op = interpolate(frame, ramp.inputRange, ramp.outputRange, {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const slideEnd = Math.max(1, Math.min(10, ramp.end));
  const x = interpolate(frame, [0, slideEnd], [-24, 0], {
    easing: Easing.out(Easing.cubic),
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill
      style={{
        justifyContent: 'flex-end',
        alignItems: 'flex-start',
        paddingLeft: 76,
        paddingBottom: bottomPx,
        opacity: op,
        transform: `translateX(${x}px)`,
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'stretch',
          backgroundColor: 'rgba(12, 14, 18, 0.90)',
          border: '2px solid rgba(255, 212, 0, 0.45)',
          borderRadius: 14,
          overflow: 'hidden',
          boxShadow: '0 14px 36px rgba(0,0,0,0.45)',
        }}
      >
        <div style={{ width: 8, backgroundColor: '#FFD400' }} />
        <div
          style={{
            padding: '14px 26px',
            display: 'flex',
            flexDirection: 'column',
            gap: 4,
          }}
        >
          <span
            style={{
              fontFamily: 'PoppinsCapCut, sans-serif',
              fontWeight: 800,
              fontSize: 30,
              lineHeight: 1.15,
              color: '#FFFFFF',
            }}
          >
            {name}
          </span>
          <span
            style={{
              fontFamily: 'PoppinsCapCut, sans-serif',
              fontWeight: 700,
              fontSize: 18,
              lineHeight: 1.2,
              color: '#FFD400',
            }}
          >
            {role}
          </span>
        </div>
      </div>
    </AbsoluteFill>
  );
};
