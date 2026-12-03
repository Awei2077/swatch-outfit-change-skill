import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame } from 'remotion';
import { CharacterLayer } from './components/CharacterLayer';
import {
  ClothRevealClipDefs,
  SwatchBackdropLayer,
} from './components/FabricSwatch';
import { RainbowFanWheel } from './components/RainbowFanWheel';
import { VIDEO_SPEC } from './config/looksConfig';
import {
  getActiveSwatches,
  getCharacterState,
  getRainbowWheelState,
} from './math/motionCurves';

const CLOTH_MASK_ID = 'swatch-cloth-only-reveal-mask';

/**
 * 《色卡变装》1080×1920 @ 60fps 四层精确遮罩主合成组件
 *
 * 合成栈：
 * - 画布底色：#FDFDFD 高级杂志纯白底
 * - 开场巨扇期 (f < 125)：48 卡巨型彩虹扇面垫在黑白人物背后，不触发彩色遮罩
 * - Layer 1：背后三张完整锯齿边棉布色卡（含纯白 PANTONE® 纸质标签头 + 棉布编织肌理 + 柔和悬浮投影）
 * - Layer 2：去色黑白人物层（grayscale(100%) contrast(1.06) + 随角速度自动水平快门模糊）
 * - Layer 3：局部显色原彩人物层（SVG clipPath 严格仅含三张色卡「纯彩色锯齿棉布路径」，物理排除白色标签头！）
 * - Layer 4：前景底部停靠态 48 卡彩虹色轮（遮住色卡出生点，换装峰值叠加切向圆弧旋转动态模糊）
 */
export const SwatchOutfitsComp: React.FC = () => {
  const frame = useCurrentFrame();

  const charState = getCharacterState(frame);
  const activeSwatches = getActiveSwatches(frame);
  const wheelState = getRainbowWheelState(frame);

  const showColorLayer = charState.enableColorReveal && activeSwatches.length > 0;

  return (
    <AbsoluteFill style={{ backgroundColor: VIDEO_SPEC.canvasBg, overflow: 'hidden' }}>
      {/* 卡点原声轨（48kHz 立体声） */}
      <Audio src={staticFile(VIDEO_SPEC.audioSrc)} />

      {/* 开场阶段 (0.00s~2.08s)：巨型 48 卡彩虹扇面位于黑白人物正后方 */}
      {!wheelState.isForeground && <RainbowFanWheel state={wheelState} />}

      {/* Layer 1：背后三张完整锯齿边棉布色卡（含白色标签头 + 悬浮投影） */}
      <SwatchBackdropLayer swatches={activeSwatches} />

      {/* Layer 2：去色黑白人物基底（始终完整渲染，承接无色卡区与色卡白头区） */}
      <CharacterLayer state={charState} mode="grayscale" />

      {/* Layer 3：局部显色全彩人物遮罩层（灵魂细节：clipPath 内严格只放纯彩色锯齿棉布区，不含白色标签头！） */}
      {showColorLayer && (
        <>
          <ClothRevealClipDefs clipId={CLOTH_MASK_ID} swatches={activeSwatches} />
          <CharacterLayer
            state={charState}
            mode="color"
            clipPathId={CLOTH_MASK_ID}
          />
        </>
      )}

      {/* Layer 4：前景底部 48 卡彩虹色轮（停靠底部露 ~11% 拱弧，遮住色卡底部冲出点） */}
      {wheelState.isForeground && <RainbowFanWheel state={wheelState} />}
    </AbsoluteFill>
  );
};
