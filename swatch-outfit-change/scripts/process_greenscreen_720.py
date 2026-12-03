#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
STEP 3B · 绿幕 720° 精抠、眨眼平滑、水平稳像归一化与 0°..719° 相位重采样脚本
==============================================================================
输入：02_green_videos/look1.mp4 ~ look5.mp4（720° 顺时针子弹时间环绕绿幕视频）
输出：public/frames/look{1..5}/deg_000.png ~ deg_719.png（1080×1920 RGBA 透明 PNG）

核心能力：
1. 两级去绿反光精抠（HSV 色相窗 + G - max(R,B) 软 Alpha + 背景反预乘去灰白边 + 全域与下半身地板反光两级 Despill，
   保护发丝/鹅黄/纯白蕾丝不被抠穿、黑丝自然透肉不泛绿）；
2. 自动检测偶发眨眼/单帧跳变窗口并双向插值平滑修复；
3. 躯干水平稳像 + 有效单向区间身高归一化 + 脚底高度统一对齐；
4. 支持 --phase-json 精确标定（兼容 reuse_0_180_from_360_540 自动剔除 Google Flow 前 2~3 秒折返段）；
5. 支持 --qa-dir 导出 5 套 200% 局部放大抠图质检图（纯白底检发丝/衣物/鞋底）；
6. 支持 --gen-placeholder 一键生成 5 套透明测试人形帧，真视频到位前即可跑通 Remotion 全流程。
"""

from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


# 5 套穿搭占位测试配色
LOOK_PALETTES = {
    1: {
        "name": "Look 1 · 法式粉蓝蕾丝",
        "top": (155, 181, 208),      # 雾霾粉蓝开衫 #9BB5D0
        "inner": (246, 241, 232),    # 蝴蝶结白衬衫
        "bottom": (240, 228, 209),   # 奶油白蕾丝长裙 #F0E4D1
        "bag": (156, 117, 87),       # 摩卡棕腋下包 #9C7557
        "socks": (242, 236, 224),
        "shoes": (26, 24, 28),       # 黑漆皮玛丽珍
        "accent": (244, 239, 230),   # 头顶米白墨镜
        "skirt_len": 0.74,
        "pose": "bag_left",
    },
    2: {
        "name": "Look 2 · 撞色鹅黄梅子紫",
        "top": (227, 223, 100),      # 鹅黄针织马甲 #E3DF64
        "inner": (193, 182, 216),    # 丁香浅紫衬衫 #C1B6D8
        "bottom": (112, 69, 125),    # 深梅子紫开叉裙 #70457D
        "bag": (98, 54, 114),        # 深紫手提小方包
        "socks": (196, 180, 218),
        "shoes": (96, 36, 68),       # 酒红紫玛丽珍
        "accent": (212, 222, 84),    # 嫩黄绿丝巾
        "skirt_len": 0.68,
        "pose": "slit_skirt",
    },
    3: {
        "name": "Look 3 · 日系复古格纹学院",
        "top": (222, 174, 185),      # 茱萸柔粉针织背心 #DEAEB9
        "inner": (238, 229, 212),    # 暖杏奶油高领衫 #EEE5D4
        "bottom": (184, 156, 146),   # 棕粉米格纹长裙
        "bag": (174, 128, 88),       # 焦糖小熊斜挎包 #AE8058
        "socks": (32, 30, 34),
        "shoes": (158, 112, 74),     # 焦糖麂皮乐福鞋
        "accent": (240, 232, 216),   # 米白针织贝雷帽
        "skirt_len": 0.75,
        "pose": "crossbody_bear",
    },
    4: {
        "name": "Look 4 · 美式复古酒红丹宁",
        "top": (108, 37, 53),        # 勃艮第酒红开衫 #6C2535
        "inner": (177, 193, 216),    # 冰川浅蓝条纹衫 #B1C1D8
        "bottom": (85, 110, 140),    # 水洗丹宁五分裤 #556E8C
        "bag": (62, 86, 122),        # 深蓝腋下包
        "socks": (236, 230, 214),
        "shoes": (84, 58, 44),       # 深棕麂皮德比鞋
        "accent": (122, 78, 52),     # 棕色皮带
        "skirt_len": 0.50,
        "pose": "denim_shorts",
    },
    5: {
        "name": "Look 5 · 甜酷红心泡芙袖",
        "top": (242, 235, 222),      # 奶油白泡芙袖毛衣
        "inner": (68, 68, 72),       # 千鸟格拼接长袖
        "bottom": (30, 28, 34),      # 黑色高腰A字短裙
        "bag": (135, 106, 164),      # 鸢尾兰紫手提箱 #876AA4
        "socks": (42, 38, 44),       # 透肉黑丝
        "shoes": (22, 20, 24),       # 黑色厚底玛丽珍
        "accent": (170, 36, 60),     # 探戈深绯红爱心 #AA243C
        "skirt_len": 0.56,
        "pose": "puff_heart",
    },
}


# ---------------------------------------------------------------------------
# 1. 视频解码（ffmpeg rawvideo 管道，免 OpenCV 依赖）
# ---------------------------------------------------------------------------

def probe_video(video_path: Path) -> Tuple[int, int, float, int]:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,nb_frames,duration",
        "-of", "json",
        str(video_path),
    ]
    out = subprocess.check_output(cmd, text=True)
    info = json.loads(out)["streams"][0]
    w = int(info["width"])
    h = int(info["height"])
    num, den = info.get("r_frame_rate", "30/1").split("/")
    fps = float(num) / max(float(den), 1.0)
    nb = int(info.get("nb_frames") or round(float(info.get("duration", 10.0)) * fps))
    return w, h, fps, nb


def decode_video_rgb(video_path: Path) -> Tuple[List[np.ndarray], float]:
    w, h, fps, _ = probe_video(video_path)
    cmd = [
        "ffmpeg",
        "-v", "error",
        "-i", str(video_path),
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    frame_bytes = w * h * 3
    frames: List[np.ndarray] = []
    assert proc.stdout is not None
    while True:
        buf = proc.stdout.read(frame_bytes)
        if len(buf) < frame_bytes:
            break
        arr = np.frombuffer(buf, dtype=np.uint8).reshape((h, w, 3)).copy()
        frames.append(arr)
    proc.wait()
    if not frames:
        raise RuntimeError(f"未能从视频解码出任何帧: {video_path}")
    return frames, fps


# ---------------------------------------------------------------------------
# 2. 高精度 HSV + G-max(R,B) 软抠像 + 背景反预乘 + 边缘 Despill
# ---------------------------------------------------------------------------

def rgb_to_hue_deg_and_sat(rgb_f: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """输入 float32 RGB [0..255]，返回 Hue [0..360) 与 Saturation [0..1]。"""
    r = rgb_f[..., 0]
    g = rgb_f[..., 1]
    b = rgb_f[..., 2]
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    delta = cmax - cmin
    sat = np.where(cmax > 1.0, delta / np.maximum(cmax, 1.0), 0.0)

    hue = np.zeros_like(cmax, dtype=np.float32)
    mask = delta > 1e-3
    m_r = mask & (cmax == r)
    m_g = mask & (cmax == g) & (~m_r)
    m_b = mask & (~m_r) & (~m_g)

    hue[m_r] = (60.0 * ((g[m_r] - b[m_r]) / delta[m_r])) % 360.0
    hue[m_g] = 60.0 * (((b[m_g] - r[m_g]) / delta[m_g]) + 2.0)
    hue[m_b] = 60.0 * (((r[m_b] - g[m_b]) / delta[m_b]) + 4.0)
    return hue, sat


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(edge1 - edge0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def chroma_key_and_despill(
    rgb: np.ndarray,
    clip_black: float = 0.12,
    clip_white: float = 0.76,
    despill_strength: float = 0.96,
) -> np.ndarray:
    """
    高精度绿幕抠像与全域+地板反光溢绿消除（v2 精调版）：
    - 逐行提取左右边缘绿幕参考色 B_ref(y)，自适应地面暗绿环境遮蔽；
    - HSV 色相门控（保护 Hue≈48° 且 R>G 的鹅黄针织衫与低饱和纯白蕾丝）× 归一化 G - max(R,B) 软遮罩；
    - 边缘半透明像素执行背景绿反预乘（Unpremultiply），消除黑发丝灰白亮边；
    - 两级 Despill：
      1) 全画幅严格清除所有 G > max(R, B) 的绿色溢出（Hue 60°..172°），零伤鹅黄马甲（R>G）；
      2) 下半身地板绿反光区（y > 0.56*H）额外清除混入白裙/白袜/肤色/黑丝的暖黄绿反光，
         使白蕾丝与白袜还原纯净奶油白、Look 5 半透明黑丝还原自然透肉炭黑肤色。
    """
    h, w, _ = rgb.shape
    rgb_f = rgb.astype(np.float32)
    r = rgb_f[..., 0]
    g = rgb_f[..., 1]
    b = rgb_f[..., 2]

    # 1) 逐行采样左右两侧 5% 边缘作为局部绿幕参考色 B_ref(y, 3)
    margin_w = max(4, int(w * 0.05))
    border_strip = np.concatenate([rgb_f[:, :margin_w, :], rgb_f[:, w - margin_w :, :]], axis=1)
    bg_row_rgb = np.median(border_strip, axis=1)  # (H, 3)
    kernel_len = max(5, (h // 40) | 1)
    pad = kernel_len // 2
    bg_pad = np.pad(bg_row_rgb, ((pad, pad), (0, 0)), mode="edge")
    bg_smooth = np.empty_like(bg_row_rgb)
    for c in range(3):
        bg_smooth[:, c] = np.convolve(bg_pad[:, c], np.ones(kernel_len) / kernel_len, mode="valid")

    bg_ref = bg_smooth[:, None, :]  # (H, 1, 3)
    k_bg = np.maximum(bg_ref[..., 1] - np.maximum(bg_ref[..., 0], bg_ref[..., 2]), 26.0)

    # 2) 色相窗与绿度超量计算
    hue, sat = rgb_to_hue_deg_and_sat(rgb_f)
    # 鹅黄 Hue ≈ 48° 且 R > G；绿幕 Hue ≈ 135°~155°：80°~98° 平滑起跳，确保鹅黄 100% 安全，同时抠净腋下细绿缝
    hue_gate = smoothstep(80.0, 98.0, hue) * (1.0 - smoothstep(158.0, 176.0, hue))
    sat_gate = smoothstep(0.09, 0.22, sat)

    green_excess = g - np.maximum(r, b)
    bg_ness = hue_gate * sat_gate * np.clip(green_excess / k_bg, 0.0, 1.25)

    # 脚底与腋下暗绿阴影兜底：若像素暗但仍明显偏纯绿（Hue > 92° 且 G 比 max(R,B) 高 12 以上）
    dark_green = (
        smoothstep(88.0, 108.0, hue)
        * (1.0 - smoothstep(158.0, 176.0, hue))
        * smoothstep(11.0, 28.0, green_excess)
        * smoothstep(0.22, 0.44, sat)
    )
    bg_ness = np.maximum(bg_ness, dark_green * 0.95)

    raw_alpha = 1.0 - smoothstep(clip_black, clip_white, bg_ness)

    # 3) 保护人物内部核心区，仅在轮廓边缘保留丝滑半透明软过渡
    alpha_u8 = np.clip(raw_alpha * 255.0, 0, 255).astype(np.uint8)
    pil_a = Image.fromarray(alpha_u8, mode="L")
    eroded = pil_a.filter(ImageFilter.MinFilter(3))
    opened = eroded.filter(ImageFilter.MaxFilter(3))
    core = np.array(pil_a.filter(ImageFilter.MinFilter(5)), dtype=np.float32) / 255.0
    soft = np.array(opened.filter(ImageFilter.GaussianBlur(radius=0.60)), dtype=np.float32) / 255.0
    alpha = np.where(core > 0.92, 1.0, soft)
    alpha = np.where(alpha < 0.02, 0.0, alpha)

    # 4) 边缘反预乘（Unpremultiply Background Green）：消除黑发丝灰白亮边与暗绿缘
    edge_mask = (alpha > 0.01) & (alpha < 0.985)
    clean_rgb = rgb_f.copy()
    if np.any(edge_mask):
        a_exp = alpha[..., None]
        safe_a = np.maximum(a_exp, 0.16)
        unmixed = (rgb_f - (1.0 - a_exp) * bg_ref) / safe_a
        blend_w = smoothstep(0.985, 0.60, alpha)[..., None]
        clean_rgb = np.where(
            edge_mask[..., None],
            np.clip(rgb_f * (1.0 - blend_w) + unmixed * blend_w, 0.0, 255.0),
            clean_rgb,
        )

    # 5A) 第一级全域强力 Despill：清除一切 G > max(R, B) 的纯绿溢出（鹅黄马甲 R>G 100% 免疫！）
    cr = clean_rgb[..., 0]
    cg = clean_rgb[..., 1]
    cb = clean_rgb[..., 2]
    c_hue, _ = rgb_to_hue_deg_and_sat(clean_rgb)

    # 轮廓外圈 12px 权重 1.0，内部区域权重 0.90（覆盖透绿的白裙/白袜/黑丝内部）
    inner_erode = np.array(
        Image.fromarray(np.clip(alpha * 255.0, 0, 255).astype(np.uint8)).filter(ImageFilter.MinFilter(11)),
        dtype=np.float32,
    ) / 255.0
    fringe_weight = np.clip(1.0 - inner_erode * 0.10, 0.90, 1.0)

    # 任何 Hue 在 60°..175°（意味着 G >= max(R,B)）都属于绿溢出
    despill_gate_global = smoothstep(58.0, 74.0, c_hue) * (1.0 - smoothstep(162.0, 180.0, c_hue))
    neutral_cap = 0.58 * cr + 0.42 * cb
    # 同时限制 G 不超过 max(R, B)（防止低饱和中性色发绿）
    target_g_cap = np.minimum(neutral_cap + 2.0, np.maximum(cr, cb))
    spill1 = np.maximum(0.0, cg - target_g_cap) * despill_gate_global * fringe_weight * despill_strength

    clean_rgb[..., 1] = np.clip(cg - spill1, 0.0, 255.0)
    # 浅色布料/白袜适当回补暖白明度，暗部黑发/黑丝保持沉稳黑灰并微暖补防发青
    luma_factor = smoothstep(40.0, 145.0, (cr + cb) * 0.5)
    clean_rgb[..., 0] = np.clip(clean_rgb[..., 0] + spill1 * (0.14 + 0.16 * luma_factor), 0.0, 255.0)
    clean_rgb[..., 2] = np.clip(clean_rgb[..., 2] + spill1 * (0.04 + 0.12 * luma_factor), 0.0, 255.0)

    # 5B) 第二级下半身地板反光中和（y > 0.56*H）：专门根治白蕾丝裙摆/白袜/小腿肤色/半透明黑丝的地板黄绿反光
    # （上半身 0..56% 权重为 0，100% 物理隔离并保护 Look 2 鹅黄针织马甲与丝巾！）
    y_norm = (np.arange(h, dtype=np.float32) / float(max(h - 1, 1)))[:, None]
    lower_body_gate = smoothstep(0.55, 0.65, y_norm)  # (H, 1)

    cr2 = clean_rgb[..., 0]
    cg2 = clean_rgb[..., 1]
    cb2 = clean_rgb[..., 2]
    c_hue2, c_sat2 = rgb_to_hue_deg_and_sat(clean_rgb)

    # 地板反射绿光会把肤色/黑丝/白袜拉向 Hue 44°~160° 且 G > 0.64*R + 0.36*B
    floor_bounce_gate = (
        lower_body_gate
        * smoothstep(42.0, 54.0, c_hue2)
        * (1.0 - smoothstep(160.0, 178.0, c_hue2))
        * smoothstep(0.05, 0.14, c_sat2)
    )
    warm_neutral_cap = 0.66 * cr2 + 0.34 * cb2
    spill2 = np.maximum(0.0, cg2 - warm_neutral_cap) * floor_bounce_gate * 0.85

    clean_rgb[..., 1] = np.clip(cg2 - spill2, 0.0, 255.0)
    luma2 = smoothstep(45.0, 155.0, (cr2 + cb2) * 0.5)
    clean_rgb[..., 0] = np.clip(clean_rgb[..., 0] + spill2 * (0.22 + 0.14 * luma2), 0.0, 255.0)
    clean_rgb[..., 2] = np.clip(clean_rgb[..., 2] + spill2 * (0.08 + 0.16 * luma2), 0.0, 255.0)

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    vis = alpha > 0.0
    rgba[..., :3] = np.where(vis[..., None], np.clip(np.round(clean_rgb), 0, 255).astype(np.uint8), 0)
    rgba[..., 3] = np.clip(np.round(alpha * 255.0), 0, 255).astype(np.uint8)
    return rgba


# ---------------------------------------------------------------------------
# 3. 偶发眨眼/跳变帧自动检测与平滑修复 + 躯干水平稳像 & 脚底高度归一化
# ---------------------------------------------------------------------------

def measure_bbox(rgba: np.ndarray) -> Tuple[int, int, float]:
    """返回 (y_top, y_bottom, torso_x_center)"""
    h, w, _ = rgba.shape
    mask = rgba[..., 3] > 88
    ys = np.where(mask.any(axis=1))[0]
    if len(ys) < 10:
        return int(h * 0.12), int(h * 0.86), w * 0.5
    y_top = int(ys[0])
    y_bot = int(ys[-1])
    span = max(y_bot - y_top, 20)
    # 取躯干中段（25%~72% 高度）计算水平中轴，避免单侧抬手或手提包拉偏旋转轴心
    t_lo = y_top + int(span * 0.25)
    t_hi = y_top + int(span * 0.72)
    torso_mask = mask[t_lo:t_hi, :]
    xs = np.where(torso_mask)[1]
    x_center = float(np.median(xs)) if len(xs) > 0 else w * 0.5
    return y_top, y_bot, x_center


def smooth_blinks_and_glitches(rgba_frames: List[np.ndarray]) -> Tuple[List[np.ndarray], int]:
    """检测头部区域短促异常跳变（如偶发眨眼 1~6 帧）并由前后正常帧线性插值替换。"""
    n = len(rgba_frames)
    if n < 12:
        return rgba_frames, 0

    head_diffs = np.zeros(n, dtype=np.float32)
    head_rois: List[Tuple[int, int, int, int]] = []
    for i, fr in enumerate(rgba_frames):
        yt, yb, xc = measure_bbox(fr)
        span = max(yb - yt, 40)
        hy0 = max(0, yt)
        hy1 = min(fr.shape[0], yt + int(span * 0.20))
        hx0 = max(0, int(xc - span * 0.14))
        hx1 = min(fr.shape[1], int(xc + span * 0.14))
        head_rois.append((hy0, hy1, hx0, hx1))

    for i in range(1, n - 1):
        y0, y1, x0, x1 = head_rois[i]
        cur = rgba_frames[i][y0:y1, x0:x1, :3].astype(np.float32)
        mid_ref = 0.5 * (
            rgba_frames[i - 1][y0:y1, x0:x1, :3].astype(np.float32)
            + rgba_frames[i + 1][y0:y1, x0:x1, :3].astype(np.float32)
        )
        if cur.size > 0:
            head_diffs[i] = float(np.mean(np.abs(cur - mid_ref)))

    med = float(np.median(head_diffs[1:-1])) + 1e-4
    mad = float(np.median(np.abs(head_diffs[1:-1] - med))) + 0.5
    thresh = med + max(4.2 * mad, 5.5)

    bad = head_diffs > thresh
    repaired = list(rgba_frames)
    fixed_count = 0
    i = 1
    while i < n - 1:
        if not bad[i]:
            i += 1
            continue
        j = i
        while j < n - 1 and bad[j] and (j - i) < 6:
            j += 1
        left_idx = i - 1
        right_idx = min(n - 1, j)
        span_len = right_idx - left_idx
        if 1 < span_len <= 7:
            y0, y1, x0, x1 = head_rois[i]
            for k in range(i, right_idx):
                t = (k - left_idx) / float(span_len)
                patched = repaired[k].copy()
                blended = (
                    (1.0 - t) * repaired[left_idx][y0:y1, x0:x1].astype(np.float32)
                    + t * repaired[right_idx][y0:y1, x0:x1].astype(np.float32)
                )
                patched[y0:y1, x0:x1] = np.clip(np.round(blended), 0, 255).astype(np.uint8)
                repaired[k] = patched
                fixed_count += 1
        i = j + 1
    return repaired, fixed_count


def stabilize_and_normalize_sequence(
    rgba_frames: List[np.ndarray],
    out_w: int = 1080,
    out_h: int = 1920,
    target_height_ratio: float = 0.74,
    toe_y_ratio: float = 0.855,
    valid_range: Optional[Tuple[int, int]] = None,
    height_scale_adj: float = 1.0,
) -> List[np.ndarray]:
    """
    水平稳像对齐 + 全局等比缩放 + 脚尖底边高度归一化：
    - 保持同一套衣服全程统一缩放系数（防止正面/侧面呼吸忽大忽小）；
    - 支持 valid_range 仅在有效单向旋转帧区间内统计中位身高，避免前段反向折返废帧污染比例；
    - 对每帧水平质心偏移与脚底微小浮动做平滑补偿，消除环绕运镜偏心晃动，确保 5 套鞋底与头顶严丝合缝。
    """
    metrics = [measure_bbox(fr) for fr in rgba_frames]
    heights = np.array([yb - yt for yt, yb, _ in metrics], dtype=np.float32)
    y_bots = np.array([yb for _, yb, _ in metrics], dtype=np.float32)
    x_ctrs = np.array([xc for _, _, xc in metrics], dtype=np.float32)

    n = len(rgba_frames)
    if valid_range is not None:
        v0 = max(0, min(n - 1, int(valid_range[0])))
        v1 = max(v0 + 1, min(n, int(valid_range[1]) + 1))
        median_h = float(np.median(heights[v0:v1]))
    else:
        median_h = float(np.median(heights))
    scale = ((out_h * target_height_ratio) / max(median_h, 1.0)) * float(height_scale_adj)

    # 对脚底高度与水平重心做平滑，既稳住镜头微小漂移又不生硬跳帧
    win = min(11, n if n % 2 == 1 else max(1, n - 1))
    if win >= 3:
        pad = win // 2
        yb_smooth = np.convolve(np.pad(y_bots, (pad, pad), mode="edge"), np.ones(win) / win, mode="valid")
        xc_smooth = np.convolve(np.pad(x_ctrs, (pad, pad), mode="edge"), np.ones(win) / win, mode="valid")
    else:
        yb_smooth = y_bots
        xc_smooth = x_ctrs

    target_toe_y = out_h * toe_y_ratio
    target_cx = out_w * 0.50

    normalized: List[np.ndarray] = []
    for idx, fr in enumerate(rgba_frames):
        src_h, src_w, _ = fr.shape
        new_w = max(1, int(round(src_w * scale)))
        new_h = max(1, int(round(src_h * scale)))
        pil_img = Image.fromarray(fr, mode="RGBA").resize((new_w, new_h), Image.Resampling.LANCZOS)

        scaled_xc = xc_smooth[idx] * scale
        scaled_yb = yb_smooth[idx] * scale

        paste_x = int(round(target_cx - scaled_xc))
        paste_y = int(round(target_toe_y - scaled_yb))

        canvas = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
        canvas.alpha_composite(pil_img, dest=(paste_x, paste_y))
        normalized.append(np.array(canvas, dtype=np.uint8))

    return normalized


# ---------------------------------------------------------------------------
# 4. 0°..719° 相位校准与重采样落盘
# ---------------------------------------------------------------------------

def get_look_phase_entry(look_key: str, phase_cfg: Optional[Dict]) -> Dict:
    if not phase_cfg or look_key not in phase_cfg:
        return {
            "anchors": {"0": 0.0, "180": 0.25, "360": 0.50, "540": 0.75, "720": 1.0},
            "reuse_0_180_from_360_540": False,
            "valid_range": None,
            "height_scale_adj": 1.0,
        }
    raw = phase_cfg[look_key]
    if isinstance(raw, dict) and "anchors" in raw:
        return {
            "anchors": raw["anchors"],
            "reuse_0_180_from_360_540": bool(raw.get("reuse_0_180_from_360_540", False)),
            "valid_range": tuple(raw["valid_range"]) if raw.get("valid_range") else None,
            "height_scale_adj": float(raw.get("height_scale_adj", 1.0)),
        }
    return {
        "anchors": raw,
        "reuse_0_180_from_360_540": False,
        "valid_range": None,
        "height_scale_adj": 1.0,
    }


def parse_phase_anchors(
    look_key: str,
    n_frames: int,
    fps: float,
    phase_cfg: Optional[Dict],
) -> Tuple[np.ndarray, np.ndarray, bool]:
    """
    解析关键相位锚点，默认匀速映射：
      0° -> 0.0, 180° -> 0.25, 360° -> 0.50, 540° -> 0.75, 720° -> 1.0
    支持传入归一化比例 (0.0~1.0)、秒数字符串 ("2.48s") 或帧号整数 (>=1.5)，
    并支持 reuse_0_180_from_360_540（将 0°..179° 复用 360°..539° 单向区间，彻底避开前段折返废帧）。
    """
    entry = get_look_phase_entry(look_key, phase_cfg)
    raw_map = entry["anchors"]
    reuse_first_half = bool(entry["reuse_0_180_from_360_540"])

    degs: List[float] = []
    f_indices: List[float] = []
    max_idx = float(max(n_frames - 1, 1))
    num_vals = [float(x) for x in raw_map.values() if not isinstance(x, str)]
    is_normalized = bool(num_vals) and max(num_vals) <= 1.05

    for deg_str, val in sorted(raw_map.items(), key=lambda kv: float(kv[0])):
        deg = float(deg_str)
        if isinstance(val, str) and val.endswith("s"):
            sec = float(val[:-1])
            f_idx = np.clip(sec * fps, 0.0, max_idx)
        else:
            v = float(val)
            if is_normalized:
                f_idx = v * max_idx
            else:
                f_idx = np.clip(v, 0.0, max_idx)
        degs.append(deg)
        f_indices.append(float(f_idx))

    return np.array(degs, dtype=np.float64), np.array(f_indices, dtype=np.float64), reuse_first_half


def save_png_worker(args: Tuple[np.ndarray, str]) -> None:
    arr, out_path = args
    Image.fromarray(arr, mode="RGBA").save(out_path, format="PNG", compress_level=3)


def export_720_phase_frames(
    normalized_frames: List[np.ndarray],
    out_look_dir: Path,
    fps: float,
    look_key: str,
    phase_cfg: Optional[Dict] = None,
) -> None:
    out_look_dir.mkdir(parents=True, exist_ok=True)
    n = len(normalized_frames)
    degs, f_indices, reuse_first_half = parse_phase_anchors(look_key, n, fps, phase_cfg)

    target_degs = np.arange(720, dtype=np.float64)
    if reuse_first_half:
        # 0°..179° 精确复用 360°..539° 单向区间，确保全 720° 方向 100% 统一顺时针、零反跳！
        query_degs = np.where(target_degs < 180.0, target_degs + 360.0, target_degs)
    else:
        query_degs = target_degs
    mapped_f = np.interp(query_degs, degs, f_indices)

    # 先按唯一源帧号去重落盘，其余同帧号直接硬链（既 100% 零损、又提速 4 倍且省 75% 磁盘空间！）
    # 若文件系统不支持硬链则回退直接写入
    src_indices = [int(round(float(np.clip(mapped_f[d], 0.0, n - 1.0)))) for d in range(720)]
    first_deg_for_src: Dict[int, int] = {}
    unique_tasks: List[Tuple[np.ndarray, str]] = []
    link_pairs: List[Tuple[Path, Path]] = []

    for d, src_idx in enumerate(src_indices):
        out_file = out_look_dir / f"deg_{d:03d}.png"
        if src_idx not in first_deg_for_src:
            first_deg_for_src[src_idx] = d
            unique_tasks.append((normalized_frames[src_idx], str(out_file)))
        else:
            src_file = out_look_dir / f"deg_{first_deg_for_src[src_idx]:03d}.png"
            link_pairs.append((src_file, out_file))

    workers = min(12, max(2, os.cpu_count() or 4))
    with mp.Pool(processes=workers) as pool:
        pool.map(save_png_worker, unique_tasks)

    for src_file, dst_file in link_pairs:
        if dst_file.exists():
            dst_file.unlink()
        try:
            os.link(src_file, dst_file)
        except OSError:
            shutil.copyfile(src_file, dst_file)


# ---------------------------------------------------------------------------
# 5. --gen-placeholder：生成 5 套真实配色 3D 环绕测试时尚人形（0°..719°）
# ---------------------------------------------------------------------------

def render_placeholder_degree(args: Tuple[int, int, int, int, str]) -> str:
    look_id, deg, out_w, out_h, out_root_str = args
    pal = LOOK_PALETTES[look_id]
    look_dir = Path(out_root_str) / f"look{look_id}"
    out_path = look_dir / f"deg_{deg:03d}.png"

    theta = math.radians(deg % 360)
    cos_t = math.cos(theta)  # +1 正面, -1 纯背面(180°)
    sin_t = math.sin(theta)  # +1 右侧90°, -1 左侧270°
    is_front = cos_t >= 0.0

    img = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    cx = out_w * 0.50
    head_cy = int(out_h * 0.195)
    shoulder_y = int(out_h * 0.275)
    waist_y = int(out_h * 0.435)
    hip_y = int(out_h * 0.505)
    knee_y = int(out_h * 0.675)
    ankle_y = int(out_h * 0.815)
    shoe_y = int(out_h * 0.852)

    # 随 3D 旋转自然变化的肩宽/裙摆透视宽度
    persp = 0.66 + 0.34 * abs(cos_t)
    shoulder_hw = int(128 * persp)
    waist_hw = int(78 * persp)
    skirt_end_y = int(out_h * pal["skirt_len"])
    skirt_hw = int((168 if pal["skirt_len"] > 0.6 else 128) * (0.76 + 0.24 * abs(cos_t)))

    skin = (244, 229, 222, 255)
    skin_shadow = (225, 206, 198, 255)
    hair_dark = (26, 23, 28, 255)
    top_col = (*pal["top"], 255)
    inner_col = (*pal["inner"], 255)
    bot_col = (*pal["bottom"], 255)
    bag_col = (*pal["bag"], 255)
    sock_col = (*pal["socks"], 255)
    shoe_col = (*pal["shoes"], 255)
    acc_col = (*pal["accent"], 255)

    # 后层黑短发底轮廓
    draw.ellipse([cx - 74, head_cy - 78, cx + 74, head_cy + 78], fill=hair_dark)
    draw.polygon(
        [
            (cx - 72, head_cy - 10),
            (cx + 72, head_cy - 10),
            (cx + 84, head_cy + 86),
            (cx - 84, head_cy + 86),
        ],
        fill=hair_dark,
    )

    # 双腿与袜子、圆润完整鞋底（绝无一刀切平底盘）
    leg_sep = int(38 * cos_t)
    left_leg_x = int(cx - leg_sep)
    right_leg_x = int(cx + leg_sep)
    leg_order = [(left_leg_x, -1), (right_leg_x, 1)] if sin_t >= 0 else [(right_leg_x, 1), (left_leg_x, -1)]

    for lx, side in leg_order:
        # 小腿
        leg_col = (*pal["socks"], 235) if look_id == 5 else skin
        draw.rounded_rectangle([lx - 24, hip_y, lx + 24, ankle_y], radius=20, fill=leg_col)
        # 中筒袜
        draw.rounded_rectangle([lx - 25, ankle_y - 95, lx + 25, ankle_y + 18], radius=14, fill=sock_col)
        # 圆润鞋底玛丽珍/乐福鞋
        toe_shift = int(14 * sin_t)
        draw.ellipse([lx - 34 + toe_shift, ankle_y - 4, lx + 34 + toe_shift, shoe_y + 12], fill=shoe_col)
        draw.ellipse([lx - 30 + toe_shift, ankle_y - 12, lx + 30 + toe_shift, shoe_y + 2], fill=shoe_col)
        if is_front:
            draw.line([lx - 20 + toe_shift, ankle_y + 6, lx + 20 + toe_shift, ankle_y + 6], fill=sock_col, width=4)

    # 下装（蕾丝伞裙 / 开叉裙 / 格纹裙 / 丹宁五分裤 / A字短裙）
    if pal["pose"] == "denim_shorts":
        for lx, _ in leg_order:
            draw.polygon(
                [
                    (lx - int(52 * persp), waist_y),
                    (lx + int(52 * persp), waist_y),
                    (lx + int(64 * persp), skirt_end_y),
                    (lx - int(64 * persp), skirt_end_y),
                ],
                fill=bot_col,
            )
        draw.rectangle([cx - waist_hw - 4, waist_y - 8, cx + waist_hw + 4, waist_y + 14], fill=acc_col)
    else:
        skirt_pts = [
            (cx - waist_hw, waist_y),
            (cx + waist_hw, waist_y),
            (cx + skirt_hw, skirt_end_y),
            (cx - skirt_hw, skirt_end_y),
        ]
        draw.polygon(skirt_pts, fill=bot_col)
        # 裙摆柔美波浪/格纹细节
        if look_id == 1:
            for sx in range(int(cx - skirt_hw + 18), int(cx + skirt_hw - 10), 28):
                draw.ellipse([sx - 16, skirt_end_y - 16, sx + 16, skirt_end_y + 14], fill=(246, 238, 224, 240))
        elif look_id == 3:
            for gy in range(waist_y + 45, skirt_end_y - 15, 58):
                hw_row = int(waist_hw + (skirt_hw - waist_hw) * ((gy - waist_y) / max(skirt_end_y - waist_y, 1)))
                draw.line([cx - hw_row, gy, cx + hw_row, gy], fill=(142, 108, 102, 145), width=8)

    # 上衣与双袖
    arm_spread = int(shoulder_hw + 26)
    # 袖子
    sleeve_col = inner_col if look_id in (2, 3, 5) else top_col
    if look_id == 5:
        # 奶油白泡芙袖 + 千鸟格前臂
        draw.ellipse([cx - arm_spread - 26, shoulder_y - 10, cx - shoulder_hw + 24, shoulder_y + 135], fill=top_col)
        draw.ellipse([cx + shoulder_hw - 24, shoulder_y - 10, cx + arm_spread + 26, shoulder_y + 135], fill=top_col)
    draw.rounded_rectangle([cx - arm_spread - 8, shoulder_y + 8, cx - shoulder_hw + 16, hip_y + 28], radius=22, fill=sleeve_col)
    draw.rounded_rectangle([cx + shoulder_hw - 16, shoulder_y + 8, cx + arm_spread + 8, hip_y + 28], radius=22, fill=sleeve_col)
    # 手部
    draw.ellipse([cx - arm_spread - 6, hip_y + 14, cx - arm_spread + 26, hip_y + 52], fill=skin)
    draw.ellipse([cx + arm_spread - 26, hip_y + 14, cx + arm_spread + 6, hip_y + 52], fill=skin)

    # 180° 背面也补齐后颈与领口衔接，杜绝后脑勺与后背悬空
    if not is_front:
        draw.rounded_rectangle([cx - 22, head_cy + 52, cx + 22, shoulder_y + 22], radius=10, fill=skin_shadow)
        draw.rounded_rectangle([cx - 40, shoulder_y - 8, cx + 40, shoulder_y + 12], radius=6, fill=inner_col)

    # 躯干主上衣
    torso_pts = [
        (cx - shoulder_hw, shoulder_y),
        (cx + shoulder_hw, shoulder_y),
        (cx + waist_hw + 8, waist_y + 12),
        (cx - waist_hw - 8, waist_y + 12),
    ]
    draw.polygon(torso_pts, fill=top_col)

    # 正面 vs 纯背面显著特征区分（确保 180° 背面瞬切与 360° 正脸清晰可辨！）
    if is_front:
        face_shift = int(22 * sin_t)
        # 颈部与内搭领口
        draw.rounded_rectangle([cx - 22, head_cy + 52, cx + 22, shoulder_y + 22], radius=10, fill=skin)
        draw.polygon(
            [
                (cx - 42 + face_shift // 2, shoulder_y),
                (cx + 42 + face_shift // 2, shoulder_y),
                (cx + face_shift // 2, shoulder_y + 95),
            ],
            fill=inner_col,
        )
        if look_id == 5:
            # 正胸深绯红立体爱心
            hx = int(cx + face_shift * 0.6)
            hy = shoulder_y + 92
            draw.ellipse([hx - 36, hy - 26, hx + 4, hy + 16], fill=acc_col)
            draw.ellipse([hx - 4, hy - 26, hx + 36, hy + 16], fill=acc_col)
            draw.polygon([(hx - 35, hy - 2), (hx + 35, hy - 2), (hx, hy + 46)], fill=acc_col)
        elif look_id == 1:
            # 白色长飘带蝴蝶结
            draw.rounded_rectangle([cx - 14 + face_shift // 2, shoulder_y + 8, cx + 14 + face_shift // 2, waist_y + 30], radius=8, fill=inner_col)

        # 脸部轮廓（冷白皮）
        draw.ellipse([cx - 56 + face_shift // 3, head_cy - 58, cx + 56 + face_shift // 3, head_cy + 64], fill=skin)
        # 齐刘海黑短发
        draw.chord([cx - 64, head_cy - 76, cx + 64, head_cy + 16], start=180, end=360, fill=hair_dark)
        # 五官（视线严格锁死在鼻尖正前方：随 face_shift 同步平移！）
        eye_y = head_cy + 2
        for ex in (cx - 22 + face_shift, cx + 22 + face_shift):
            if cx - 50 < ex < cx + 50:
                draw.ellipse([ex - 8, eye_y - 4, ex + 8, eye_y + 4], fill=(32, 24, 28, 255))
        # 浓艳梅子酒红唇妆
        lip_x = cx + face_shift
        if cx - 44 < lip_x < cx + 44:
            draw.ellipse([lip_x - 13, head_cy + 31, lip_x + 13, head_cy + 43], fill=(148, 22, 58, 255))
    else:
        # 180° 背面：完整黑短发后脑勺 + 后背衣缝，绝无五官
        draw.ellipse([cx - 68, head_cy - 76, cx + 68, head_cy + 74], fill=hair_dark)
        draw.rounded_rectangle([cx - 76, head_cy - 12, cx + 76, head_cy + 84], radius=24, fill=hair_dark)
        # 后背中心立体剪裁缝线
        seam_shift = int(-18 * sin_t)
        draw.line([cx + seam_shift, shoulder_y + 6, cx + seam_shift, waist_y + 8], fill=(0, 0, 0, 38), width=3)

    # 右耳上方淡紫色绣球花标志性发饰（随 3D 角度旋转定位）
    flower_x = int(cx - 58 * cos_t + 18 * sin_t)
    if cos_t > -0.35:
        draw.ellipse([flower_x - 18, head_cy - 34, flower_x + 18, head_cy + 8], fill=(182, 148, 206, 255))
        draw.ellipse([flower_x - 12, head_cy - 22, flower_x + 14, head_cy + 16], fill=(158, 122, 188, 255))

    # 头饰（Look 1 头顶米白墨镜 / Look 3 米白针织贝雷帽）
    if look_id == 1:
        draw.rounded_rectangle([cx - 42, head_cy - 78, cx - 4, head_cy - 56], radius=10, outline=acc_col, width=5)
        draw.rounded_rectangle([cx + 4, head_cy - 78, cx + 42, head_cy - 56], radius=10, outline=acc_col, width=5)
    elif look_id == 3:
        draw.ellipse([cx - 72, head_cy - 92, cx + 76, head_cy - 36], fill=acc_col)

    # 配饰包袋（随 3D 角度自然绕身）
    bag_x = int(cx + (shoulder_hw + 14) * cos_t)
    bag_y = waist_y + 28 if look_id in (1, 3, 4) else hip_y + 36
    draw.rounded_rectangle([bag_x - 34, bag_y - 28, bag_x + 34, bag_y + 38], radius=12, fill=bag_col)

    # 添加柔和侧面立体棚拍微暗影使边缘更有质感
    shade_arr = np.array(img, dtype=np.float32)
    xs = np.linspace(-1.0, 1.0, out_w, dtype=np.float32)[None, :, None]
    light_gain = 1.0 - 0.06 * (xs ** 2)
    shade_arr[..., :3] = np.clip(shade_arr[..., :3] * light_gain, 0, 255)
    Image.fromarray(shade_arr.astype(np.uint8), mode="RGBA").save(out_path, format="PNG", compress_level=3)
    return str(out_path)


def generate_all_placeholders(out_dir: Path, out_w: int = 1080, out_h: int = 1920, looks: List[int] = [1, 2, 3, 4, 5]) -> None:
    print(f"[Placeholder] 正在生成 {len(looks)} 套 × 720° ({len(looks) * 720} 张) 1080×1920 RGBA 测试人形帧...")
    for lk in looks:
        (out_dir / f"look{lk}").mkdir(parents=True, exist_ok=True)

    # 先并行渲染每套 0°..359°（第一整圈），再硬链/拷贝生成 360°..719°（第二整圈定格雕塑完全同相）
    tasks = [(lk, d, out_w, out_h, str(out_dir)) for lk in looks for d in range(360)]
    workers = min(14, max(2, os.cpu_count() or 4))
    with mp.Pool(processes=workers) as pool:
        pool.map(render_placeholder_degree, tasks)

    for lk in looks:
        look_dir = out_dir / f"look{lk}"
        for d in range(360, 720):
            src = look_dir / f"deg_{d - 360:03d}.png"
            dst = look_dir / f"deg_{d:03d}.png"
            if dst.exists():
                dst.unlink()
            try:
                os.link(src, dst)
            except OSError:
                shutil.copyfile(src, dst)
        print(f"  ✓ look{lk}: 已就绪 deg_000.png ~ deg_719.png (共 720 帧)")


def export_qa_zoom200_sheet(out_dir: Path, looks: List[int], qa_dir: Path) -> Optional[Path]:
    """在纯白背景与棋盘格上拼出 5 套 200% 局部放大抠图质检图（头顶发丝 / 躯干边缘 / 鞋底黑丝）。"""
    qa_dir.mkdir(parents=True, exist_ok=True)
    cols = len(looks)
    if cols == 0:
        return None

    crop_w, crop_h = 260, 260
    tile_w, tile_h = crop_w * 2, crop_h * 2  # 200% 局部放大
    gap = 12
    sheet_w = cols * tile_w + (cols + 1) * gap
    sheet_h = 3 * tile_h + 4 * gap
    sheet = Image.new("RGB", (sheet_w, sheet_h), (253, 253, 253))

    any_written = False
    for idx, lk in enumerate(looks):
        fp = out_dir / f"look{lk}" / "deg_360.png"
        if not fp.exists():
            continue
        im = Image.open(fp).convert("RGBA")
        w, h = im.size
        white_bg = Image.new("RGBA", (w, h), (253, 253, 253, 255))
        comp = Image.alpha_composite(white_bg, im).convert("RGB")

        cx = w // 2
        boxes = [
            (cx - crop_w // 2, int(h * 0.11), cx + crop_w // 2, int(h * 0.11) + crop_h),  # 发丝/头饰
            (cx - crop_w // 2, int(h * 0.34), cx + crop_w // 2, int(h * 0.34) + crop_h),  # 上装/腋下边缘
            (cx - crop_w // 2, int(h * 0.72), cx + crop_w // 2, int(h * 0.72) + crop_h),  # 小腿/白袜/黑丝/鞋底
        ]
        x0 = gap + idx * (tile_w + gap)
        for row_i, box in enumerate(boxes):
            b0 = max(0, box[0])
            b1 = max(0, box[1])
            b2 = min(w, b0 + crop_w)
            b3 = min(h, b1 + crop_h)
            patch = comp.crop((b0, b1, b2, b3)).resize((tile_w, tile_h), resample=Image.Resampling.NEAREST)
            y0 = gap + row_i * (tile_h + gap)
            sheet.paste(patch, (x0, y0))
        any_written = True

    if not any_written:
        return None
    out_jpg = qa_dir / "qa_keying_zoom200_white.jpg"
    sheet.save(out_jpg, quality=94, subsampling=0)
    return out_jpg


# ---------------------------------------------------------------------------
# 6. CLI 主入口
# ---------------------------------------------------------------------------

def resolve_default_input_dir() -> Path:
    candidates = [
        Path("./02_green_videos"),
        Path("../02_green_videos"),
        Path("./02_五条绿幕原片"),
    ]
    for c in candidates:
        if c.exists():
            return c
    return candidates[0]


def resolve_default_output_dir() -> Path:
    candidates = [
        Path("./remotion-swatch/public/frames"),
        Path("./public/frames"),
    ]
    for c in candidates:
        if c.parent.exists():
            return c
    return candidates[0]


def main() -> None:
    parser = argparse.ArgumentParser(description="绿幕 720° 精抠、稳像归一化与 0°..719° 相位重采样工具")
    parser.add_argument("--input-dir", type=Path, default=resolve_default_input_dir(), help="存放 look1.mp4 ~ look5.mp4 的输入目录")
    parser.add_argument("--output-dir", type=Path, default=resolve_default_output_dir(), help="输出 720° 序列帧根目录")
    parser.add_argument("--looks", type=str, default="1,2,3,4,5", help="要处理的套数，默认 1,2,3,4,5")
    parser.add_argument("--width", type=int, default=1080, help="输出透明 PNG 宽度（默认 1080）")
    parser.add_argument("--height", type=int, default=1920, help="输出透明 PNG 高度（默认 1920）")
    parser.add_argument("--target-height-ratio", type=float, default=0.74, help="人物占画幅高度比例（默认 0.74）")
    parser.add_argument("--toe-y-ratio", type=float, default=0.855, help="鞋底基线落点高度比例（默认 0.855）")
    parser.add_argument("--phase-json", type=Path, default=None, help="关键角度帧号校准 JSON 文件路径")
    parser.add_argument("--qa-dir", type=Path, default=None, help="可选输出 200%% 局部放大抠图质检图目录")
    parser.add_argument("--clip-black", type=float, default=0.12, help="软抠像背景黑场阈值")
    parser.add_argument("--clip-white", type=float, default=0.76, help="软抠像前景白场阈值")
    parser.add_argument("--despill-strength", type=float, default=0.96, help="边缘去溢绿强度 (0~1)")
    parser.add_argument("--no-blink-fix", action="store_true", help="关闭偶发眨眼帧自动平滑")
    parser.add_argument("--no-stabilize", action="store_true", help="关闭躯干水平稳像与脚尖高度归一化")
    parser.add_argument("--gen-placeholder", action="store_true", help="生成 5 套×720 张透明测试人形序列跑通全套管线")
    parser.add_argument("--test-key-image", type=Path, default=None, help="单张绿幕图抠像自检输入路径")
    parser.add_argument("--test-key-out", type=Path, default=None, help="单张绿幕图抠像自检输出 PNG 路径")
    args = parser.parse_args()

    if args.test_key_image is not None:
        rgb = np.array(Image.open(args.test_key_image).convert("RGB"), dtype=np.uint8)
        rgba = chroma_key_and_despill(rgb, args.clip_black, args.clip_white, args.despill_strength)
        out_p = args.test_key_out or Path("test_keyed.png")
        out_p.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(rgba, mode="RGBA").save(out_p)
        print(f"[KeyTest] 已输出绿幕精抠自检图 -> {out_p}")
        return

    looks = [int(x.strip()) for x in args.looks.split(",") if x.strip()]

    if args.gen_placeholder:
        generate_all_placeholders(args.output_dir, args.width, args.height, looks)
        if args.qa_dir is not None:
            qa_path = export_qa_zoom200_sheet(args.output_dir, looks, args.qa_dir)
            if qa_path:
                print(f"[QA] 200% 局部质检图已导出 -> {qa_path}")
        return

    phase_cfg: Optional[Dict] = None
    if args.phase_json and args.phase_json.exists():
        phase_cfg = json.loads(args.phase_json.read_text(encoding="utf-8"))

    processed_looks: List[int] = []
    for lk in looks:
        video_path = args.input_dir / f"look{lk}.mp4"
        if not video_path.exists():
            print(f"[跳过] 未找到 {video_path}（若需测试管线请加 --gen-placeholder）", file=sys.stderr)
            continue

        print(f"[Look {lk}] 1/4 解码视频: {video_path}")
        rgb_frames, fps = decode_video_rgb(video_path)
        print(f"  解码完成: 共 {len(rgb_frames)} 帧 @ {fps:.2f}fps")

        print(f"[Look {lk}] 2/4 执行两级去绿反光软抠像与边缘反预乘...")
        workers = min(12, max(2, os.cpu_count() or 4))
        with mp.Pool(processes=workers) as pool:
            rgba_frames = pool.starmap(
                chroma_key_and_despill,
                [(fr, args.clip_black, args.clip_white, args.despill_strength) for fr in rgb_frames],
            )

        if not args.no_blink_fix:
            rgba_frames, n_fixed = smooth_blinks_and_glitches(rgba_frames)
            print(f"[Look {lk}] 3/4 偶发眨眼/跳变检测完成: 自动平滑修复 {n_fixed} 帧")

        if not args.no_stabilize:
            look_entry = get_look_phase_entry(f"look{lk}", phase_cfg)
            print(f"[Look {lk}] 3.5/4 躯干水平稳像与脚尖基线归一化 ({args.width}×{args.height})...")
            rgba_frames = stabilize_and_normalize_sequence(
                rgba_frames,
                out_w=args.width,
                out_h=args.height,
                target_height_ratio=args.target_height_ratio,
                toe_y_ratio=args.toe_y_ratio,
                valid_range=look_entry["valid_range"],
                height_scale_adj=look_entry["height_scale_adj"],
            )

        out_look_dir = args.output_dir / f"look{lk}"
        print(f"[Look {lk}] 4/4 导出 0°..719° 相位帧库 -> {out_look_dir}")
        export_720_phase_frames(rgba_frames, out_look_dir, fps, f"look{lk}", phase_cfg)
        processed_looks.append(lk)
        print(f"  ✓ Look {lk} 全部 720 张透明 PNG 落盘完毕！")

    if args.qa_dir is not None and processed_looks:
        qa_path = export_qa_zoom200_sheet(args.output_dir, processed_looks, args.qa_dir)
        if qa_path:
            print(f"[QA] 200% 局部放大抠图质检图已导出 -> {qa_path}")


if __name__ == "__main__":
    main()
