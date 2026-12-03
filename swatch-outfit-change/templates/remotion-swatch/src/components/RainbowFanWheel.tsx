import React from 'react';
import { WHEEL_48_SWATCHES } from '../config/looksConfig';
import { clamp, RainbowWheelState } from '../math/motionCurves';

const R_OUTER = 1320;
const HEADER_H = 104;
const Y_CLOTH_TOP = -(R_OUTER - HEADER_H); // -1216
const Y_CLOTH_BOT = -220;
const HALF_W = 124;
const TOOTH_DEPTH = 11;

function buildWheelBladeClothPath(): string {
  const teeth = 44;
  const spanY = Y_CLOTH_BOT - Y_CLOTH_TOP; // 996px
  const pitch = spanY / teeth;

  // 从左上缝合点沿左侧锯齿边向下至中心，再沿右侧与底边闭合
  const cmds: string[] = [`M ${-HALF_W} ${Y_CLOTH_TOP}`];
  for (let i = 0; i < teeth; i++) {
    const ym = Y_CLOTH_TOP + (i + 0.5) * pitch;
    const y1 = Y_CLOTH_TOP + (i + 1) * pitch;
    cmds.push(
      `L ${-HALF_W - TOOTH_DEPTH} ${ym.toFixed(2)} L ${-HALF_W} ${y1.toFixed(2)}`
    );
  }
  cmds.push(`L ${HALF_W} ${Y_CLOTH_BOT}`);
  cmds.push(`L ${HALF_W} ${Y_CLOTH_TOP}`);
  cmds.push('Z');
  return cmds.join(' ');
}

function buildWheelBladeLeftZigzagPolyline(): string {
  const teeth = 44;
  const spanY = Y_CLOTH_BOT - Y_CLOTH_TOP; // 996px
  const pitch = spanY / teeth;

  const cmds: string[] = [`M ${-HALF_W} ${Y_CLOTH_TOP}`];
  for (let i = 0; i < teeth; i++) {
    const ym = Y_CLOTH_TOP + (i + 0.5) * pitch;
    const y1 = Y_CLOTH_TOP + (i + 1) * pitch;
    cmds.push(
      `L ${-HALF_W - TOOTH_DEPTH} ${ym.toFixed(2)} L ${-HALF_W} ${y1.toFixed(2)}`
    );
  }
  return cmds.join(' ');
}

const WHEEL_BLADE_CLOTH_PATH = buildWheelBladeClothPath();
const WHEEL_BLADE_LEFT_EDGE_PATH = buildWheelBladeLeftZigzagPolyline();

function normalizeSignedDeg(deg: number): number {
  const m = ((deg + 180) % 360 + 360) % 360;
  return m - 180;
}

const SingleWheelSample: React.FC<{
  centerX: number;
  centerY: number;
  angleDeg: number;
  opacity: number;
  withShadow: boolean;
}> = ({ centerX, centerY, angleDeg, opacity, withShadow }) => {
  // 筛选上半圆可见扇叶并按世界角度从左向右严格递增排序，天然消除第48张与第1张首尾交叠接缝
  const visibleBlades: Array<{
    idx: number;
    worldDeg: number;
    code: string;
    hex: string;
  }> = [];

  for (let i = 0; i < WHEEL_48_SWATCHES.length; i++) {
    const baseDeg = i * (360 / 48);
    const worldDeg = normalizeSignedDeg(baseDeg + angleDeg);
    if (worldDeg >= -86 && worldDeg <= 86) {
      visibleBlades.push({
        idx: i,
        worldDeg,
        code: WHEEL_48_SWATCHES[i].code,
        hex: WHEEL_48_SWATCHES[i].hex,
      });
    }
  }

  visibleBlades.sort((a, b) => a.worldDeg - b.worldDeg);

  return (
    <g
      opacity={opacity}
      transform={`translate(${centerX.toFixed(2)} ${centerY.toFixed(2)})`}
    >
      {visibleBlades.map((b) => (
        <g
          key={b.idx}
          transform={`rotate(${b.worldDeg.toFixed(2)})`}
          filter={withShadow ? 'url(#wheel-blade-shadow)' : undefined}
        >
          {/* 顶部白色 PANTONE® 纸质顶标 */}
          <rect
            x={-HALF_W}
            y={-R_OUTER}
            width={HALF_W * 2}
            height={HEADER_H + 2}
            rx={2}
            fill="#F9F9F8"
            stroke="rgba(0,0,0,0.09)"
            strokeWidth={1.2}
          />

          {/* 侧边带等腰直角三角锯齿的长条棉布 */}
          <path d={WHEEL_BLADE_CLOTH_PATH} fill={b.hex} />
          <path d={WHEEL_BLADE_CLOTH_PATH} fill="url(#wheel-cotton-weave)" />
          {/* 锯齿裁边受光浅白棱线：让相邻色卡扇叶在高速旋转时依然边界清晰、拉丝分明 */}
          <path
            d={WHEEL_BLADE_LEFT_EDGE_PATH}
            fill="none"
            stroke="rgba(255,255,255,0.44)"
            strokeWidth={1.5}
            strokeLinejoin="miter"
          />

          {/* 顶标与棉布压合细折痕 */}
          <line
            x1={-HALF_W}
            y1={Y_CLOTH_TOP}
            x2={HALF_W}
            y2={Y_CLOTH_TOP}
            stroke="rgba(0,0,0,0.075)"
            strokeWidth={1.2}
          />

          {/* PANTONE® + TCX 色号（左对齐排在外露左侧扇叶面上，不被右侧相邻卡遮挡） */}
          <text
            x={-HALF_W + 18}
            y={-R_OUTER + 44}
            textAnchor="start"
            fill="#141414"
            fontFamily="'Helvetica Neue', 'Arial Black', Inter, Arial, sans-serif"
            fontWeight={800}
            fontSize={22}
            letterSpacing="-0.02em"
          >
            PANTONE
            <tspan fontSize={12} dy={-7} fontWeight={700}>
              ®
            </tspan>
          </text>
          <text
            x={-HALF_W + 18}
            y={-R_OUTER + 74}
            textAnchor="start"
            fill="#242424"
            fontFamily="'Helvetica Neue', Inter, Arial, sans-serif"
            fontWeight={700}
            fontSize={18}
            letterSpacing="-0.01em"
          >
            {b.code}
          </text>
        </g>
      ))}
    </g>
  );
};

export const RainbowFanWheel: React.FC<{
  state: RainbowWheelState;
}> = ({ state }) => {
  const omega = state.angularVelocityDegPerSec;
  const isFast = omega > 65;
  const speedRatio = isFast ? clamp((omega - 65) / (436 - 65), 0, 1) : 0;

  // v1.1 克制光学旋转残影：
  // 撤除重度横向模糊；改用 100% 不透明主扇叶 + 2~4 层小角度同心圆弧残影（±0.55°~±1.65° 递减透明度）
  // 叠加极轻切向润边（≤ 1.15px），高速飞转时仍能清晰看见每一块彩色锯齿色卡与立体拉丝感
  const samples: Array<{ angle: number; alpha: number; shadow: boolean }> = [
    { angle: state.angleDeg, alpha: 1, shadow: true },
  ];

  if (isFast) {
    const innerStep = 0.55 + 0.30 * speedRatio; // 0.55° .. 0.85°
    const outerStep = 1.10 + 0.55 * speedRatio; // 1.10° .. 1.65°

    // 顺时针旋转 (+deg) 时，负偏移为拖尾残影、正偏移为快门前缘柔化
    if (speedRatio > 0.32) {
      samples.push({
        angle: state.angleDeg - outerStep,
        alpha: Number((0.18 * speedRatio).toFixed(3)),
        shadow: false,
      });
    }
    samples.push({
      angle: state.angleDeg - innerStep,
      alpha: Number((0.30 * speedRatio).toFixed(3)),
      shadow: false,
    });
    samples.push({
      angle: state.angleDeg + innerStep * 0.82,
      alpha: Number((0.24 * speedRatio).toFixed(3)),
      shadow: false,
    });
    if (speedRatio > 0.32) {
      samples.push({
        angle: state.angleDeg + outerStep * 0.82,
        alpha: Number((0.14 * speedRatio).toFixed(3)),
        shadow: false,
      });
    }
  }

  const microBlurX = isFast ? Number((1.15 * speedRatio).toFixed(2)) : 0;
  const microBlurY = isFast ? Number((0.28 * speedRatio).toFixed(2)) : 0;
  const useMicroBlur = microBlurX >= 0.2;

  return (
    <svg
      width={1080}
      height={1920}
      viewBox="0 0 1080 1920"
      style={{
        position: 'absolute',
        inset: 0,
        pointerEvents: 'none',
      }}
    >
      <defs>
        <pattern
          id="wheel-cotton-weave"
          width={4}
          height={4}
          patternUnits="userSpaceOnUse"
          patternTransform="rotate(25)"
        >
          <line x1={0} y1={1} x2={4} y2={1} stroke="rgba(255,255,255,0.028)" strokeWidth={0.8} />
          <line x1={1} y1={0} x2={1} y2={4} stroke="rgba(0,0,0,0.024)" strokeWidth={0.8} />
        </pattern>
        <filter id="wheel-blade-shadow" x="-15%" y="-10%" width="130%" height="120%">
          <feDropShadow dx="-4" dy="1" stdDeviation="2.8" floodColor="#000000" floodOpacity="0.16" />
        </filter>
        {useMicroBlur && (
          <filter id="wheel-tangential-fusion" x="-8%" y="-8%" width="116%" height="116%">
            <feGaussianBlur stdDeviation={`${microBlurX}, ${microBlurY}`} />
          </filter>
        )}
      </defs>

      <g filter={useMicroBlur ? 'url(#wheel-tangential-fusion)' : undefined}>
        {samples.map((s, idx) => (
          <SingleWheelSample
            key={idx}
            centerX={state.centerX}
            centerY={state.centerY}
            angleDeg={s.angle}
            opacity={s.alpha}
            withShadow={s.shadow}
          />
        ))}
      </g>
    </svg>
  );
};
