#!/usr/bin/env python3
"""Build the optional 72-frame macOS demonstration, leaving the body unmodified."""
import argparse
import json
import math
import shutil
import struct
import subprocess as sp
import sys
import tempfile
import wave
from pathlib import Path

sys.dont_write_bytecode = True
from city_film import FF, probe, require, run
from render import captions


def clicks(path):
    rate = 48000
    out = bytearray()
    for i in range(round(72*rate/29)):
        value = 0
        for frame, pitch in ((8, 645), (27, 818), (58, 990)):
            t = i/rate - frame/29
            if 0 <= t < 0.12:
                value += (math.sin(2*math.pi*pitch*t) + .3*math.sin(2*math.pi*2.2*pitch*t))*math.exp(-65*t)
        out.extend(struct.pack("<h", round(5600*value)))
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        f.writeframes(out)


def main():
    ap = argparse.ArgumentParser(description="为 29 fps 横屏正片单独添加操作演示片头")
    ap.add_argument("release", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--city", required=True)
    ap.add_argument("--before", default="标准模型")
    ap.add_argument("--after", default="图像模型")
    ap.add_argument("--text")
    args = ap.parse_args()
    dest = args.out.resolve()
    meta = json.loads((args.release/"export.json").read_text(encoding="utf-8"))
    d = meta["plan"]
    require(not dest.exists(), "输出目录已存在，请另选路径")
    require(meta["size"] == [1920, 1080] and d["fps"] == 29 and not meta["draft"], "片头要求 1080p 横屏、29 fps 正片")
    require(shutil.which("swiftc") and sys.platform == "darwin", "绘制操作片头需要 macOS 与 Swift")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        p = Path(tmp)
        out = p/"delivery"
        out.mkdir()
        exe = p/"intro"
        run(["swiftc", Path(__file__).with_name("Intro.swift"), "-o", exe])
        title = args.text or f"用一道圆弧，拍出我的家乡{args.city}。"
        opts = ["-c:v", "libx264", "-preset", "fast", "-crf", "15", "-bf", "0", "-pix_fmt", "yuv420p",
                "-video_track_timescale", "29000", "-movflags", "+faststart"]
        with sp.Popen([exe, title, args.before, args.after], stdout=sp.PIPE) as painter:
            try:
                run(FF + ["-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1920x1080", "-framerate", "29",
                          "-i", "pipe:0", "-vf", "scale=out_color_matrix=bt709:out_range=tv,setsar=1"]
                    + opts + [out/"opening.mp4"], stdin=painter.stdout)
            finally:
                painter.stdout.close()
            require(painter.wait() == 0, "片头绘制失败")
        n = 72 + d["shots"][-1]["end"]
        require(int(probe(out/"opening.mp4", count=True)["nb_read_frames"]) == 72, "操作片头长度错误")
        shifted = [dict(s, end=s["end"]+72) for s in d["shots"]]
        blank = dict(end=72, zh="", en="", source="intro", role="操作演示", asset="intro")
        captions(out, dict(d, shots=[blank]+shifted))
        inputs = ["-i", out/"opening.mp4", "-i", args.release/"main.mp4"]
        graph = ("[1:v]fade=t=in:s=0:n=7:c=0xfff6e4[v];"
                 "[0:v][v]concat=n=2:v=1:a=0,fps=29[full]")
        maps = ["-map", "[full]"]
        if meta["audio_sha256"]:
            clicks(out/"clicks.wav")
            inputs.extend(["-i", out/"clicks.wav"])
            graph += (";[2:a]aformat=sample_rates=48000:channel_layouts=stereo[c];"
                      "[1:a]aresample=48000,aformat=channel_layouts=stereo[b];"
                      "[c][b]concat=n=2:v=0:a=1[sound]")
            maps.extend(["-map", "[sound]", "-c:a", "aac", "-b:a", "256k"])
        run(FF + inputs + ["-filter_complex", graph] + maps + opts + [out/"full.mp4"])
        require(int(probe(out/"full.mp4", count=True)["nb_read_frames"]) == n, "完整片长度错误")
        out.rename(dest)
    print(dest/"full.mp4", n, "帧。正片独立保留，完整版画面与字幕顺延 72 帧。")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, sp.CalledProcessError) as e:
        sys.exit(f"未完成片头 • {e}")
