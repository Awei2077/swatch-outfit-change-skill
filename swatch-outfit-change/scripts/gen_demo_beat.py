#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
STEP 4 · 13.433 秒 · 108.1 BPM 免版权时尚走秀卡点电子节拍生成器（纯 Python 标准库 · 零第三方依赖）
================================================================================================
用途：
  为《色卡变装》Remotion 工程直接生成一条开箱即响、高级时尚 T 台电子风的 48kHz 立体声 WAV 音轨，
  100% 原创免版权，5 处主重音精准踩在 2.383s / 4.600s / 6.833s / 9.033s / 11.233s（与 5 处 180°
  背面瞬切点 f=136/269/402/536/669 形成精确 5~7 帧声画黄金相位差！）。

用法：
  python3 gen_demo_beat.py --output ./remotion-swatch/public/audio/bgm.wav
"""

from __future__ import annotations

import argparse
import math
import struct
import wave
from array import array
from pathlib import Path
from typing import List, Tuple


SAMPLE_RATE = 48000
DURATION_SEC = 806.0 / 60.0  # 13.433333... s（严格对齐 806 帧 @ 60fps）
TOTAL_SAMPLES = int(round(DURATION_SEC * SAMPLE_RATE))

# 5 处主重音精准落点（单位：秒）
MAIN_BEATS_SEC = [2.383, 4.600, 6.833, 9.033, 11.233]
STEP_BEAT_SEC = 60.0 / 108.1  # ~0.55504s / 拍


def midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def make_noise_stream(length: int, seed: int = 1234567) -> List[float]:
    """确定性白噪声发生器（线性同余，零第三方依赖）。"""
    x = seed & 0xFFFFFFFF
    out: List[float] = [0.0] * length
    inv = 1.0 / 2147483648.0
    for i in range(length):
        x = (1664525 * x + 1013904223) & 0xFFFFFFFF
        out[i] = (x * inv) - 1.0
    return out


def add_kick(buf_l: array, buf_r: array, t0: float, gain: float = 0.88, punch: float = 1.0) -> None:
    """紧实饱满的时尚走秀 House Sub Kick（正弦扫频 + 轻瞬态敲击 + 暖饱和）。"""
    start = int(round(t0 * SAMPLE_RATE))
    dur_n = int(0.32 * SAMPLE_RATE)
    end = min(TOTAL_SAMPLES, start + dur_n)
    phase = 0.0
    two_pi = 2.0 * math.pi
    for i in range(max(0, start), end):
        dt = (i - start) / SAMPLE_RATE
        freq = 44.0 + (112.0 * punch) * math.exp(-dt * 34.0)
        phase += two_pi * freq / SAMPLE_RATE
        env = math.exp(-dt * 11.5) * (1.0 - math.exp(-dt * 650.0))
        # 短促敲击头增强在手机外放上的鼓点存在感
        click = math.sin(two_pi * 1900.0 * dt) * math.exp(-dt * 180.0) * 0.20 * punch
        raw = (math.sin(phase) * env + click) * gain
        sample = math.tanh(raw * 1.35) * 0.86
        buf_l[i] += sample
        buf_r[i] += sample


def add_clap_snap(buf_l: array, buf_r: array, t0: float, gain: float = 0.42, stereo_spread: float = 0.008) -> None:
    """时尚走秀感立体声 Clap + 响指叠加（3 连微错位脉冲 + 带通滤波噪声）。"""
    start = int(round(t0 * SAMPLE_RATE))
    dur_n = int(0.24 * SAMPLE_RATE)
    noise = make_noise_stream(dur_n, seed=int(t0 * 10000) + 77)

    # 简易二阶感带通（低通减去更高频高通，集中在 1.2kHz~5.5kHz）
    lp1 = 0.0
    lp2 = 0.0
    a_hi = 0.48
    a_lo = 0.14
    spread_n = int(stereo_spread * SAMPLE_RATE)
    two_pi = 2.0 * math.pi

    for k in range(dur_n):
        dt = k / SAMPLE_RATE
        n = noise[k]
        lp1 += a_hi * (n - lp1)
        lp2 += a_lo * (n - lp2)
        bp = lp1 - lp2

        # 3 记 11ms 微错位掌击 + 清脆响指木质谐波
        burst = (
            math.exp(-((dt - 0.000) / 0.007) ** 2) * 0.65
            + math.exp(-((dt - 0.011) / 0.007) ** 2) * 0.82
            + math.exp(-((dt - 0.021) / 0.048) ** 2) * 1.00
        )
        snap = math.sin(two_pi * 2480.0 * dt) * math.exp(-dt * 75.0) * 0.25
        val = (bp * burst + snap) * gain

        il = start + k
        ir = start + k + spread_n
        if 0 <= il < TOTAL_SAMPLES:
            buf_l[il] += val * 0.96
        if 0 <= ir < TOTAL_SAMPLES:
            buf_r[ir] += val * 0.96


def add_hihat(buf_l: array, buf_r: array, t0: float, gain: float = 0.15, open_hat: bool = False, pan: float = 0.0) -> None:
    """细腻晶莹的 House 高频踩镲（高通差分噪声 + 金属泛音）。"""
    start = int(round(t0 * SAMPLE_RATE))
    decay = 16.0 if open_hat else 68.0
    dur_n = int((0.20 if open_hat else 0.065) * SAMPLE_RATE)
    noise = make_noise_stream(dur_n, seed=int(t0 * 100000) + 313)

    prev = 0.0
    prev2 = 0.0
    pan_l = math.cos((pan + 1.0) * math.pi * 0.25)
    pan_r = math.sin((pan + 1.0) * math.pi * 0.25)
    two_pi = 2.0 * math.pi

    for k in range(dur_n):
        idx = start + k
        if idx < 0 or idx >= TOTAL_SAMPLES:
            continue
        dt = k / SAMPLE_RATE
        n = noise[k]
        # 二阶差分强高通（保留 >6kHz 金属细腻沙沙声）
        hp = n - 1.65 * prev + 0.72 * prev2
        prev2 = prev
        prev = n
        shimmer = (
            math.sin(two_pi * 6840.0 * dt) * 0.18
            + math.sin(two_pi * 9210.0 * dt) * 0.14
        )
        env = math.exp(-dt * decay) * (1.0 - math.exp(-dt * 1200.0))
        val = (hp * 0.52 + shimmer) * env * gain
        buf_l[idx] += val * pan_l
        buf_r[idx] += val * pan_r


def add_synth_chord_stab(
    buf_l: array,
    buf_r: array,
    t0: float,
    midi_notes: List[int],
    dur: float = 0.85,
    gain: float = 0.22,
) -> None:
    """高级都市时尚电钢 / Warm Pluck 和弦（轻微立体声失谐，丰润有杂志秀场感）。"""
    start = int(round(t0 * SAMPLE_RATE))
    dur_n = int(dur * SAMPLE_RATE)
    end = min(TOTAL_SAMPLES, start + dur_n)
    two_pi = 2.0 * math.pi

    freqs = [midi_to_hz(m) for m in midi_notes]
    n_notes = max(len(freqs), 1)
    inv_n = 1.0 / n_notes

    for i in range(max(0, start), end):
        dt = (i - start) / SAMPLE_RATE
        attack = 1.0 - math.exp(-dt * 160.0)
        decay = math.exp(-dt * 3.1)
        bright_decay = math.exp(-dt * 9.5)
        env = attack * decay

        sl = 0.0
        sr = 0.0
        for ni, f in enumerate(freqs):
            det = 1.0 + (0.0022 if ni % 2 == 0 else -0.0022)
            # 温暖基频 + 偶次柔美泛音（起音略亮，迅速柔化）
            w_l = (
                math.sin(two_pi * f * dt)
                + 0.34 * bright_decay * math.sin(two_pi * 2.0 * f * dt)
                + 0.12 * bright_decay * math.sin(two_pi * 3.0 * f * dt)
            )
            w_r = (
                math.sin(two_pi * f * det * dt + 0.18)
                + 0.34 * bright_decay * math.sin(two_pi * 2.0 * f * det * dt)
                + 0.12 * bright_decay * math.sin(two_pi * 3.0 * f * det * dt)
            )
            sl += w_l
            sr += w_r

        buf_l[i] += sl * inv_n * env * gain
        buf_r[i] += sr * inv_n * env * gain


def add_bass_note(buf_l: array, buf_r: array, t0: float, midi: int, dur: float, gain: float = 0.28) -> None:
    """紧实有弹性的 Deep House 贝斯脉冲。"""
    start = int(round(t0 * SAMPLE_RATE))
    dur_n = int(dur * SAMPLE_RATE)
    end = min(TOTAL_SAMPLES, start + dur_n)
    f = midi_to_hz(midi)
    two_pi = 2.0 * math.pi

    for i in range(max(0, start), end):
        dt = (i - start) / SAMPLE_RATE
        env = (1.0 - math.exp(-dt * 240.0)) * math.exp(-dt * 5.2)
        if dt > dur - 0.03:
            env *= max(0.0, (dur - dt) / 0.03)
        harm = math.exp(-dt * 12.0)
        val = (
            math.sin(two_pi * f * dt) * 0.78
            + math.sin(two_pi * 2.0 * f * dt) * (0.28 + 0.22 * harm)
            + math.sin(two_pi * 3.0 * f * dt) * (0.10 * harm)
        )
        sample = math.tanh(val * 1.25) * env * gain
        buf_l[i] += sample
        buf_r[i] += sample


def add_air_riser(buf_l: array, buf_r: array, t_peak: float, span: float = 0.48, gain: float = 0.14) -> None:
    """换装重鼓点前的轻盈空气感扫频 Riser（呼应 180° 背面高速鞭甩与色卡冲出）。"""
    t0 = max(0.0, t_peak - span)
    start = int(round(t0 * SAMPLE_RATE))
    dur_n = int(round((t_peak - t0) * SAMPLE_RATE))
    if dur_n <= 10:
        return
    noise = make_noise_stream(dur_n, seed=int(t_peak * 1000) + 909)
    lp = 0.0
    for k in range(dur_n):
        idx = start + k
        if idx >= TOTAL_SAMPLES:
            break
        u = k / float(dur_n)
        # 随接近重拍平滑打开滤波器并渐强，到重拍瞬间利落截断留出呼吸感
        alpha = 0.03 + 0.55 * (u ** 2.2)
        lp += alpha * (noise[k] - lp)
        env = (u ** 2.4) * (1.0 - max(0.0, (u - 0.94) / 0.06))
        val = lp * env * gain
        buf_l[idx] += val * (0.85 + 0.15 * math.sin(u * 12.0))
        buf_r[idx] += val * (0.85 - 0.15 * math.sin(u * 12.0))


def synthesize_fashion_beat() -> Tuple[array, array]:
    buf_l = array("d", [0.0]) * TOTAL_SAMPLES
    buf_r = array("d", [0.0]) * TOTAL_SAMPLES

    # 1. 开场黑白推进段（0.00s ~ 2.26s）：精致铺垫脉冲 + 轻踩镲 + 渐进空气 Riser
    intro_chords = [
        (0.06, [53, 60, 64, 67], 0.95, 0.14),   # Fmaj9 柔美铺垫
        (1.16, [55, 62, 65, 69], 0.90, 0.16),   # G9sus4 上行张力
    ]
    for t0, notes, dur, g in intro_chords:
        add_synth_chord_stab(buf_l, buf_r, t0, notes, dur=dur, gain=g)

    for k in range(4):
        tk = 0.12 + k * STEP_BEAT_SEC
        if tk < 2.15:
            add_kick(buf_l, buf_r, tk, gain=0.36 + 0.08 * k, punch=0.72)
            add_hihat(buf_l, buf_r, tk + STEP_BEAT_SEC * 0.5, gain=0.11, open_hat=(k == 3), pan=0.18 if k % 2 == 0 else -0.18)

    # 2. 五个彩色变装主小节（精准锚定 5 处主重音鼓点！）
    # 和弦进行：Am9 -> Fmaj9 -> Dm9 -> G13 -> Am9（高级T台都市律动）
    section_harmony = [
        ([57, 64, 67, 71, 74], [45, 45, 48, 43]),  # Look 1 · Am9
        ([53, 60, 64, 67, 72], [41, 41, 45, 43]),  # Look 2 · Fmaj9
        ([50, 57, 60, 64, 69], [38, 38, 41, 43]),  # Look 3 · Dm9
        ([55, 62, 65, 69, 71], [43, 43, 47, 45]),  # Look 4 · G13
        ([57, 64, 67, 71, 76], [45, 45, 48, 45]),  # Look 5 · Am9 华丽收尾
    ]

    for sec_idx, t_main in enumerate(MAIN_BEATS_SEC):
        chord_notes, bass_seq = section_harmony[sec_idx]
        t_next = MAIN_BEATS_SEC[sec_idx + 1] if sec_idx + 1 < len(MAIN_BEATS_SEC) else DURATION_SEC
        bar_len = t_next - t_main
        beat_dt = bar_len / 4.0

        # 每个主重音前 0.42s 注入清透空气 Riser（正好托起 180° 背面鞭甩）
        add_air_riser(buf_l, buf_r, t_main, span=0.44 if sec_idx == 0 else 0.36, gain=0.16 if sec_idx == 0 else 0.12)

        # 第 1 拍主重音（全小节最饱满强拍！）
        add_kick(buf_l, buf_r, t_main, gain=0.92, punch=1.12)
        add_clap_snap(buf_l, buf_r, t_main, gain=0.38)
        add_synth_chord_stab(buf_l, buf_r, t_main, chord_notes, dur=1.05, gain=0.26)
        add_bass_note(buf_l, buf_r, t_main, bass_seq[0], dur=beat_dt * 0.85, gain=0.32)

        # 第 2、3、4 拍（4-on-the-floor 利落走秀律动 + 切分电钢点缀 + 16 分踩镲）
        for b in range(4):
            tb = t_main + b * beat_dt
            if tb >= DURATION_SEC - 0.18:
                break
            if b > 0:
                add_kick(buf_l, buf_r, tb, gain=0.72 if b == 2 else 0.62, punch=0.92)
                add_bass_note(buf_l, buf_r, tb, bass_seq[b], dur=beat_dt * 0.78, gain=0.25)
            if b in (1, 3):
                add_clap_snap(buf_l, buf_r, tb, gain=0.32)
            if b == 2:
                # 第 3 拍叠加短促明快电钢回响
                add_synth_chord_stab(buf_l, buf_r, tb + beat_dt * 0.5, chord_notes[1:], dur=0.45, gain=0.15)

            # 每拍 4 个 16 分音符律动踩镲
            for sub in range(4):
                ts = tb + sub * (beat_dt * 0.25)
                if ts >= DURATION_SEC - 0.12:
                    break
                if sub == 0:
                    add_hihat(buf_l, buf_r, ts, gain=0.07, open_hat=False, pan=-0.12)
                elif sub == 2:
                    add_hihat(buf_l, buf_r, ts, gain=0.17, open_hat=(b in (1, 3)), pan=0.22 if b % 2 == 0 else -0.22)
                else:
                    add_hihat(buf_l, buf_r, ts, gain=0.06, open_hat=False, pan=0.10 if sub == 1 else -0.10)

    # 3. 轻度母带软限幅 + 结尾顺滑淡出 + 峰值归一化至 -1.0 dBFS
    fade_n = int(0.32 * SAMPLE_RATE)
    peak = 1e-6
    for i in range(TOTAL_SAMPLES):
        if i >= TOTAL_SAMPLES - fade_n:
            u = (TOTAL_SAMPLES - 1 - i) / float(max(fade_n, 1))
            fade = u * u * (3.0 - 2.0 * u)
            buf_l[i] *= fade
            buf_r[i] *= fade
        # 温和母带饱和（提升响度同时避免削波破音）
        buf_l[i] = math.tanh(buf_l[i] * 1.12)
        buf_r[i] = math.tanh(buf_r[i] * 1.12)
        a = max(abs(buf_l[i]), abs(buf_r[i]))
        if a > peak:
            peak = a

    target_peak = 0.891  # 约 -1.0 dBFS
    norm = target_peak / peak
    for i in range(TOTAL_SAMPLES):
        buf_l[i] *= norm
        buf_r[i] *= norm

    return buf_l, buf_r


def write_wav_16bit_stereo(out_path: Path, buf_l: array, buf_r: array) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pcm = array("h")
    scale = 32767.0
    for i in range(TOTAL_SAMPLES):
        vl = max(-32767, min(32767, int(round(buf_l[i] * scale))))
        vr = max(-32767, min(32767, int(round(buf_r[i] * scale))))
        pcm.append(vl)
        pcm.append(vr)

    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def main() -> None:
    parser = argparse.ArgumentParser(
        description="生成 13.433 秒 · 108.1 BPM 免版权走秀风卡点节拍 WAV（纯 Python 标准库）"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("./remotion-swatch/public/audio/bgm.wav"),
        help="输出 WAV 路径（默认 ./remotion-swatch/public/audio/bgm.wav）",
    )
    args = parser.parse_args()

    print(f"[BeatGen] 正在合成 13.433s @ 48kHz 立体声 · 108.1 BPM 免版权卡点节拍...")
    buf_l, buf_r = synthesize_fashion_beat()
    write_wav_16bit_stereo(args.output, buf_l, buf_r)
    size_kb = args.output.stat().st_size / 1024.0
    print(f"[OK] 已生成免版权卡点音轨 -> {args.output} ({size_kb:.1f} KB)")
    print(f"     5 处主重音精准踩点: {', '.join(f'{t:.3f}s' for t in MAIN_BEATS_SEC)}")


if __name__ == "__main__":
    main()
