import {
  HeaderSide,
  LOOKS_CONFIG,
  SwatchItemConfig,
  VIDEO_SPEC,
} from '../config/looksConfig';

export function clamp(val: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, val));
}

export function smootherstep(edge0: number, edge1: number, x: number): number {
  const t = clamp((x - edge0) / Math.max(edge1 - edge0, 1e-6), 0, 1);
  return t * t * t * (t * (t * 6 - 15) + 10);
}

/**
 * 一阶连续可导三次 Hermite 样条求值（同时解析返回位置与真实一阶导数速度）
 */
export function hermiteEval(
  t: number,
  t0: number,
  t1: number,
  p0: number,
  p1: number,
  v0: number,
  v1: number
): { value: number; velocity: number } {
  const dt = Math.max(t1 - t0, 1e-6);
  const u = clamp((t - t0) / dt, 0, 1);
  const u2 = u * u;
  const u3 = u2 * u;

  const h00 = 2 * u3 - 3 * u2 + 1;
  const h10 = u3 - 2 * u2 + u;
  const h01 = -2 * u3 + 3 * u2;
  const h11 = u3 - u2;

  const value = h00 * p0 + h10 * dt * v0 + h01 * p1 + h11 * dt * v1;

  const dh00 = 6 * u2 - 6 * u;
  const dh10 = 3 * u2 - 4 * u + 1;
  const dh01 = -6 * u2 + 6 * u;
  const dh11 = 3 * u2 - 2 * u;

  const velocity =
    (dh00 * p0 + dh10 * dt * v0 + dh01 * p1 + dh11 * dt * v1) / dt;

  return { value, velocity };
}

export interface Knot1D {
  t: number;
  p: number;
  v: number;
}

export function evalPiecewiseHermite(
  t: number,
  knots: Knot1D[]
): { value: number; velocity: number } {
  if (t <= knots[0].t) {
    return { value: knots[0].p, velocity: knots[0].v };
  }
  const last = knots[knots.length - 1];
  if (t >= last.t) {
    return { value: last.p, velocity: last.v };
  }
  for (let i = 0; i < knots.length - 1; i++) {
    const a = knots[i];
    const b = knots[i + 1];
    if (t >= a.t && t <= b.t) {
      return hermiteEval(t, a.t, b.t, a.p, b.p, a.v, b.v);
    }
  }
  return { value: last.p, velocity: last.v };
}

export interface CharacterMotionState {
  lookId: 1 | 2 | 3 | 4 | 5;
  framesDir: string;
  /** 0..719 对应 deg_000.png ~ deg_719.png */
  degreeIndex: number;
  rawDegree: number;
  /** 瞬时角速度 (°/s)，5 个瞬切点精准达 940°/s */
  angularVelocityDegPerSec: number;
  /** SVG 水平旋转快门动态模糊半径 stdDeviationX */
  horizontalBlurStdDev: number;
  /** 开场镜头拉远缩放（1.62 -> 1.00） */
  cameraScale: number;
  /** 是否开启色卡局部彩色遮罩（开场纯黑白推进段关闭，首轮上卡探头起开启） */
  enableColorReveal: boolean;
}

const SECTION_BOUNDS: Array<{
  lookId: 1 | 2 | 3 | 4 | 5;
  startFrame: number;
  endFrame: number;
  isFinal: boolean;
}> = [
  { lookId: 1, startFrame: 136, endFrame: 269, isFinal: false },
  { lookId: 2, startFrame: 269, endFrame: 402, isFinal: false },
  { lookId: 3, startFrame: 402, endFrame: 536, isFinal: false },
  { lookId: 4, startFrame: 536, endFrame: 669, isFinal: false },
  { lookId: 5, startFrame: 669, endFrame: 806, isFinal: true },
];

/**
 * 计算当前帧人物穿搭套数、720° 相位角与角速度动态模糊参数
 * - 正脸慢展段严格取在每套 360°（10s 原片最中间 t=5.0s 零接缝黄金区）
 * - 5 个换装切点（f=136/269/402/536/669）精准落在 180° 纯背面 + 940°/s 峰值角速度
 */
export function getCharacterState(frame: number): CharacterMotionState {
  const fps = VIDEO_SPEC.fps;
  const f = clamp(frame, 0, VIDEO_SPEC.durationInFrames - 1);

  // 开场镜头推进：0~0.65s (f=0..39) 从 1.62 顺滑拉远还原至 1.00
  const pullProgress = smootherstep(0, 39, f);
  const cameraScale = 1.62 - 0.62 * pullProgress;

  let lookId: 1 | 2 | 3 | 4 | 5 = 1;
  let rawDegree = 180;
  let omega = 0;

  if (f < 136) {
    // 阶段 0：开场黑白推进段（0.000s ~ 2.267s, Look 1 黑白）
    const t = f / fps;
    const tCut1 = 136 / fps; // 2.2667s
    const openingKnots: Knot1D[] = [
      { t: 0.0, p: 180, v: 260 },
      { t: 0.6, p: 346, v: 34 },
      { t: 1.5, p: 376, v: 52 },
      { t: tCut1, p: 900, v: 940 }, // 900° ≡ 180° 纯背面 + 940°/s 峰值
    ];
    const res = evalPiecewiseHermite(t, openingKnots);
    lookId = 1;
    rawDegree = res.value;
    omega = res.velocity;
  } else {
    // 阶段 1~5：5 个彩色变装小节
    const sec =
      SECTION_BOUNDS.find((s) => f >= s.startFrame && f < s.endFrame) ??
      SECTION_BOUNDS[SECTION_BOUNDS.length - 1];
    lookId = sec.lookId;
    const tau = (f - sec.startFrame) / fps;
    const dur = (sec.endFrame - sec.startFrame) / fps;

    if (!sec.isFinal) {
      const sectionKnots: Knot1D[] = [
        { t: 0.0, p: 180, v: 940 },     // 180° 纯背面 1 帧硬切入场
        { t: 0.45, p: 345, v: 34 },     // 顺滑减速进入 360° 正脸黄金展示区
        { t: 1.35, p: 375, v: 38 },     // 正脸慢速微转 ~30°（中心点精准在 360°）
        { t: dur, p: 900, v: 940 },     // 加速转完第二圈冲至 900°(≡180°纯背面) 迎接下一刀
      ];
      const res = evalPiecewiseHermite(tau, sectionKnots);
      rawDegree = res.value;
      omega = res.velocity;
    } else {
      // Look 5 终章收尾：11.15s 背面瞬切 -> 11.65s~13.433s 顺滑减速微漂收尾
      const finalKnots: Knot1D[] = [
        { t: 0.0, p: 180, v: 940 },
        { t: 0.50, p: 352, v: 22 },
        { t: dur, p: 372, v: 4 },
      ];
      const res = evalPiecewiseHermite(tau, finalKnots);
      rawDegree = res.value;
      omega = res.velocity;
    }
  }

  // 映射至 0..719 帧库索引：
  // 180°..719° 直接对应原生第一圈后半至第二圈末；720°..900° 无缝回绕至 0°..180°
  const wrapped = ((Math.round(rawDegree) % 720) + 720) % 720;
  const lookMeta = LOOKS_CONFIG[lookId - 1];

  // 水平旋转快门动态模糊（v1.1 克制快门柔边）：
  // 仅在高速鞭甩极窄窗口 (>260°/s) 轻度介入，峰值收紧至 2.1px，转身瞬切利落通透绝不糊成灰团
  const normBlur = clamp((Math.abs(omega) - 260) / (940 - 260), 0, 1);
  const horizontalBlurStdDev = Number((Math.pow(normBlur, 1.5) * 2.1).toFixed(2));

  return {
    lookId,
    framesDir: lookMeta.framesDir,
    degreeIndex: wrapped,
    rawDegree,
    angularVelocityDegPerSec: omega,
    horizontalBlurStdDev,
    cameraScale,
    enableColorReveal: f >= 130,
  };
}

export function headerSideToOffsetDeg(side: HeaderSide): number {
  switch (side) {
    case 'left':
      return 0;
    case 'top':
      return 90;
    case 'right':
      return 180;
    case 'bottom':
      return -90;
  }
}

export interface ActiveSwatchPose {
  key: string;
  lookId: number;
  cardIndex: number;
  code: string;
  hex: string;
  headerSide: HeaderSide;
  anchorXRef: number;
  midAngleRef: number;
  cx: number;
  cy: number;
  /** 世界坐标系下卡片动态倾角 */
  angleDeg: number;
  /** 叠加白头朝向偏置后的规范空间总旋转角（供 Layer 1 卡片与 Layer 3 clipPath 100% 同步共享！） */
  totalRotDeg: number;
  scale: number;
  /** 纵向高速冲刺动态模糊 stdDeviationY */
  blurY: number;
}

function computeSingleSwatchPose(
  lookId: number,
  cardIndex: number,
  cfg: SwatchItemConfig,
  tau: number,
  isFinal: boolean
): ActiveSwatchPose | null {
  // 三张卡错峰出膛：上卡提前在换装切点前约 0.18s 从底部色轮后方冲出，确保 f=cut 时刚好点亮裙摆下半截
  const stagger = cardIndex * 0.055;
  const t0 = -0.18 + stagger;
  const t1 = 0.42 + cardIndex * 0.045;
  const t2 = 1.32 + cardIndex * 0.035;
  const t3 = 1.98 + cardIndex * 0.045;

  if (tau < t0) return null;
  if (!isFinal && tau > t3) return null;

  // 中段缓漂速度：保持 -250 px/s（1080p 画幅）持续上浮 + ±21°/s 持续慢速自转，绝不刹死归零！
  const driftVy = -250;
  const midHalfSpanY = (driftVy * (t2 - t1)) / 2; // 约 -112.5px
  const yEnterEnd = cfg.anchorY - midHalfSpanY;   // ~ anchorY + 112.5
  const yDriftEnd = cfg.anchorY + midHalfSpanY;   // ~ anchorY - 112.5

  const driftOmega = cfg.spinDir * 21; // ±21°/s
  const midHalfSpanRot = (driftOmega * (t2 - t1)) / 2;
  const rotEnterEnd = cfg.midAngle - midHalfSpanRot;
  const rotDriftEnd = cfg.midAngle + midHalfSpanRot;

  let cy = cfg.anchorY;
  let vy = driftVy;
  let angleDeg = cfg.midAngle;
  let cx = cfg.anchorX;

  if (!isFinal) {
    const yKnots: Knot1D[] = [
      { t: t0, p: 2170, v: -2650 },
      { t: t1, p: yEnterEnd, v: driftVy },
      { t: t2, p: yDriftEnd, v: driftVy },
      { t: t3, p: -540, v: -3100 },
    ];
    const rotKnots: Knot1D[] = [
      { t: t0, p: cfg.midAngle - cfg.spinDir * 72, v: cfg.spinDir * 185 },
      { t: t1, p: rotEnterEnd, v: driftOmega },
      { t: t2, p: rotDriftEnd, v: driftOmega },
      { t: t3, p: cfg.midAngle + cfg.spinDir * 82, v: cfg.spinDir * 210 },
    ];
    const yRes = evalPiecewiseHermite(tau, yKnots);
    const rRes = evalPiecewiseHermite(tau, rotKnots);
    cy = yRes.value;
    vy = yRes.velocity;
    angleDeg = rRes.value;

    // 离场与入场叠加轻微 S 形横向灵动弧线
    if (tau > t2) {
      const uExit = clamp((tau - t2) / (t3 - t2), 0, 1);
      cx += cfg.spinDir * Math.sin(uExit * Math.PI) * 54;
    } else if (tau < t1) {
      const uIn = 1 - clamp((tau - t0) / (t1 - t0), 0, 1);
      cx -= cfg.spinDir * uIn * 36;
    }
  } else {
    // Look 5 终章特例：冲入展开后不再向上飞走，顺滑减速留在屏中微漂收尾
    const finalEnd = 2.30;
    const yKnots: Knot1D[] = [
      { t: t0, p: 2170, v: -2650 },
      { t: t1, p: cfg.anchorY + 58, v: -145 },
      { t: finalEnd, p: cfg.anchorY - 38, v: -18 },
    ];
    const rotKnots: Knot1D[] = [
      { t: t0, p: cfg.midAngle - cfg.spinDir * 72, v: cfg.spinDir * 185 },
      { t: t1, p: cfg.midAngle - cfg.spinDir * 6, v: cfg.spinDir * 12 },
      { t: finalEnd, p: cfg.midAngle + cfg.spinDir * 6, v: cfg.spinDir * 3 },
    ];
    const yRes = evalPiecewiseHermite(tau, yKnots);
    const rRes = evalPiecewiseHermite(tau, rotKnots);
    cy = yRes.value;
    vy = yRes.velocity;
    angleDeg = rRes.value;
  }

  const speedAbs = Math.abs(vy);
  // v1.1 克制纵向快门模糊：中段缓漂绝对 0px 锐利，高速进出峰值收轻至 4.8px（锯齿边清晰利落）
  const normSwatchBlur = clamp((speedAbs - 650) / (2800 - 650), 0, 1);
  const blurY = Number((Math.pow(normSwatchBlur, 1.15) * 4.8).toFixed(2));
  const totalRotDeg = angleDeg + headerSideToOffsetDeg(cfg.headerSide);

  return {
    key: `look${lookId}_card${cardIndex}`,
    lookId,
    cardIndex,
    code: cfg.code,
    hex: cfg.hex,
    headerSide: cfg.headerSide,
    anchorXRef: cfg.anchorX,
    midAngleRef: cfg.midAngle,
    cx,
    cy,
    angleDeg,
    totalRotDeg,
    scale: 1,
    blurY,
  };
}

/**
 * 获取当前帧所有在场色卡姿态（下卡在底、中卡居中、上卡在顶，支持跨小节提前探头无缝衔接）
 */
export function getActiveSwatches(frame: number): ActiveSwatchPose[] {
  const fps = VIDEO_SPEC.fps;
  const f = clamp(frame, 0, VIDEO_SPEC.durationInFrames - 1);
  const active: ActiveSwatchPose[] = [];

  for (const sec of SECTION_BOUNDS) {
    const tau = (f - sec.startFrame) / fps;
    if (tau < -0.25 || (!sec.isFinal && tau > 2.15)) {
      continue;
    }
    const lookCfg = LOOKS_CONFIG[sec.lookId - 1];
    // 渲染叠放顺序：下卡 (2) -> 中卡 (1) -> 上卡 (0)，使 Z 字叠放层次立体自然
    for (const cardIdx of [2, 1, 0] as const) {
      const pose = computeSingleSwatchPose(
        sec.lookId,
        cardIdx,
        lookCfg.swatches[cardIdx],
        tau,
        sec.isFinal
      );
      if (pose) {
        active.push(pose);
      }
    }
  }

  return active;
}

export interface RainbowWheelState {
  centerX: number;
  centerY: number;
  angleDeg: number;
  angularVelocityDegPerSec: number;
  /** 开场巨扇阶段垫在黑白人物背后；沉底停靠后移至最前景遮住色卡出生点 */
  isForeground: boolean;
}

// 预积分 48 卡彩虹色轮平滑角速度表（240Hz 采样，确保位置与速度无限可导）
const WHEEL_TABLE_HZ = 240;
const WHEEL_TOTAL_STEPS = Math.ceil(14.0 * WHEEL_TABLE_HZ) + 2;
const CUT_TIMES_SEC = VIDEO_SPEC.cutFrames.map((cf) => cf / VIDEO_SPEC.fps);

function evalWheelOmegaAtTime(tSec: number): number {
  const baseOmega = 16.0; // 常态慢速顺时针旋转 16°/s
  let burst = 0;
  for (const tc of CUT_TIMES_SEC) {
    const dt = tSec - tc;
    // 在每个换装峰值处与人物 720° 鞭甩同频共振飙升
    burst += 420.0 * Math.exp(-(dt * dt) / (2 * 0.22 * 0.22));
  }
  return baseOmega + burst;
}

const WHEEL_ANGLES_DEG: Float64Array = (() => {
  const arr = new Float64Array(WHEEL_TOTAL_STEPS);
  arr[0] = -8.0;
  const dt = 1.0 / WHEEL_TABLE_HZ;
  for (let i = 1; i < WHEEL_TOTAL_STEPS; i++) {
    const tPrev = (i - 1) * dt;
    const tCur = i * dt;
    const wMid = evalWheelOmegaAtTime(0.5 * (tPrev + tCur));
    arr[i] = arr[i - 1] + wMid * dt;
  }
  return arr;
})();

export function getRainbowWheelState(frame: number): RainbowWheelState {
  const f = clamp(frame, 0, VIDEO_SPEC.durationInFrames - 1);
  const tSec = f / VIDEO_SPEC.fps;

  // 0.00s~1.65s (f=0..99) 巨型扇面占下半屏；1.65s~2.25s (f=99..135) 平滑沉底停靠露底边 ~11% 拱弧
  const sinkProgress = smootherstep(99, 135, f);
  const centerY = 2190 + (3025 - 2190) * sinkProgress;

  const idxFloat = tSec * WHEEL_TABLE_HZ;
  const idx0 = clamp(Math.floor(idxFloat), 0, WHEEL_TOTAL_STEPS - 2);
  const frac = idxFloat - idx0;
  const angleDeg =
    WHEEL_ANGLES_DEG[idx0] * (1 - frac) + WHEEL_ANGLES_DEG[idx0 + 1] * frac;
  const angularVelocityDegPerSec = evalWheelOmegaAtTime(tSec);

  return {
    centerX: VIDEO_SPEC.width / 2,
    centerY,
    angleDeg,
    angularVelocityDegPerSec,
    isForeground: f >= 125,
  };
}
