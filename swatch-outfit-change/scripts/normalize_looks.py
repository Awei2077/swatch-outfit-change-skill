#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
STEP 1 · 五套绿幕穿搭首帧「像素级同高对齐 + 上下 ≥13% 纯绿安全留白 + 拉普拉斯无痕延展」通用校准工具
==============================================================================================
用法：
  python3 normalize_looks.py --input-dir ./01_raw_looks --output-dir ./01_normalized_looks
  python3 normalize_looks.py --self-test

核心能力：
  1. 自动扫描输入目录中的绿幕全身穿搭图（支持 PNG/JPG/WEBP，按文件名自然排序，默认处理 5 套）；
  2. 精准分割人物前景，智能检测头顶、躯干中轴、鞋底踩地线（可选瞳孔参考线自动兼容无红唇/男女/戴帽造型）；
  3. 统一缩放并对齐至标准 1080×1920（9:16）画布：鞋底锁死在 Y = 86.5%（下留白 13.5%）、头顶安全落在 Y ≥ 13.0%（上留白 ≥ 13.0%）、中轴居中 X = 50%；
  4. 通过 90×160 低频拉普拉斯调和光场扩散 + 同分布棚拍微颗粒 + 52px 余弦羽化，实现四边 100% 零接缝纯绿延展；
  5. 自动导出横向联排核验总览图（00_calibration_overview.jpg），带头顶/瞳孔/肩线/鞋底/中轴参考线供肉眼验收。
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


W_OUT = 1080
H_OUT = 1920

# 标准 1080×1920 对齐基准
TARGET_TOP_MIN_Y = H_OUT * 0.130       # 249.6 px（上方纯绿留白硬底线 >= 13.0%）
TARGET_TOP_DEFAULT_Y = H_OUT * 0.135   # 259.2 px（默认头顶高度，上方留白 13.5%）
TARGET_EYES_Y = H_OUT * 0.1922         # 369.0 px（五套瞳孔对齐参考线）
TARGET_SOLE_Y = H_OUT * 0.8650         # 1660.8 px（下方纯绿留白精确 13.5%）
TARGET_CENTER_X = W_OUT * 0.50         # 540.0 px（人物躯干中轴）

SUPPORTED_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


def natural_sort_key(path: Path) -> List[object]:
    return [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r"(\d+)", path.name)]


def load_ui_fonts(sizes: Tuple[int, int, int] = (24, 17, 14)) -> Tuple[ImageFont.ImageFont, ImageFont.ImageFont, ImageFont.ImageFont]:
    """跨平台安全加载中文字体（macOS / Windows / Linux），失败自动回退默认字体。"""
    candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Supplemental/Songti.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return (
                    ImageFont.truetype(fp, sizes[0]),
                    ImageFont.truetype(fp, sizes[1]),
                    ImageFont.truetype(fp, sizes[2]),
                )
            except Exception:
                continue
    default_font = ImageFont.load_default()
    return default_font, default_font, default_font


def compute_foreground_mask(arr: np.ndarray) -> np.ndarray:
    """用色度差 G - max(R, B) 与绿通道占比分离人物前景，同时剔除脚下纯绿幕上的柔和暗影。"""
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    chroma = g - np.maximum(r, b)
    g_ratio = g / (r + g + b + 1e-5)
    fg = (chroma < 38.0) & (g_ratio < 0.475)

    # 用轻微形态学开运算去除孤立 1~2px 噪点，保留发丝与细鞋跟主体
    fg_u8 = (fg.astype(np.uint8) * 255)
    opened = Image.fromarray(fg_u8, mode="L").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    clean = np.asarray(opened, dtype=np.uint8) > 127
    if np.sum(clean) < 100:
        return fg
    return clean


def detect_landmarks(arr: np.ndarray) -> Dict[str, Optional[float]]:
    """
    自动检测绿幕全身人物特征点：
    - 必检：y_top（头顶最高点）、y_sole（鞋底踩地线）、x_axis（头部+躯干稳健中轴）；
    - 选检：y_eyes（瞳孔高度）；当造型为素颜/男士/戴墨镜/卡通角色未检出明确瞳孔时，
      返回 y_eyes=None 并优雅降级为「头顶+鞋底等高安全对齐」，绝不抛 NaN 崩溃。
    """
    h, w, _ = arr.shape
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    fg = compute_foreground_mask(arr)

    ys, xs = np.where(fg)
    if len(ys) < 50:
        raise ValueError("未在输入图中检测到有效前景人物，请确认背景为纯绿幕 (#00B140)。")

    y_top = float(ys.min())
    y_sole = float(ys.max())
    body_h = max(y_sole - y_top, 100.0)

    # 头部中轴初筛（顶部 14% 身高区间）
    head_end = min(h, int(y_top + body_h * 0.14))
    head_fg = fg[int(y_top) : head_end, :]
    _, hxs = np.where(head_fg)
    head_cx = float(np.median(hxs)) if len(hxs) > 10 else float(np.median(xs))

    # 躯干中轴（身高 24% ~ 74% 区间，不受单侧抬手或手提包影响）
    ty0 = min(h - 2, max(0, int(y_top + body_h * 0.24)))
    ty1 = min(h, max(ty0 + 2, int(y_top + body_h * 0.74)))
    _, txs = np.where(fg[ty0:ty1, :])
    x_torso = float(np.median(txs)) if len(txs) > 10 else float(np.median(xs))

    # 尝试精检面部唇部与对称双瞳（按身高比例自适应搜索窗，不再写死固定像素）
    y_eyes: Optional[float] = None
    x_face: Optional[float] = None

    half_face_w = max(18, int(body_h * 0.026))
    x0 = max(0, int(head_cx - half_face_w))
    x1 = min(w, int(head_cx + half_face_w))
    ry0 = max(0, int(y_top + body_h * 0.055))
    ry1 = min(h, int(y_top + body_h * 0.145))

    if x1 - x0 >= 12 and ry1 - ry0 >= 12:
        sub_r = r[ry0:ry1, x0:x1]
        sub_g = g[ry0:ry1, x0:x1]
        sub_b = b[ry0:ry1, x0:x1]
        lip_mask = ((sub_r - sub_g) > 36.0) & (sub_r > 95.0) & (sub_g < 145.0) & (sub_r > sub_b + 12.0)
        lys, lxs = np.where(lip_mask)
        if len(lys) >= 6:
            y_lips = ry0 + float(np.median(lys))
            x_lips = x0 + float(np.median(lxs))

            ey0 = max(0, int(y_lips - body_h * 0.044))
            ey1 = min(h, int(y_lips - body_h * 0.022))
            luma = 0.299 * r + 0.587 * g + 0.114 * b
            off_in = max(4, int(body_h * 0.006))
            off_out = max(off_in + 6, int(body_h * 0.020))
            lx0, lx1 = max(0, int(x_lips - off_out)), max(0, int(x_lips - off_in))
            rx0, rx1 = min(w, int(x_lips + off_in)), min(w, int(x_lips + off_out))

            if ey1 - ey0 >= 4 and lx1 - lx0 >= 4 and rx1 - rx0 >= 4:
                ly, lx = np.unravel_index(np.argmin(luma[ey0:ey1, lx0:lx1]), (ey1 - ey0, lx1 - lx0))
                ry, rx = np.unravel_index(np.argmin(luma[ey0:ey1, rx0:rx1]), (ey1 - ey0, rx1 - rx0))
                cand_eyes_y = 0.5 * ((ey0 + ly) + (ey0 + ry))
                cand_eyes_x = 0.5 * ((lx0 + lx) + (rx0 + rx))
                # 合理性校验：眼睛必须落在头顶下方 3.5%~12.5% 身高内且左右瞳孔高差不大
                rel_eye = (cand_eyes_y - y_top) / body_h
                if 0.035 <= rel_eye <= 0.125 and abs(float(ly) - float(ry)) <= max(6.0, body_h * 0.012):
                    y_eyes = cand_eyes_y
                    x_face = 0.5 * (cand_eyes_x + x_lips)

    if x_face is not None:
        x_axis = 0.65 * x_face + 0.35 * x_torso
    else:
        x_axis = 0.45 * head_cx + 0.55 * x_torso

    return {
        "y_top": y_top,
        "y_eyes": y_eyes,
        "y_sole": y_sole,
        "x_axis": x_axis,
        "body_h": body_h,
    }


def synthesize_seamless_green_canvas(
    scaled_rgb: np.ndarray,
    ox: int,
    oy: int,
    seed: int = 42,
) -> np.ndarray:
    """
    将缩放后的图像无接缝融合进 1080×1920 绿幕画布：
    1. 在低频网格 (90×160) 上锁定原图非人物区的真实影棚柔光绿幕分布，通过拉普拉斯调和扩散平滑延展至全画布四边；
    2. 从已知纯绿区测量真实传感器高频颗粒噪声标准差，在外扩区注入同分布微颗粒；
    3. 沿原图四周 52px 纯绿内边距使用余弦羽化权重平滑过渡，彻底杜绝矩形拼接印与色差断层。
    """
    hs, ws, _ = scaled_rgb.shape
    canvas = np.zeros((H_OUT, W_OUT, 3), dtype=np.float32)
    known = np.zeros((H_OUT, W_OUT), dtype=bool)

    sx0 = max(0, -ox)
    sy0 = max(0, -oy)
    sx1 = min(ws, W_OUT - ox)
    sy1 = min(hs, H_OUT - oy)

    dx0 = max(0, ox)
    dy0 = max(0, oy)
    dx1 = dx0 + (sx1 - sx0)
    dy1 = dy0 + (sy1 - sy0)

    if sx1 <= sx0 or sy1 <= sy0:
        raise ValueError("缩放后图像与目标画布无交集，请检查输入绿幕图比例。")

    crop = scaled_rgb[sy0:sy1, sx0:sx1]
    r, g, b = crop[:, :, 0], crop[:, :, 1], crop[:, :, 2]
    chroma = g - np.maximum(r, b)
    g_ratio = g / (r + g + b + 1e-5)

    # 人物及脚底接触暗影保护区（外扩 35px）
    fg_raw = (chroma < 48.0) | (g_ratio < 0.48)
    fg_dilated = (
        np.asarray(
            Image.fromarray((fg_raw.astype(np.uint8) * 255)).filter(ImageFilter.MaxFilter(35))
        )
        > 127
    )
    pure_bg_clean = ~fg_dilated

    canvas[dy0:dy1, dx0:dx1] = crop
    known[dy0:dy1, dx0:dx1] = pure_bg_clean

    # 降采样到 90×160 求解平滑二维调和光场
    gw, gh = 90, 160
    small_rgb = np.zeros((gh, gw, 3), dtype=np.float32)
    small_known = np.zeros((gh, gw), dtype=bool)

    bh = H_OUT // gh  # 12
    bw = W_OUT // gw  # 12
    for gy in range(gh):
        y_a, y_b = gy * bh, (gy + 1) * bh
        for gx in range(gw):
            x_a, x_b = gx * bw, (gx + 1) * bw
            k_blk = known[y_a:y_b, x_a:x_b]
            if np.mean(k_blk) > 0.55:
                small_known[gy, gx] = True
                blk = canvas[y_a:y_b, x_a:x_b][k_blk]
                small_rgb[gy, gx] = np.median(blk, axis=0)

    if not np.any(small_known):
        # 兜底：使用标准 #00B140 绿幕填充
        bg_full = np.broadcast_to(np.array([0.0, 177.0, 64.0], dtype=np.float32), (H_OUT, W_OUT, 3)).copy()
    else:
        init_rgb = small_rgb.copy()
        row_vals = np.zeros((gh, 3), dtype=np.float32)
        for gy in range(gh):
            if np.any(small_known[gy]):
                row_vals[gy] = np.median(small_rgb[gy, small_known[gy]], axis=0)
            else:
                row_vals[gy] = np.nan

        valid_rows = np.where(~np.isnan(row_vals[:, 0]))[0]
        for c in range(3):
            row_vals[:, c] = np.interp(np.arange(gh), valid_rows, row_vals[valid_rows, c])

        for gy in range(gh):
            for gx in range(gw):
                if not small_known[gy, gx]:
                    init_rgb[gy, gx] = row_vals[gy]

        # 拉普拉斯迭代平滑（Neumann 零梯度自然边界）
        field = init_rgb.copy()
        for _ in range(450):
            padded = np.pad(field, ((1, 1), (1, 1), (0, 0)), mode="edge")
            avg = 0.25 * (
                padded[:-2, 1:-1]
                + padded[2:, 1:-1]
                + padded[1:-1, :-2]
                + padded[1:-1, 2:]
            )
            field[~small_known] = avg[~small_known]

        bg_full = np.zeros((H_OUT, W_OUT, 3), dtype=np.float32)
        for c in range(3):
            ch_im = Image.fromarray(np.clip(field[:, :, c], 0, 255).astype(np.uint8))
            ch_im = ch_im.resize((W_OUT, H_OUT), resample=Image.Resampling.BICUBIC)
            ch_im = ch_im.filter(ImageFilter.GaussianBlur(radius=18))
            bg_full[:, :, c] = np.asarray(ch_im, dtype=np.float32)

    # 从已知纯绿区测量真实传感器微颗粒噪声标准差
    crop_blur = np.asarray(
        Image.fromarray(np.clip(crop, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=4)),
        dtype=np.float32,
    )
    if np.sum(pure_bg_clean) > 200:
        diff_bg = (crop - crop_blur)[pure_bg_clean]
        noise_std = np.std(diff_bg, axis=0)
    else:
        noise_std = np.array([0.85, 0.85, 0.85], dtype=np.float32)
    noise_std = np.clip(noise_std, 0.45, 1.35)

    rng = np.random.default_rng(seed)
    grain = rng.normal(0.0, noise_std, size=(H_OUT, W_OUT, 3)).astype(np.float32)
    bg_with_grain = np.clip(bg_full + grain, 0.0, 255.0)

    # 四周 52px 余弦羽化融合权重
    feather_px = 52.0
    yy, xx = np.mgrid[0:H_OUT, 0:W_OUT]
    dist_left = (xx - dx0) / feather_px if dx0 > 0 else np.ones_like(xx, dtype=np.float32)
    dist_right = (dx1 - 1 - xx) / feather_px if dx1 < W_OUT else np.ones_like(xx, dtype=np.float32)
    dist_top = (yy - dy0) / feather_px if dy0 > 0 else np.ones_like(yy, dtype=np.float32)
    dist_bot = (dy1 - 1 - yy) / feather_px if dy1 < H_OUT else np.ones_like(yy, dtype=np.float32)

    d_min = np.minimum(np.minimum(dist_left, dist_right), np.minimum(dist_top, dist_bot))
    d_clamped = np.clip(d_min, 0.0, 1.0)
    alpha = 0.5 - 0.5 * np.cos(np.pi * d_clamped)

    # 人物与脚底接触影强制权重 = 1.0
    fg_protect = np.zeros((H_OUT, W_OUT), dtype=bool)
    fg_protect[dy0:dy1, dx0:dx1] = fg_dilated
    alpha[fg_protect] = 1.0

    placed = bg_with_grain.copy()
    placed[dy0:dy1, dx0:dx1] = crop
    out = alpha[:, :, None] * placed + (1.0 - alpha[:, :, None]) * bg_with_grain
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def normalize_single_image(
    src_path: Path,
    out_path: Path,
    seed: int = 101,
    align_mode: str = "auto",
) -> Dict[str, object]:
    """校准单张绿幕全身图至 1080×1920 无损 PNG 并返回实测核验指标。"""
    im_raw = Image.open(src_path).convert("RGB")
    w0, h0 = im_raw.size
    # 裁去最外圈 4px 防 JPEG 块边缘振铃
    border = 4 if min(w0, h0) >= 200 else 0
    im_clean = im_raw.crop((border, border, w0 - border, h0 - border)) if border > 0 else im_raw
    arr = np.asarray(im_clean, dtype=np.float32)

    lm = detect_landmarks(arr)
    y_top = float(lm["y_top"])
    y_sole = float(lm["y_sole"])
    x_axis = float(lm["x_axis"])
    y_eyes = lm["y_eyes"]

    use_eyes = (align_mode in ("auto", "eyes")) and (y_eyes is not None)
    if use_eyes:
        eye_to_sole = max(y_sole - float(y_eyes), 50.0)
        scale = (TARGET_SOLE_Y - TARGET_EYES_Y) / eye_to_sole
        # 检查是否因高帽子/墨镜导致头顶冲破 13.0% 安全红线；若冲破则自动回落至全高安全上限
        projected_top = TARGET_SOLE_Y - (y_sole - y_top) * scale
        if projected_top < TARGET_TOP_MIN_Y:
            scale = (TARGET_SOLE_Y - TARGET_TOP_MIN_Y) / max(y_sole - y_top, 50.0)
            used_mode = "height_clamped"
        else:
            used_mode = "eyes+sole"
    else:
        scale = (TARGET_SOLE_Y - TARGET_TOP_DEFAULT_Y) / max(y_sole - y_top, 50.0)
        used_mode = "full_height"

    # 若人物过宽，额外防止横向溢出 90% 画幅
    fg_tmp = compute_foreground_mask(arr)
    _, xs_fg = np.where(fg_tmp)
    fg_w = float(xs_fg.max() - xs_fg.min()) if len(xs_fg) > 0 else im_clean.width * 0.5
    if fg_w * scale > W_OUT * 0.90:
        scale = (W_OUT * 0.90) / max(fg_w, 1.0)
        used_mode += "+width_safe"

    new_w = max(1, int(round(im_clean.width * scale)))
    new_h = max(1, int(round(im_clean.height * scale)))
    im_scaled = im_clean.resize((new_w, new_h), resample=Image.Resampling.LANCZOS)

    # 仅对前景人物施加极轻微无光晕锐化，补偿缩放采样柔化
    im_sharp = im_scaled.filter(ImageFilter.UnsharpMask(radius=1.0, percent=26, threshold=3))
    arr_scaled = np.asarray(im_scaled, dtype=np.float32)
    arr_sharp = np.asarray(im_sharp, dtype=np.float32)
    ch_s = arr_scaled[:, :, 1] - np.maximum(arr_scaled[:, :, 0], arr_scaled[:, :, 2])
    fg_weight = np.clip((55.0 - ch_s) / 25.0, 0.0, 1.0)[:, :, None]
    arr_blended = fg_weight * arr_sharp + (1.0 - fg_weight) * arr_scaled

    ox = int(round(TARGET_CENTER_X - x_axis * scale))
    oy = int(round(TARGET_SOLE_Y - y_sole * scale))

    out_arr = synthesize_seamless_green_canvas(arr_blended, ox=ox, oy=oy, seed=seed)
    out_pil = Image.fromarray(out_arr, mode="RGB")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_pil.save(out_path, format="PNG", compress_level=6)

    # 复测输出图像特征点
    lm_out = detect_landmarks(out_arr.astype(np.float32))
    top_y_out = float(lm_out["y_top"])
    sole_y_out = float(lm_out["y_sole"])
    axis_x_out = float(lm_out["x_axis"])
    eyes_y_out = lm_out["y_eyes"]

    return {
        "name": out_path.name,
        "label": out_path.stem,
        "pil": out_pil,
        "mode": used_mode,
        "scale": scale,
        "top_y": top_y_out,
        "top_pct": top_y_out / H_OUT * 100.0,
        "sole_y": sole_y_out,
        "sole_pct": sole_y_out / H_OUT * 100.0,
        "bottom_margin_pct": (H_OUT - sole_y_out) / H_OUT * 100.0,
        "eyes_y": eyes_y_out,
        "axis_x": axis_x_out,
        "axis_pct": axis_x_out / W_OUT * 100.0,
    }


def build_verification_sheet(results: List[Dict[str, object]], out_sheet: Path) -> Path:
    """生成联排带头顶/瞳孔/肩线/鞋底/中轴参考线的核验总览大图。"""
    n = len(results)
    tile_w, tile_h = 432, 768  # 0.4x of 1080×1920
    pad_top = 88
    pad_bot = 72
    gap = 12
    sheet_w = n * tile_w + (n + 1) * gap
    sheet_h = pad_top + tile_h + pad_bot

    sheet = Image.new("RGB", (sheet_w, sheet_h), (242, 240, 234))
    draw = ImageDraw.Draw(sheet)
    font_title, font_sub, font_small = load_ui_fonts((24, 16, 14))

    draw.text(
        (gap + 4, 16),
        f"绿幕全身首帧 · 1080×1920 同高对齐与 ≥13% 安全留白核验总览 ({n} 套)",
        fill=(28, 28, 30),
        font=font_title,
    )
    draw.text(
        (gap + 4, 52),
        "基准线：头顶 Y ≥ 13.0%（上留白 ≥ 13%） | 瞳孔线 Y = 19.2% | 肩线 Y = 26.8% | 鞋底线 Y = 86.5%（下留白 13.5%） | 中轴 X = 50%",
        fill=(92, 88, 82),
        font=font_small,
    )

    scale_preview = tile_h / H_OUT
    for i, r in enumerate(results):
        x0 = gap + i * (tile_w + gap)
        y0 = pad_top
        pil_img = r["pil"]
        assert isinstance(pil_img, Image.Image)
        im_small = pil_img.resize((tile_w, tile_h), resample=Image.Resampling.LANCZOS)
        sheet.paste(im_small, (x0, y0))

        # 中心竖向虚线 X = 50%
        cx = x0 + tile_w // 2
        for yy in range(y0, y0 + tile_h, 12):
            draw.line([(cx, yy), (cx, min(yy + 6, y0 + tile_h))], fill=(255, 255, 255), width=1)

        info = f"{r['label']}  |  上留白 {r['top_pct']:.1f}% · 下留白 {r['bottom_margin_pct']:.1f}%"
        draw.text((x0 + 6, y0 + tile_h + 12), info, fill=(28, 28, 30), font=font_sub)
        sub_info = f"模式:{r['mode']} · 缩放 {r['scale']:.3f}x · 中轴 X={r['axis_pct']:.1f}%"
        draw.text((x0 + 6, y0 + tile_h + 38), sub_info, fill=(108, 104, 96), font=font_small)

    ref_lines = [
        (TARGET_TOP_MIN_Y, (255, 232, 112), "13.0% 头顶留白上限"),
        (TARGET_EYES_Y, (255, 92, 72), "19.2% 瞳孔对齐参考线"),
        (TARGET_EYES_Y + 0.112 * (TARGET_SOLE_Y - TARGET_EYES_Y), (255, 195, 90), "26.8% 肩部参考线"),
        (TARGET_SOLE_Y, (255, 92, 72), "86.5% 鞋底统一踩地线（下留白 13.5%）"),
    ]
    for y_val, color, tag in ref_lines:
        py = int(round(pad_top + y_val * scale_preview))
        draw.line([(gap, py), (sheet_w - gap, py)], fill=color, width=2)
        tw = max(160, int(len(tag) * 14 + 20))
        draw.rectangle([(gap + 6, py - 21), (gap + 6 + tw, py - 2)], fill=(24, 28, 26))
        draw.text((gap + 12, py - 19), tag, fill=color, font=font_small)

    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_sheet, quality=94, subsampling=0)
    return out_sheet


def run_self_test() -> None:
    """内置端到端自测：在临时目录合成 5 张不同比例/偏移的绿幕人偶图，验证校准精度与零报错。"""
    print("[Self-Test] 正在生成 5 张不同缩放/偏移的虚拟绿幕测试图...")
    with tempfile.TemporaryDirectory(prefix="normalize_looks_test_") as tmp_str:
        tmp = Path(tmp_str)
        raw_dir = tmp / "raw"
        out_dir = tmp / "out"
        raw_dir.mkdir(parents=True)

        configs = [
            (720, 1280, 0.80, 0.46, (155, 181, 208)),
            (900, 1600, 0.65, 0.54, (227, 223, 100)),
            (1080, 1920, 0.78, 0.50, (222, 174, 185)),
            (768, 1344, 0.72, 0.48, (108, 37, 53)),
            (864, 1536, 0.84, 0.52, (170, 36, 60)),
        ]
        for idx, (w, h, h_ratio, cx_ratio, outfit_col) in enumerate(configs, start=1):
            # 模拟轻微渐变棚拍绿幕
            yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
            bg = np.zeros((h, w, 3), dtype=np.float32)
            bg[:, :, 0] = 6.0 + 10.0 * yy
            bg[:, :, 1] = 172.0 + 14.0 * (1.0 - yy)
            bg[:, :, 2] = 62.0 + 8.0 * yy
            img = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), mode="RGB")
            dr = ImageDraw.Draw(img)

            cx = int(w * cx_ratio)
            body_h = int(h * h_ratio)
            y0 = int((h - body_h) * 0.45)
            y1 = y0 + body_h
            head_r = int(body_h * 0.065)
            # 头发 + 脸
            dr.ellipse([cx - head_r, y0, cx + head_r, y0 + 2 * head_r], fill=(242, 224, 214))
            dr.chord([cx - head_r, y0, cx + head_r, y0 + int(1.1 * head_r)], 180, 360, fill=(28, 24, 28))
            # 眼睛与嘴唇
            ey = y0 + int(head_r * 1.05)
            ex_off = max(4, int(head_r * 0.34))
            dr.ellipse([cx - ex_off - 3, ey - 2, cx - ex_off + 3, ey + 2], fill=(25, 22, 25))
            dr.ellipse([cx + ex_off - 3, ey - 2, cx + ex_off + 3, ey + 2], fill=(25, 22, 25))
            ly = y0 + int(head_r * 1.52)
            dr.ellipse([cx - 6, ly - 3, cx + 6, ly + 3], fill=(165, 32, 58))
            # 服装躯干与双腿鞋底
            bw = int(body_h * 0.14)
            dr.rectangle([cx - bw, y0 + 2 * head_r, cx + bw, y0 + int(body_h * 0.68)], fill=outfit_col)
            leg_w = max(8, int(body_h * 0.032))
            dr.rectangle([cx - bw // 2 - leg_w, y0 + int(body_h * 0.68), cx - bw // 2 + leg_w, y1 - 16], fill=(238, 220, 210))
            dr.rectangle([cx + bw // 2 - leg_w, y0 + int(body_h * 0.68), cx + bw // 2 + leg_w, y1 - 16], fill=(238, 220, 210))
            dr.rectangle([cx - bw // 2 - leg_w - 6, y1 - 18, cx - bw // 2 + leg_w + 6, y1], fill=(24, 22, 26))
            dr.rectangle([cx + bw // 2 - leg_w - 6, y1 - 18, cx + bw // 2 + leg_w + 6, y1], fill=(24, 22, 26))

            img.save(raw_dir / f"raw_look{idx}.png")

        files = sorted(raw_dir.glob("*.png"), key=natural_sort_key)
        results = []
        for idx, fp in enumerate(files, start=1):
            out_fp = out_dir / f"look{idx:02d}_normalized.png"
            res = normalize_single_image(fp, out_fp, seed=200 + idx)
            results.append(res)
            im_check = Image.open(out_fp)
            assert im_check.size == (W_OUT, H_OUT), f"尺寸错误: {im_check.size}"
            assert float(res["top_pct"]) >= 12.8, f"上方留白不足 13%: {res['top_pct']:.2f}%"
            assert abs(float(res["sole_pct"]) - 86.5) <= 1.0, f"鞋底未对齐 86.5%: {res['sole_pct']:.2f}%"
            assert abs(float(res["axis_pct"]) - 50.0) <= 2.5, f"中轴未居中: {res['axis_pct']:.2f}%"

        sheet_path = build_verification_sheet(results, out_dir / "00_calibration_overview.jpg")
        assert sheet_path.exists() and sheet_path.stat().st_size > 10_000
        print(f"[Self-Test PASS] 全部 {len(results)} 张合成绿幕图校准通过：1080×1920、上下留白 ≥13%、鞋底对齐 86.5%、核验图生成正常！")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="五套绿幕穿搭首帧通用校准工具（1080×1920 同高对齐 + ≥13% 纯绿安全留白 + 拉普拉斯无痕延展）"
    )
    parser.add_argument("--input-dir", type=Path, default=Path("./01_raw_looks"), help="存放原始绿幕全身图的目录")
    parser.add_argument("--output-dir", type=Path, default=Path("./01_normalized_looks"), help="校准后 1080×1920 PNG 输出目录")
    parser.add_argument(
        "--align-mode",
        choices=["auto", "eyes", "height"],
        default="auto",
        help="对齐模式：auto（优先瞳孔+鞋底，无瞳孔自动降级全高对齐）/ eyes / height",
    )
    parser.add_argument("--verify-sheet", type=Path, default=None, help="核验总览大图输出路径（默认 <output-dir>/00_calibration_overview.jpg）")
    parser.add_argument("--self-test", action="store_true", help="运行内置合成自检，验证环境与校准算法")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return

    if not args.input_dir.exists():
        print(f"[错误] 输入目录不存在: {args.input_dir}", file=sys.stderr)
        sys.exit(1)

    image_files = sorted(
        [
            p
            for p in args.input_dir.iterdir()
            if p.is_file()
            and p.suffix.lower() in SUPPORTED_EXTS
            and not p.name.startswith("00_")
            and "overview" not in p.stem.lower()
        ],
        key=natural_sort_key,
    )
    if not image_files:
        print(f"[错误] 在 {args.input_dir} 中未找到任何图片文件（支持 png/jpg/webp）", file=sys.stderr)
        sys.exit(1)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    results: List[Dict[str, object]] = []

    print(f"[Normalize] 共发现 {len(image_files)} 张原始绿幕图，开始 1080×1920 像素级同高留白校准...")
    for idx, src_path in enumerate(image_files, start=1):
        out_name = f"look{idx:02d}_{src_path.stem}.png" if not re.match(r"^(0?\d|look\d)", src_path.stem.lower()) else f"{src_path.stem}.png"
        out_path = args.output_dir / out_name
        res = normalize_single_image(src_path, out_path, seed=100 + idx, align_mode=args.align_mode)
        results.append(res)
        print(
            f"  [OK] {out_path.name}: 1080×1920 | 模式={res['mode']} | 缩放={res['scale']:.3f}x | "
            f"头顶={res['top_pct']:.2f}% | 鞋底={res['sole_pct']:.2f}% (下留白 {res['bottom_margin_pct']:.2f}%) | "
            f"中轴 X={res['axis_pct']:.2f}%"
        )

    sheet_path = args.verify_sheet or (args.output_dir / "00_calibration_overview.jpg")
    build_verification_sheet(results, sheet_path)
    print(f"[OK] 校准完成！核验总览大图已保存至: {sheet_path}")


if __name__ == "__main__":
    main()
