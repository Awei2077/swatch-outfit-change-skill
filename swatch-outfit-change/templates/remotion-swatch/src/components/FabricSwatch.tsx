import React from 'react';
import { HeaderSide } from '../config/looksConfig';
import { ActiveSwatchPose, headerSideToOffsetDeg } from '../math/motionCurves';

/**
 * 构建规范空间（中心 (0,0)，总包围盒 [-250..250] × [-270..270]）内的纯彩色锯齿棉布路径：
 * - 左侧 x = -142 为与白色 Pantone 纸质标签条缝合的平直边（[-250..-142] 为纯白标签头，严格排除在路径外！）
 * - 上边、右边、下边全部为锋利规整的等腰直角三角锯齿裁边（Pinking-Shear Zigzag）
 */
function buildCanonicalClothZigzagPath(): string {
  const xSeam = -142;
  const xInnerRight = 236;
  const xOuterRight = 250;
  const yInnerTop = -256;
  const yOuterTop = -270;
  const yInnerBot = 256;
  const yOuterBot = 270;

  const topTeeth = 19;
  const rightTeeth = 22;
  const botTeeth = 19;

  const cmds: string[] = [`M ${xSeam} ${yInnerTop}`];

  // 1. 上侧锯齿边 (left -> right)
  const topSpan = xInnerRight - xSeam;
  const topPitch = topSpan / topTeeth;
  for (let i = 0; i < topTeeth; i++) {
    const xm = xSeam + (i + 0.5) * topPitch;
    const x1 = xSeam + (i + 1) * topPitch;
    cmds.push(`L ${xm.toFixed(2)} ${yOuterTop} L ${x1.toFixed(2)} ${yInnerTop}`);
  }

  // 2. 右侧锯齿边 (top -> bottom)
  const rightSpan = yInnerBot - yInnerTop;
  const rightPitch = rightSpan / rightTeeth;
  for (let i = 0; i < rightTeeth; i++) {
    const ym = yInnerTop + (i + 0.5) * rightPitch;
    const y1 = yInnerTop + (i + 1) * rightPitch;
    cmds.push(`L ${xOuterRight} ${ym.toFixed(2)} L ${xInnerRight} ${y1.toFixed(2)}`);
  }

  // 3. 下侧锯齿边 (right -> left)
  for (let i = 0; i < botTeeth; i++) {
    const xm = xInnerRight - (i + 0.5) * topPitch;
    const x1 = xInnerRight - (i + 1) * topPitch;
    cmds.push(`L ${xm.toFixed(2)} ${yOuterBot} L ${x1.toFixed(2)} ${yInnerBot}`);
  }

  // 4. 左侧与白纸头缝合的平直边闭合
  cmds.push('Z');
  return cmds.join(' ');
}

export const CANONICAL_CLOTH_ZIGZAG_PATH = buildCanonicalClothZigzagPath();

export function getSwatchTransformSvg(pose: ActiveSwatchPose): string {
  return `translate(${pose.cx.toFixed(2)} ${pose.cy.toFixed(2)}) rotate(${pose.totalRotDeg.toFixed(2)}) scale(${pose.scale.toFixed(3)})`;
}

/**
 * 自动计算白色纸条两端 (-196, -154) 与 (-196, +154) 在正脸缓漂态下的世界坐标，
 * 选择远离人物中轴线 (x=540) 的外露一端放置 PANTONE® 色号，确保文字 100% 不被人物躯干遮挡，
 * 同时根据卡片基准旋转角自动翻转文字朝向避免倒置。
 */
function pickExposedLabelPlacement(
  anchorX: number,
  midAngle: number,
  headerSide: HeaderSide
): { localY: number; textRot: number } {
  const baseRotRad = ((midAngle + headerSideToOffsetDeg(headerSide)) * Math.PI) / 180;
  const cosR = Math.cos(baseRotRad);
  const sinR = Math.sin(baseRotRad);

  const lx = -196;
  const candA = -154;
  const candB = 154;

  const worldXA = anchorX + lx * cosR - candA * sinR;
  const worldXB = anchorX + lx * cosR - candB * sinR;

  const localY = Math.abs(worldXA - 540) >= Math.abs(worldXB - 540) ? candA : candB;

  // 若旋转后文字局部 -90° 导致文字顶朝屏幕下方，则翻转为 +90° 保持易读自然感
  const textWorldDeg =
    (((midAngle + headerSideToOffsetDeg(headerSide) - 90) % 360) + 360) % 360;
  const isUpsideDown = textWorldDeg > 95 && textWorldDeg < 265;
  const textRot = isUpsideDown ? 90 : -90;

  return { localY, textRot };
}

/**
 * Layer 3 专用精确显色遮罩定义：
 * 只将三张在场色卡的「纯彩色锯齿棉布区域 CANONICAL_CLOTH_ZIGZAG_PATH」放入 clipPath，
 * 100% 物理排除白色 Pantone 标签纸头！
 */
export const ClothRevealClipDefs: React.FC<{
  clipId: string;
  swatches: ActiveSwatchPose[];
}> = ({ clipId, swatches }) => {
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
        <clipPath id={clipId} clipPathUnits="userSpaceOnUse">
          {swatches.map((sw) => (
            <path
              key={sw.key}
              d={CANONICAL_CLOTH_ZIGZAG_PATH}
              transform={getSwatchTransformSvg(sw)}
            />
          ))}
        </clipPath>
      </defs>
    </svg>
  );
};

/**
 * Layer 1 背后三张完整锯齿边棉布色卡组（含纯白 Pantone 纸质标签头 + 经纬平纹棉布编织肌理 + 柔和悬浮投影 + 高速纵向动态模糊）
 */
export const SwatchBackdropLayer: React.FC<{
  swatches: ActiveSwatchPose[];
}> = ({ swatches }) => {
  if (swatches.length === 0) return null;

  return (
    <svg
      width={1080}
      height={1920}
      viewBox="0 0 1080 1920"
      style={{
        position: 'absolute',
        inset: 0,
        overflow: 'visible',
      }}
    >
      <defs>
        {/* 细腻经纬交织棉布微肌理（±2.8% 自然织物纹理） */}
        <pattern
          id="cotton-twill-weave"
          width={4}
          height={4}
          patternUnits="userSpaceOnUse"
          patternTransform="rotate(28)"
        >
          <line x1={0} y1={1} x2={4} y2={1} stroke="rgba(255,255,255,0.028)" strokeWidth={0.8} />
          <line x1={1} y1={0} x2={1} y2={4} stroke="rgba(0,0,0,0.026)" strokeWidth={0.8} />
          <rect x={2} y={2} width={1} height={1} fill="rgba(255,255,255,0.024)" />
        </pattern>

        {/* 纸张轻盈悬浮投影 */}
        <filter id="swatch-paper-shadow" x="-25%" y="-25%" width="150%" height="150%">
          <feDropShadow dx="0" dy="8" stdDeviation="11" floodColor="#000000" floodOpacity="0.065" />
        </filter>

        {/* 逐卡按瞬时纵向速度生成运动模糊滤镜 */}
        {swatches.map((sw) =>
          sw.blurY > 0.35 ? (
            <filter
              key={`blur_${sw.key}`}
              id={`swatch-blur-${sw.key}`}
              x="-30%"
              y="-35%"
              width="160%"
              height="170%"
            >
              <feGaussianBlur stdDeviation={`0, ${sw.blurY}`} />
            </filter>
          ) : null
        )}
      </defs>

      {swatches.map((sw) => {
        const { localY, textRot } = pickExposedLabelPlacement(
          sw.anchorXRef,
          sw.midAngleRef,
          sw.headerSide
        );
        const filterAttr =
          sw.blurY > 0.35
            ? `url(#swatch-blur-${sw.key})`
            : 'url(#swatch-paper-shadow)';

        return (
          <g key={sw.key} filter={filterAttr}>
            <g transform={getSwatchTransformSvg(sw)}>
              {/* 1. 白色 Pantone 纸质标签头（严格不进入 Layer 3 彩色遮罩） */}
              <rect
                x={-250}
                y={-256}
                width={110}
                height={512}
                rx={2}
                fill="#F8F8F7"
                stroke="rgba(0,0,0,0.045)"
                strokeWidth={1}
              />

              {/* 2. 三边等腰直角三角锯齿彩色棉布主体 */}
              <path d={CANONICAL_CLOTH_ZIGZAG_PATH} fill={sw.hex} />
              <path d={CANONICAL_CLOTH_ZIGZAG_PATH} fill="url(#cotton-twill-weave)" />

              {/* 纸布压合折痕细微暗线 */}
              <line
                x1={-142}
                y1={-256}
                x2={-142}
                y2={256}
                stroke="rgba(0,0,0,0.075)"
                strokeWidth={1.4}
              />

              {/* 3. PANTONE® + XX-XXXX TCX 双行黑体无衬线粗字 */}
              <g transform={`translate(-196 ${localY}) rotate(${textRot})`}>
                <text
                  x={0}
                  y={-5}
                  textAnchor="middle"
                  fill="#151515"
                  fontFamily="'Helvetica Neue', 'Arial Black', Inter, Arial, sans-serif"
                  fontWeight={800}
                  fontSize={21.5}
                  letterSpacing="-0.02em"
                >
                  PANTONE
                  <tspan fontSize={11.5} dy={-7} fontWeight={700}>
                    ®
                  </tspan>
                </text>
                <text
                  x={0}
                  y={17}
                  textAnchor="middle"
                  fill="#222222"
                  fontFamily="'Helvetica Neue', Inter, Arial, sans-serif"
                  fontWeight={700}
                  fontSize={18}
                  letterSpacing="-0.01em"
                >
                  {sw.code}
                </text>
              </g>
            </g>
          </g>
        );
      })}
    </svg>
  );
};
