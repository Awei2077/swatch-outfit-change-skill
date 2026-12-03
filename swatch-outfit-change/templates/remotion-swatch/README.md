# 色卡变装 Remotion 渲染工程模板（v1.1）

> 规格：`1080 × 1920 @ 60fps` · `13.433s`（`806` 帧）· 四层精确棉布遮罩 + 48 卡全光谱彩虹色轮 + 克制旋转动态模糊。

## 必备目录（运行前自动生成或手动放入）

- `public/frames/look1/deg_000.png ~ deg_719.png`（一直到 `look5/`，由 `process_greenscreen_720.py` 生成）
- `public/audio/bgm.wav`（默认由 `gen_demo_beat.py` 生成 108.1 BPM 免版权卡点节拍；若改用自己的 `bgm.mp3`，把 `src/config/looksConfig.ts` 中的 `audioSrc` 改为 `'audio/bgm.mp3'` 即可）

## 渲染命令

```bash
# 1. 安装依赖（首次运行）
npm install

# 2. 类型自检
npm run typecheck

# 3. 预览调试（可选）
npm run studio

# 4. 正式导出 1080×1920 @ 60fps 高清成片（输出至 out/swatch_outfits_1080p60.mp4）
npm run render
```

## 自定义配色与色号

打开 `src/config/looksConfig.ts`，修改 `LOOKS_CONFIG` 中 5 套穿搭各自的 3 张色卡 `hex` 色值与 `code`（`PANTONE® TCX` 色号），保存后重新 `npm run render` 即可实时生效。
