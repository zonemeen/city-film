#!/usr/bin/env python3
"""Find candidate hard cuts and sound attacks. No network or source changes."""
import argparse
import array
import json
import math
import statistics as stat
import sys
from pathlib import Path
import subprocess as sp

sys.dont_write_bytecode = True
from city_film import FF, probe, require, run, write_csv


def cuts(args):
    v = probe(args.file)
    info = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                           "frame=best_effort_timestamp_time", "-of", "json", args.file]))["frames"]
    stride = 80 * 46
    cmd = FF + ["-i", args.file, "-map", "0:v:0", "-an", "-vf", "scale=80:46:flags=area,format=rgb24",
                "-fps_mode", "passthrough", "-f", "rawvideo", "-"]
    scores = []
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        prev = proc.stdout.read(stride*3)
        while True:
            cur = proc.stdout.read(stride*3)
            if not cur:
                break
            scores.append(sum(abs(x-y) for x, y in zip(prev, cur)) / (stride*3))
            prev = cur
        require(proc.wait() == 0 and len(info) == len(scores)+1, "解码帧与时间戳不一致")
    require(0 <= args.shots <= len(info), "镜数必须在视频帧总数以内")
    rank = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
    if args.shots:
        picks = set(rank[:args.shots-1])
    else:
        picks = {k for k in rank if scores[k] >= args.threshold}
    rows = [["新镜首帧", "源文件时间戳秒", "相邻画面平均绝对差", "候选切点"]]
    for k, diff in enumerate(scores):
        rows.append([k+1, info[k+1].get("best_effort_timestamp_time", ""), round(diff, 4), int(k in picks)])
    write_csv(args.csv, rows)
    print("源平均帧率", v["avg_frame_rate"], "候选帧边界", [0] + sorted(i+1 for i in picks) + [len(info)])
    print("闪光、快速运动和同构线稿会影响差分。逐个复看候选点前后，变帧率请用实际时间戳。")


def energy(args, bass):
    # 10 ms RMS curves at 12 kHz, with a separate low end to catch softer drum hits.
    cmd = FF + ["-ss", str(args.start), "-i", args.file, "-t", str(args.seconds), "-map", "0:a:0"]
    if bass:
        cmd += ["-af", "lowpass=f=150:p=2"]
    buf = array.array("f", run(cmd + ["-ac", "1", "-ar", "12000", "-f", "f32le", "-"]))
    if sys.byteorder != "little":
        buf.byteswap()
    return [math.sqrt(sum(f*f for f in buf[i:i+120])/120) for i in range(0, len(buf)-119, 120)]


def attacks(curve):
    peak = max(curve, default=0) or 1
    normalized = [math.log1p(x / peak * 50) for x in curve]
    return [max(0, val - sum(normalized[max(0, i-5):i])/min(5, i)) if i else 0
            for i, val in enumerate(normalized)]


def beats(args):
    require(args.seconds > 0 and args.start >= 0 and args.fps > 0, "起始时间、片长或帧率错误")
    full, low = energy(args, False), energy(args, True)
    strength = [max(a, b) + 0.35*min(a, b) for a, b in zip(attacks(full), attacks(low))]
    require(len(strength) >= 10, "音频时间范围不足")
    threshold = max(0.18, stat.median(strength) + 0.55*stat.pstdev(strength))
    picks = set()
    for i in sorted(range(len(strength)), key=strength.__getitem__, reverse=True):
        if strength[i] < threshold:
            break
        if not any(j in picks for j in range(i-8, i+9)):
            picks.add(i)
    rows = [["片内秒", "源音轨秒", "最近帧", "帧偏差毫秒", "瞬态强度", "低频RMS", "全频RMS"]]
    for i in sorted(picks):
        t = i/100
        frame = round(t * args.fps)
        rows.append([t, round(args.start+t, 4), frame, round(1000*(frame/args.fps-t), 2),
                     round(strength[i], 3), round(low[i], 5), round(full[i], 5)])
    write_csv(args.csv, rows)
    print(len(picks), "个候选起音。先试听低频重拍和乐句转折，再区分切镜与镜内动作。")


def main():
    ap = argparse.ArgumentParser(description="短参考片和配乐的本地分析工具")
    sub = ap.add_subparsers(dest="mode", required=True)
    for kind in ("cuts", "beats"):
        parser = sub.add_parser(kind)
        parser.add_argument("file", type=Path)
        parser.add_argument("csv", type=Path)
        if kind == "cuts":
            parser.add_argument("--shots", type=int, default=0, help="已知镜头数量，按画面差取候选")
            parser.add_argument("--threshold", type=float, default=17)
        else:
            parser.add_argument("--start", type=float, default=0)
            parser.add_argument("--seconds", type=float, default=30)
            parser.add_argument("--fps", type=float, default=29)
    args = ap.parse_args()
    args.file = args.file.resolve()
    (cuts if args.mode == "cuts" else beats)(args)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sp.CalledProcessError, KeyError) as exc:
        sys.exit(f"分析未完成 • {exc}")
