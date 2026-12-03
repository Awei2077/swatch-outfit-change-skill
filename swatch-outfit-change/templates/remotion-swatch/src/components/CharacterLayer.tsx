import React from 'react';
import { Img, staticFile } from 'remotion';
import { CharacterMotionState } from '../math/motionCurves';

function pad3(n: number): string {
  return String(n).padStart(3, '0');
}

export const CharacterLayer: React.FC<{
  state: CharacterMotionState;
  mode: 'grayscale' | 'color';
  clipPathId?: string;
}> = ({ state, mode, clipPathId }) => {
  const frameRelPath = `${state.framesDir}/deg_${pad3(state.degreeIndex)}.png`;
  const srcUrl = staticFile(frameRelPath);

  const blurId = `char-hblur-${mode}`;
  const hasBlur = state.horizontalBlurStdDev > 0.25;

  const filterParts: string[] = [];
  if (mode === 'grayscale') {
    filterParts.push('grayscale(100%) contrast(1.06) brightness(1.02)');
  }
  if (hasBlur) {
    filterParts.push(`url(#${blurId})`);
  }

  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        width: 1080,
        height: 1920,
        clipPath: mode === 'color' && clipPathId ? `url(#${clipPathId})` : undefined,
        pointerEvents: 'none',
      }}
    >
      {hasBlur && (
        <svg width={0} height={0} style={{ position: 'absolute' }}>
          <defs>
            <filter id={blurId} x="-25%" y="-10%" width="150%" height="120%">
              <feGaussianBlur
                in="SourceGraphic"
                stdDeviation={`${state.horizontalBlurStdDev}, 0`}
              />
            </filter>
          </defs>
        </svg>
      )}

      <div
        style={{
          position: 'absolute',
          inset: 0,
          width: 1080,
          height: 1920,
          transform:
            Math.abs(state.cameraScale - 1) > 0.001
              ? `scale(${state.cameraScale.toFixed(4)})`
              : undefined,
          transformOrigin: '50% 34%',
          filter: filterParts.length > 0 ? filterParts.join(' ') : undefined,
        }}
      >
        <Img
          src={srcUrl}
          style={{
            width: 1080,
            height: 1920,
            objectFit: 'contain',
            display: 'block',
          }}
        />
      </div>
    </div>
  );
};
