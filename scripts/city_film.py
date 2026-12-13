#!/usr/bin/env python3
"""Local project tools for the city-film skill. Requires Python 3.9+, FFmpeg and FFprobe."""
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess as sp
import sys
import tempfile
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
PRESETS = json.loads((ROOT / "assets/presets.json").read_text(encoding="utf-8"))
STYLES = PRESETS["styles"]
FF = ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-xerror", "-threads", "2", "-filter_threads", "2"]


def require(test, message):
    if not test:
        raise ValueError(message)


def run(cmd, **options):
    return sp.check_output([str(a) for a in cmd], **options)


def probe(path, stream="v:0", count=False):
    args = ["ffprobe", "-v", "error", "-select_streams", stream, "-show_streams", "-of", "json"]
    streams = json.loads(run(args + (["-count_frames"] if count else []) + [path]))["streams"]
    require(streams, f"{path} 缺少 {stream}")
    return streams[0]


def audio_hash(path):
    value = run(FF + ["-i", path, "-map", "0:a:0", "-c", "copy", "-f", "hash", "-"])
    return value.decode().strip().split("=")[-1]


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_csv(path, rows):
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)


def init(args):
    p = args.project
    style = STYLES[args.style]
    key = style["timeline"]
    table = PRESETS["timelines"][key]
    data = dict(city=args.city, title=args.title or args.city, style=args.style, fps=table["fps"],
                size=[1920, 1080], font_zh="Songti SC", font_en="DIN Condensed")
    shots = []
    for i, (end, role) in enumerate(zip(table["edges"][1:], style["roles"]), 1):
        same = {6: 7, 39: 1} if key == "town" else {}
        if key == "food":
            same = {12: 11, 16: 15, 24: 9, 25: 18, 26: 20, 27: 23}
        asset = same.get(i, i)
        s = dict(end=end, role=role, asset=f"{asset:02d}",
                 source="flow" if i in style["motion"] else "still", zh="", en="")
        if s["source"] == "flow":
            s.update(start=0, step=1)
        if key == "town":
            if i in (1, 39):
                s.update(zh=args.city, hero=True, dark=True, start=68 if i == 1 else 0)
            if i == 6:
                s["blueprint"] = True
            if i == 7 and args.style == "xiping":
                s["start"] = 8
            if i == 38:
                s.update(zh="这里是", en="THIS IS")
        if key == "arc":
            if i == 36:
                s["zh"] = args.city
            if i == 38:
                s.update(hold=25, hero=True, zh=data["title"], text_in=24)
        if key == "food":
            if i in same:
                s.update(zoom=1.5, detail=True)
                if s["source"] == "flow":
                    s["start"] = {12: 26, 16: 26, 25: 10, 27: 7}[i]
            if i in (11, 15, 21, 23):
                s["hit"] = {11: 13, 15: 13, 21: 8, 23: 13}[i]
            if i == 28:
                s.update(hero=True, zh=data["title"], text_in=16, en_in=21)
        shots.append(s)
    require(not p.exists() or (p.is_dir() and not any(p.iterdir())), f"目录已存在且非空，续做请读 {p}/plan.json")
    p.mkdir(parents=True, exist_ok=True)
    for name in ("stills", "flow", "covers", "review"):
        (p / name).mkdir()
    def dump(x):
        return json.dumps(x, ensure_ascii=False)
    body = json.dumps(data, ensure_ascii=False, indent=2)[:-2] + ',\n  "shots": [\n    '
    (p / "plan.json").write_text(body + ",\n    ".join(map(dump, shots)) + "\n  ]\n}\n", encoding="utf-8")
    rows = [["asset", "画面用途", "参考出处", "Codex提示词", "运动建议", "Flow提示词", "状态与质检"]]
    for asset in sorted({s["asset"] for s in shots}):
        parts = [s for s in shots if s["asset"] == asset]
        flow = any(s["source"] == "flow" for s in parts)
        rows.append([asset, " / ".join(s["role"] for s in parts), "", "", "Flow" if flow else "静帧", "", ""])
    write_csv(p / "sources.csv", rows)
    print(p, style["label"], f"{len(shots)} 镜，{shots[-1]['end']} 帧，{len(rows)-1} 组素材。先按目的地改写角色和字幕。")


def validate(p):
    d = json.loads((p / "plan.json").read_text(encoding="utf-8-sig"))
    require(d["style"] in STYLES, "未知预设")
    require(type(d["fps"]) is int and 1 <= d["fps"] <= 60, "fps 应为 1–60 的整数")
    w, h = d["size"]
    require(all(type(i) is int and i >= 64 and i % 2 == 0 for i in (w, h)), "宽高须为正偶数且至少 64")
    require(d["shots"], "时间线为空")
    for name in ("font_zh", "font_en"):
        require(isinstance(d[name], str) and not set(d[name]) & set(",{}\\\n\r"), "字体名含无效字符")
    prev = 0
    for i, s in enumerate(d["shots"], 1):
        msg = f"第 {i} 镜"
        require(type(s["end"]) is int and s["end"] > prev, msg + " 的 end 必须逐镜递增")
        n = s["end"] - prev
        require(isinstance(s["asset"], str) and s["asset"].isascii() and s["asset"].replace("-", "").replace("_", "").isalnum(), msg + " 素材编号无效")
        require(s["source"] in ("flow", "still"), msg + " source 只能为 flow 或 still")
        for k, default, floor in (("start", 0, 0), ("step", 1, 1), ("hold", 0, 0)):
            require(type(s.get(k, default)) is int and s.get(k, default) >= floor, msg + f" {k} 无效")
        for k in ("hold", "text_in", "en_in", "hit"):
            if k in s:
                require(type(s[k]) is int and 0 <= s[k] < n, msg + f" {k} 必须小于本镜长度 {n}")
        for k in ("x", "y", "caption_y"):
            require(0 <= s.get(k, 0.5) <= 1, msg + f" {k} 必须在 0 到 1 之间")
        require(1 <= s.get("zoom", 1) <= 5, msg + " zoom 请用 1–5")
        for k in ("zh", "en"):
            require(isinstance(s[k], str) and not set(s[k]) & set("{}\\\r\n"), msg + " 字幕请用单行纯文本")
        prev = s["end"]
    return d


def table_for(d):
    return PRESETS["timelines"][STYLES[d["style"]]["timeline"]]


def attach(args, data):
    p, src = args.project, args.src
    table = table_for(data)
    dest = p / "music.m4a"
    require(not dest.exists(), "music.m4a 已存在，换曲请先将旧音轨另存到其他文件名")
    require(args.start >= 0 and (args.custom or args.start == 0), "裁取新音轨请指定 --custom 并给出非负起点")
    if not args.custom:
        require(data["fps"] == table["fps"] and [s["end"] for s in data["shots"]] == table["edges"][1:],
                "时间线已变化，请核对切点后用 --custom")
        if src.is_dir():
            hits = []
            names = table["audio_names"]
            for here, dirs, files in os.walk(src):
                dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "venv")]
                for filename in set(names).intersection(files):
                    hits.append(Path(here) / filename)
            src = next((f for f in sorted(hits, key=lambda f: names.index(f.name))
                        if audio_hash(f) == table["audio_sha256"]), None)
        require(src and src.is_file() and audio_hash(src) == table["audio_sha256"],
                "未匹配该预设的原音轨。请核实本地来源，换配乐时用 --custom 并重新卡点")
    require(src.is_file(), "请提供本地音频或视频文件")
    total = data["shots"][-1]["end"] / data["fps"]
    with tempfile.TemporaryDirectory(dir=p) as temp:
        tmp = Path(temp) / "music.m4a"
        codec = ["-c:a", "copy"]
        if args.custom:
            codec = ["-ss", str(args.start), "-t", str(total), "-c:a", "aac", "-b:a", "256k"]
        run(FF + ["-i", src, "-map", "0:a:0", "-map_metadata", "-1"] + codec + [tmp])
        if not args.custom:
            require(audio_hash(tmp) == table["audio_sha256"], "音轨转封装后数据不符")
        check_audio(tmp, data)
        tmp.rename(dest)
    print(f"已从 {src.name} 导入 {dest}，{'新配乐，需复核节拍' if args.custom else '原预设音频包一致'}")


def check_audio(path, d):
    a = probe(path, "a:0")
    seconds = d["shots"][-1]["end"] / d["fps"]
    require(a["codec_name"] == "aac" and abs(float(a.get("start_time", 0))) < 0.025, "配乐请用从 0 秒起的 AAC 文件")
    require(abs(float(a["duration"]) - seconds) <= 0.105, f"配乐 {a['duration']} 秒与画面 {seconds:.4f} 秒不匹配")
    run(FF + ["-i", path, "-map", "0:a:0", "-f", "null", "-"])


def ingest(args, data):
    p, src = args.project, args.src
    require(args.asset in {s["asset"] for s in data["shots"] if s["source"] == "flow"}, "镜头表中没有这个 Flow 素材号")
    require(src.is_file(), "请指定已下载完成的单条 MP4 或 ZIP")
    dest = p / "flow" / (args.asset + ".mp4")
    (p/"review").mkdir(exist_ok=True)
    dest.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=p) as temp:
        tmp = Path(temp) / "clip.mp4"
        if src.suffix.lower() == ".zip":
            with zipfile.ZipFile(src) as z:
                matches = [entry for entry in z.infolist() if entry.filename == args.member and entry.filename.lower().endswith(".mp4")]
                require(len(matches) == 1, "请用 --member 指定 ZIP 中唯一的完整 MP4 条目名")
                with z.open(matches[0]) as video, tmp.open("xb") as out:
                    shutil.copyfileobj(video, out)
        else:
            require(src.suffix.lower() == ".mp4" and not args.member, "单文件必须为 MP4")
            shutil.copyfile(src, tmp)
        sha = file_hash(tmp)
        for other in dest.parent.glob("*.mp4"):
            if other != dest:
                require(file_hash(other) != sha, f"原片与 {other.name} 相同，复用请直接使用同一素材编号")
        require(not dest.exists() or file_hash(dest) == sha, f"{dest.name} 已存在不同内容，保留原文件")
        v = probe(tmp, count=True)
        n = int(v["nb_read_frames"])
        require(n >= 4, "原片太短")
        pick = "+".join(f"eq(n,{round(f*(n-1)/3)})" for f in range(4))
        vf = f"select='{pick}',scale=320:-2,tile=4x1:padding=3"
        run(FF + ["-i", tmp, "-an", "-vf", vf, "-frames:v", "1", "-q:v", "2", Path(temp)/"check.jpg"])
        if not dest.exists():
            tmp.rename(dest)
        (Path(temp)/"check.jpg").replace(p/"review"/(args.asset + ".jpg"))
        print(dest.name, f"{v['width']}×{v['height']}", v["avg_frame_rate"], n, "帧，检查 review 下的四帧预览")


def gather(p, data, draft=False, silent=False):
    errors, fallback, streams, sources = [], set(), {}, []
    start = 0
    for i, shot in enumerate(data["shots"], 1):
        key = shot["asset"]
        count = shot["end"] - start
        start = shot["end"]
        pics = [f for f in (p / "stills").glob(key + ".*") if f.suffix.lower() in (".png", ".webp", ".jpg", ".jpeg")]
        if len(pics) != 1:
            errors.append(f"{i:02} 缺少或重复的底图 {key}")
            continue
        movie = p / "flow" / (key + ".mp4")
        use_movie = shot["source"] == "flow"
        if use_movie and not movie.is_file():
            if draft:
                fallback.add(key)
                use_movie = False
            else:
                errors.append(f"{i:02} 缺少 Flow 原片 {movie.name}")
                continue
        if use_movie:
            if key not in streams:
                streams[key] = int(probe(movie, count=True)["nb_read_frames"])
            last = shot.get("start", 0) + (count - shot.get("hold", 0) - 1) * shot.get("step", 1)
            if last >= streams[key]:
                errors.append(f"{i:02} 需要读 {key} 第 {last} 帧，源文件末帧为 {streams[key]-1}")
        sources.append((pics[0], movie if use_movie else None))
    if not silent:
        if (p / "music.m4a").is_file():
            check_audio(p / "music.m4a", data)
        else:
            errors.append("缺少 music.m4a。导入配乐或明确使用 --silent")
    if fallback:
        print("仅预览使用静帧占位", ", ".join(sorted(fallback)))
    require(not errors, "\n".join(errors))
    print(f"{len(sources)} 镜，{len(set(pic for pic, _ in sources))} 张底图，{len(streams)} 条动态原片")
    return sources


def main():
    ap = argparse.ArgumentParser(description="城市文旅短片的本地制作工具")
    commands = ap.add_subparsers(dest="action", required=True)
    def sub(name, purpose):
        parser = commands.add_parser(name, help=purpose)
        parser.add_argument("project", type=Path)
        return parser
    new = sub("new", "生成分镜计划及素材清单")
    new.add_argument("--style", choices=STYLES, default="jianshui")
    new.add_argument("--city", required=True)
    new.add_argument("--title")
    music = sub("music", "从已提供的音视频导入配乐，或在指定目录匹配相同音轨")
    music.add_argument("src", type=Path)
    music.add_argument("--custom", action="store_true")
    music.add_argument("--start", type=float, default=0)
    flow = sub("ingest", "按明确的素材编号复制单条 Flow 视频并抽帧")
    flow.add_argument("asset")
    flow.add_argument("src", type=Path)
    flow.add_argument("--member")
    for mode in ("check", "render"):
        parser = sub(mode, "预检素材" if mode == "check" else "输出成片、无字版、双语字幕与总览")
        parser.add_argument("--silent", action="store_true", help="明确输出静音版")
        parser.add_argument("--draft", action="store_true", help="低分辨率预览，缺少的 Flow 片段由底图占位")
        if mode == "render":
            parser.add_argument("--out", type=Path)
            parser.add_argument("--pack", action="store_true", help="附分镜、原片、字幕、配乐与时间表压缩包")
    verify = sub("verify", "按本项目的分镜表核验成片目录")
    verify.add_argument("export", type=Path)
    args = ap.parse_args()
    args.project = args.project.resolve()
    if args.action == "new":
        return init(args)
    data = validate(args.project)
    if args.action == "music":
        return attach(args, data)
    if args.action == "ingest":
        return ingest(args, data)
    import render
    if args.action == "verify":
        return render.verify(args.export.resolve(), data)
    sources = gather(args.project, data, args.draft, args.silent)
    if args.action == "render":
        render.export(args, data, sources)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, TypeError, sp.CalledProcessError, zipfile.BadZipFile) as exc:
        sys.exit(f"city-film 处理未完成 • {exc}")
