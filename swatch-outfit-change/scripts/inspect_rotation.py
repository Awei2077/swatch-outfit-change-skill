#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
STEP 3A · 绿幕环绕视频旋转相位可视化抽帧检查脚本（纯 PIL 标尺 · 零 ffmpeg drawtext 依赖）
========================================================================================
用途：
  一键读取 5 条绿幕环绕视频（look1.mp4 ~ look5.mp4），每条生成一张带清晰帧号与秒数标尺的
  高清联系表网格图（inspect_look1.jpg ~ inspect_look5.jpg），同时生成可直接编辑的相位校准草案。

设计亮点：
  - 使用 ffmpeg rawvideo 管道解码 + PIL.ImageDraw 绘制高对比帧号标签，完全不依赖 ffmpeg 的
    drawtext 滤镜（彻底避免 macOS Homebrew 默认 ffmpeg 缺少 libfreetype/drawtext 导致报错！）；
  - 5 秒即可肉眼定位每条视频的 0°/90°/180°/270°/360°/450°/540°/630°/720° 精确帧号，并一眼
    识别 Google Flow 偶发的前 2~3 秒反向折返段！

用法：
  python3 inspect_rotation.py --input-dir ./02_green_videos --output-dir ./02_rotation_inspect
  python3 inspect_rotation.py --input-dir ./02_green_videos --looks 1,2 --step 2   # 局部加密步长复核
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def natural_sort_key(path: Path) -> List[object]:
    return [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r"(\d+)", path.name)]


def load_fonts(sizes: Tuple[int, int, int] = (24, 18, 15)) -> Tuple[ImageFont.ImageFont, ImageFont.ImageFont, ImageFont.ImageFont]:
    candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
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
    fb = ImageFont.load_default()
    return fb, fb, fb


def probe_video(video_path: Path) -> Tuple[int, int, float, int, float]:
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
    num, den = info.get("r_frame_rate", "24/1").split("/")
    fps = float(num) / max(float(den), 1.0)
    dur = float(info.get("duration") or 0.0)
    nb_raw = info.get("nb_frames")
    nb = int(nb_raw) if (nb_raw and str(nb_raw).isdigit()) else int(round(dur * fps))
    if dur <= 0.0 and nb > 0:
        dur = nb / max(fps, 1.0)
    return w, h, fps, nb, dur


def decode_sampled_frames(
    video_path: Path,
    step: int,
    tile_w: int,
    frame_range: Optional[Tuple[int, int]] = None,
) -> Tuple[List[Tuple[int, Image.Image]], Dict[str, object]]:
    w, h, fps, nb_est, dur = probe_video(video_path)
    tile_h = max(2, int(round(tile_w * h / max(w, 1))))

    cmd = [
        "ffmpeg",
        "-v", "error",
        "-i", str(video_path),
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    assert proc.stdout is not None
    frame_bytes = w * h * 3

    sampled: List[Tuple[int, Image.Image]] = []
    idx = 0
    f_start = frame_range[0] if frame_range else 0
    f_end = frame_range[1] if frame_range else 10**9

    while True:
        buf = proc.stdout.read(frame_bytes)
        if len(buf) < frame_bytes:
            break
        if f_start <= idx <= f_end and ((idx - f_start) % step == 0):
            arr = np.frombuffer(buf, dtype=np.uint8).reshape((h, w, 3))
            im = Image.fromarray(arr, mode="RGB").resize((tile_w, tile_h), resample=Image.Resampling.LANCZOS)
            sampled.append((idx, im))
        idx += 1

    proc.wait()
    total_frames = idx
    if total_frames == 0:
        raise RuntimeError(f"未能解码出任何视频帧: {video_path}")

    # 确保末尾最后一帧也被纳入（方便核对 720° 终点）
    if sampled and sampled[-1][0] != total_frames - 1 and (total_frames - 1) <= f_end:
        # 快速补采最后一帧
        cmd_last = [
            "ffmpeg",
            "-v", "error",
            "-sseof", "-0.12",
            "-i", str(video_path),
            "-f", "rawvideo",
            "-pix_fmt", "rgb24",
            "-",
        ]
        p2 = subprocess.Popen(cmd_last, stdout=subprocess.PIPE)
        assert p2.stdout is not None
        last_buf = None
        while True:
            b2 = p2.stdout.read(frame_bytes)
            if len(b2) < frame_bytes:
                break
            last_buf = b2
        p2.wait()
        if last_buf is not None:
            arr_last = np.frombuffer(last_buf, dtype=np.uint8).reshape((h, w, 3))
            im_last = Image.fromarray(arr_last, mode="RGB").resize((tile_w, tile_h), resample=Image.Resampling.LANCZOS)
            sampled.append((total_frames - 1, im_last))

    meta = {
        "file": video_path.name,
        "width": w,
        "height": h,
        "fps": round(fps, 3),
        "total_frames": total_frames,
        "duration_sec": round(total_frames / max(fps, 1.0), 3),
        "step": step,
        "sampled_count": len(sampled),
    }
    return sampled, meta


def render_contact_sheet(
    look_label: str,
    sampled: List[Tuple[int, Image.Image]],
    meta: Dict[str, object],
    cols: int,
    out_path: Path,
) -> None:
    if not sampled:
        raise ValueError(f"{look_label} 没有采样到帧")

    tile_w, tile_h = sampled[0][1].size
    rows = math.ceil(len(sampled) / cols)
    gap = 8
    header_h = 84
    footer_h = 34
    sheet_w = cols * tile_w + (cols + 1) * gap
    sheet_h = header_h + rows * tile_h + (rows + 1) * gap + footer_h

    sheet = Image.new("RGB", (sheet_w, sheet_h), (24, 26, 30))
    draw = ImageDraw.Draw(sheet)
    font_title, font_badge, font_small = load_fonts((24, 17, 14))

    fps = float(meta["fps"])
    total_f = int(meta["total_frames"])
    dur_s = float(meta["duration_sec"])

    draw.text(
        (gap + 4, 14),
        f"{look_label} ({meta['file']})  |  {meta['width']}x{meta['height']} @ {fps:.2f}fps  |  共 {total_f} 帧 ({dur_s:.2f}s)  |  步长 {meta['step']} 帧",
        fill=(248, 248, 246),
        font=font_title,
    )
    draw.text(
        (gap + 4, 50),
        "标定提示：依次找 0°正 -> 90°右 -> 180°纯背 -> 270°左 -> 360°正 -> 450°右 -> 540°纯背 -> 630°左 -> 720°正。若前 2~3 秒反向折返，在 phase_calibration.json 设 reuse_0_180_from_360_540: true 并从 180° 开始填单向帧号！",
        fill=(255, 212, 102),
        font=font_small,
    )

    for pos, (f_idx, tile) in enumerate(sampled):
        r = pos // cols
        c = pos % cols
        x0 = gap + c * (tile_w + gap)
        y0 = header_h + gap + r * (tile_h + gap)
        sheet.paste(tile, (x0, y0))

        sec = f_idx / max(fps, 1.0)
        label = f"f={f_idx:03d}  {sec:.2f}s"
        # 高对比度左上角深炭底标尺，保证绿幕/白衣下 100% 清晰可读
        badge_w = min(tile_w - 8, 152)
        badge_h = 28
        draw.rectangle([(x0 + 4, y0 + 4), (x0 + 4 + badge_w, y0 + 4 + badge_h)], fill=(18, 20, 24))
        draw.rectangle([(x0 + 4, y0 + 4), (x0 + 4 + badge_w, y0 + 4 + badge_h)], outline=(255, 214, 70), width=1)
        draw.text((x0 + 10, y0 + 7), label, fill=(255, 232, 92), font=font_badge)

        # 右下角归一化进度占比（0.00 ~ 1.00）
        ratio = f_idx / max(total_f - 1, 1)
        ratio_txt = f"{ratio:.2f}"
        draw.rectangle([(x0 + tile_w - 48, y0 + tile_h - 24), (x0 + tile_w - 4, y0 + tile_h - 4)], fill=(18, 20, 24))
        draw.text((x0 + tile_w - 44, y0 + tile_h - 22), ratio_txt, fill=(210, 220, 230), font=font_small)

    draw.text(
        (gap + 4, sheet_h - 26),
        "提示：如需精准定位某个转折帧，可运行 inspect_rotation.py --looks <序号> --step 1 --range <起帧>:<止帧>",
        fill=(165, 172, 182),
        font=font_small,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92, subsampling=0)


def discover_videos(input_dir: Path, looks: List[int]) -> List[Tuple[str, Path]]:
    found: List[Tuple[str, Path]] = []
    for lk in looks:
        for ext in (".mp4", ".mov", ".mkv", ".webm"):
            cand = input_dir / f"look{lk}{ext}"
            if cand.exists():
                found.append((f"look{lk}", cand))
                break
    if found:
        return found

    # 若用户未按 look1.mp4 命名，自动按自然排序扫描目录下所有视频文件
    vids = sorted(
        [p for p in input_dir.iterdir() if p.is_file() and p.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm")],
        key=natural_sort_key,
    )
    return [(f"look{i}", p) for i, p in enumerate(vids, start=1)]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="绿幕环绕视频旋转检查表生成工具（纯 PIL 标尺，零 ffmpeg drawtext 依赖）"
    )
    parser.add_argument("--input-dir", type=Path, default=Path("./02_green_videos"), help="存放 look1.mp4~look5.mp4 的目录")
    parser.add_argument("--output-dir", type=Path, default=Path("./02_rotation_inspect"), help="输出帧号检查网格图目录")
    parser.add_argument("--looks", type=str, default="1,2,3,4,5", help="要检查的套数编号，默认 1,2,3,4,5")
    parser.add_argument("--step", type=int, default=0, help="抽帧步长（0 表示自动，让每条视频输出 ~36 格清晰预览）")
    parser.add_argument("--cols", type=int, default=8, help="每行显示格数（默认 8）")
    parser.add_argument("--tile-width", type=int, default=220, help="单格缩略图宽度像素（默认 220）")
    parser.add_argument("--range", dest="frame_range", type=str, default=None, help="可选局部帧范围，格式如 55:80")
    args = parser.parse_args()

    if not args.input_dir.exists():
        print(f"[错误] 输入目录不存在: {args.input_dir}", file=sys.stderr)
        sys.exit(1)

    looks = [int(x.strip()) for x in args.looks.split(",") if x.strip()]
    videos = discover_videos(args.input_dir, looks)
    if not videos:
        print(f"[错误] 在 {args.input_dir} 中未找到任何视频文件（请放入 look1.mp4 ~ look5.mp4）", file=sys.stderr)
        sys.exit(1)

    parsed_range: Optional[Tuple[int, int]] = None
    if args.frame_range:
        a, b = args.frame_range.split(":")
        parsed_range = (int(a.strip()), int(b.strip()))

    args.output_dir.mkdir(parents=True, exist_ok=True)
    summary: Dict[str, object] = {}
    phase_template: Dict[str, object] = {
        "_comment": "根据 inspect_look*.jpg 中的帧号标尺填写真实角度帧号。若前 2~3 秒出现反向折返，请将 reuse_0_180_from_360_540 设为 true，并从 180° 开始填写单向连续帧号。"
    }

    for look_key, vid_path in videos:
        w, h, fps, nb_est, _ = probe_video(vid_path)
        if args.step > 0:
            step = args.step
        else:
            span = (parsed_range[1] - parsed_range[0] + 1) if parsed_range else max(nb_est, 1)
            step = max(1, int(round(span / 36.0)))

        print(f"[Inspect] 正在抽帧生成标尺网格图: {look_key} <- {vid_path.name} (step={step})...")
        sampled, meta = decode_sampled_frames(vid_path, step=step, tile_w=args.tile_width, frame_range=parsed_range)
        out_jpg = args.output_dir / f"inspect_{look_key}.jpg"
        render_contact_sheet(look_key.upper(), sampled, meta, cols=args.cols, out_path=out_jpg)
        summary[look_key] = meta

        last_f = int(meta["total_frames"]) - 1
        phase_template[look_key] = {
            "anchors": {
                "0": 0,
                "90": round(last_f * 0.125),
                "180": round(last_f * 0.25),
                "270": round(last_f * 0.375),
                "360": round(last_f * 0.50),
                "450": round(last_f * 0.625),
                "540": round(last_f * 0.75),
                "630": round(last_f * 0.875),
                "720": last_f,
            },
            "reuse_0_180_from_360_540": False,
            "valid_range": [0, last_f],
            "height_scale_adj": 1.0,
        }
        print(f"  ✓ 已输出: {out_jpg} ({meta['sampled_count']} 格, 共 {meta['total_frames']} 帧 @ {meta['fps']}fps)")

    (args.output_dir / "rotation_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    template_path = args.output_dir / "phase_calibration.template.json"
    template_path.write_text(
        json.dumps(phase_template, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[OK] 全部 {len(videos)} 条旋转检查图已就绪！相位标定模板: {template_path}")


if __name__ == "__main__":
    main()
