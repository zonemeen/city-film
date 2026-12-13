"""Frame-accurate hard cuts, overlays, review, and local delivery."""
import json
import math
import subprocess as sp
import tempfile
import zipfile
from pathlib import Path

from city_film import FF, audio_hash, probe, require, run, write_csv


def timeline(d):
    start = 0
    for i, s in enumerate(d["shots"], 1):
        yield i, start, s["end"], s
        start = s["end"]


def stamp(f, fps, srt=False):
    scale = 1000 if srt else 100
    units = round(f * scale / fps) if srt else f * scale // fps
    sec, fraction = divmod(units, scale)
    hr, sec = divmod(sec, 3600)
    minute, sec = divmod(sec, 60)
    if srt:
        return f"{hr:02}:{minute:02}:{sec:02},{fraction:03}"
    return f"{hr}:{minute:02}:{sec:02}.{fraction:02}"


def captions(out, d):
    fps = d["fps"]
    w = round(1080 * d["size"][0] / d["size"][1])
    lines = [f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: 1080
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,{d['font_zh']},73,&H00FFFFFE,&H00000000,&H00000000,&H78000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""]
    srt = []
    rows = [["镜号", "首帧", "尾帧不含", "时长帧", "起始秒", "画面", "素材号", "来源", "蓝晒", "首个源帧", "步长", "定格帧", "动作落帧", "中文", "英文"]]
    for i, a, b, s in timeline(d):
        rows.append([i, a, b, b-a, round(a/fps, 6), s["role"], s["asset"], s["source"],
                     int(s.get("blueprint", False)), s.get("start", ""), s.get("step", ""), s.get("hold", 0),
                     a + s["hit"] if "hit" in s else "", s["zh"], s["en"]])
        dark, hero = s.get("dark"), s.get("hero")
        color, halo = ("181210", "DBF4FF") if dark else ("F5FBFF", "090506")
        y = round(1080 * s.get("caption_y", 0.245 if hero else 0.254))
        cue = {}
        for lang in ("zh", "en"):
            text = s[lang].strip()
            if not text:
                continue
            en = lang == "en"
            first = a + (s.get("en_in", s.get("text_in", 0)) if en else s.get("text_in", 0))
            cue[lang] = (first, text)
            pos = y + ((106 if hero else 90) if en and s["zh"] else 0)
            base = (49 if hero else 46) if en else (149 if hero else 73)
            width = sum(1 if ord(c) > 255 else 0.62 for c in text)
            size = min(base, int(w * 0.8 / max(width, 1)))
            spacing = min(2 if en else (11 if hero else 4.7), size * 0.07)
            attr = (rf"\an5\q2\fn{d['font_'+lang]}\fs{size}\fsp{spacing:g}"
                    rf"\pos({(w+spacing)/2:g},{pos})")
            for level, deco in [
                (0, rf"\bord3\1a&H80&\3a&H80&\1c&H{halo}&\3c&H{halo}&\blur6"),
                (1, rf"\bord0.26\1c&H{color}&\3c&H{color}&"),
            ]:
                lines.append(f"Dialogue: {level},{stamp(first, fps)},{stamp(b, fps)},Main,,0,0,0,,"
                             + "{" + attr + deco + "}" + text)
        changes = sorted(set(t for t, _ in cue.values()) | {b})
        for first, last in zip(changes, changes[1:]):
            words = "\n".join(text for t, text in cue.values() if t <= first)
            srt.append(f"{len(srt)+1}\n{stamp(first,fps,True)} --> {stamp(last,fps,True)}\n{words}\n")
    (out/"captions.ass").write_text("\n".join(lines)+"\n", encoding="utf-8-sig")
    (out/"captions.srt").write_text("\n".join(srt), encoding="utf-8-sig")
    write_csv(out/"timeline.csv", rows)


def frames(shot, pair, length, size):
    pic, movie = pair
    w, h = size
    count = length - shot.get("hold", 0) if movie else 1
    filters = []
    if movie:
        start, step = shot.get("start", 0), shot.get("step", 1)
        filters += [f"trim=start_frame={start}:end_frame={start+step*(count-1)+1}"]
        if step > 1:
            filters += [f"select='not(mod(n,{step}))'"]
    z, x, y = [shot.get(k, default) for k, default in (("zoom", 1), ("x", 0.5), ("y", 0.5))]
    sw, sh = [math.ceil(k*z/2)*2 for k in (w, h)]
    filters += [f"scale={sw}:{sh}:force_original_aspect_ratio=increase:force_divisible_by=2:"
                "flags=lanczos+accurate_rnd:out_color_matrix=bt709:out_range=tv",
                f"crop={w}:{h}:(iw-ow)*{x}:(ih-oh)*{y}", "setsar=1"]
    if shot.get("blueprint"):
        filters += ["format=gray", "edgedetect=mode=wires:low=0.031:high=0.075", "format=gbrp",
                    "lutrgb=r='15+val*1.48':g='41+val*1.44':b='78+val*1.24'",
                    f"drawgrid=width={max(w//36,8)}:height={max(w//36,8)}:t=1:c=0x91c4fc@0.055",
                    "scale=out_color_matrix=bt709:out_range=tv"]
    elif "grade" in shot:
        sat, contrast, light = map(float, shot["grade"])
        filters += [f"eq=saturation={sat}:contrast={contrast}:brightness={light}"]
    filters += ["format=yuv420p"]
    cmd = FF + ["-i", movie or pic, "-an", "-vf", ",".join(filters),
                "-frames:v", str(count), "-fps_mode", "passthrough", "-f", "rawvideo", "-"]
    stride = w*h*3//2
    with sp.Popen(cmd, stdout=sp.PIPE) as reader:
        try:
            for _ in range(count):
                frame = reader.stdout.read(stride)
                require(len(frame) == stride, f"{movie or pic} 解码帧不足")
                yield frame
        finally:
            reader.stdout.close()
        require(reader.wait() == 0, f"{movie or pic} 解码错误")
    for _ in range(length-count):
        yield frame


def encode(out, d, sources, music):
    fps, (w, h) = d["fps"], d["size"]
    keys = "expr:" + "+".join(f"eq(n,{a})" for _, a, _, _ in timeline(d))
    args = FF + ["-filter_complex_threads", "2", "-f", "rawvideo", "-framerate", str(fps),
                 "-video_size", f"{w}x{h}", "-pixel_format", "yuv420p", "-colorspace", "bt709",
                 "-color_range", "tv", "-i", "pipe:0"]
    if music:
        args.extend(["-i", music])
    args.extend(["-filter_complex", "[0:v]setsar=1,split=2[clean][base];[base]ass=filename=captions.ass[main]"])
    for name in ("main", "clean"):
        args.extend(["-map", f"[{name}]"])
        if music:
            args.extend(["-map", "1:a:0", "-c:a", "copy"])
        args.extend(["-map_metadata", "-1", "-c:v", "libx264", "-threads:v", "3", "-preset", "fast",
                     "-crf", "15", "-bf", "0", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
                     "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                     "-fps_mode", "passthrough", "-video_track_timescale", str(fps*1000),
                     "-g", str(d["shots"][-1]["end"]+1), "-sc_threshold", "0",
                     "-force_key_frames", keys, "-movflags", "+faststart", name + ".mp4"])
    with sp.Popen(args, cwd=out, stdin=sp.PIPE) as enc:
        try:
            for (i, a, b, s), pair in zip(timeline(d), sources):
                for frame in frames(s, pair, b-a, (w, h)):
                    enc.stdin.write(frame)
        finally:
            enc.stdin.close()
        require(enc.wait() == 0, "编码失败，请检查 FFmpeg 是否支持 libx264 和 ass")


def board(out, d):
    seq = [a + (b-a)//2 for _, a, b, _ in timeline(d)]
    cols = 4 if len(seq) >= 4 else len(seq)
    rows = math.ceil(len(seq)/cols)
    expr = "+".join(f"eq(n,{f})" for f in seq)
    vf = f"select='{expr}',scale=384:-2,tile={cols}x{rows}:padding=3:margin=3:color=0x191919"
    run(FF + ["-i", out/"main.mp4", "-an", "-vf", vf, "-frames:v", "1", "-q:v", "2", out/"board.jpg"])
    require((out/"board.jpg").is_file(), "总览生成失败")


def verify(out, plan):
    meta = json.loads((out/"export.json").read_text(encoding="utf-8"))
    fps = plan["fps"]
    keys = [a for _, a, _, _ in timeline(plan)]
    n = plan["shots"][-1]["end"]
    require(meta["plan"] == plan, "分镜表在导出后发生变化，请按本版计划复核")
    for name in ("main", "clean"):
        path = out / (name + ".mp4")
        v = probe(path)
        require([v["width"], v["height"]] == meta["size"] and v["avg_frame_rate"] == f"{fps}/1",
                f"{name} 分辨率或帧率错误")
        info = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                               "frame=key_frame,pts_time", "-of", "json", path]))["frames"]
        require(len(info) == n and all(abs(float(r["pts_time"])-i/fps) < 0.00001 for i, r in enumerate(info)),
                f"{name} 帧数或时间戳错误")
        require([i for i, r in enumerate(info) if r["key_frame"]] == keys, f"{name} 关键帧与计划不符")
        if meta["audio_sha256"]:
            require(audio_hash(path) == meta["audio_sha256"], "原配乐与成片音频包不同")
            run(FF + ["-i", path, "-map", "0:a:0", "-f", "null", "-"])
        else:
            streams = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_streams", "-of", "json", path]))
            require(not streams["streams"], "静音版存在音轨")
    print(f"技术检查通过，双版本各 {n} 帧，{fps} fps，{len(keys)-1} 个切点均有关键帧。还需目检总览并听审。")


def pack(p, out, d, sources, music):
    clips = out / "clips"
    clips.mkdir()
    edges = [str(a) for _, a, _, _ in timeline(d) if a]
    cmd = FF + ["-i", out/"clean.mp4", "-map", "0:v:0", "-an", "-c:v", "copy"]
    if edges:
        run(cmd + ["-f", "segment", "-segment_frames", ",".join(edges), "-segment_start_number", "1",
                   "-reset_timestamps", "1", "-segment_format_options", "movflags=+faststart",
                   clips/"%02d.mp4"])
    else:
        run(cmd + [clips/"01.mp4"])
    paths = {p/"plan.json", p/"sources.csv"}
    for pair in sources:
        paths.update(src for src in pair if src)
    if music:
        paths.add(music)
    for i, a, b, _ in timeline(d):
        v = probe(clips/f"{i:02}.mp4", count=True)
        require(int(v["nb_read_frames"]) == b-a and abs(float(v["start_time"])) < 1e-5, f"第 {i} 段分镜不符")
    with zipfile.ZipFile(out/"edit.zip", "x", compression=zipfile.ZIP_STORED) as z:
        for path in sorted(paths):
            z.write(path, str(path.relative_to(p)))
        for name in ("captions.ass", "captions.srt", "timeline.csv", "board.jpg", "export.json"):
            z.write(out/name, name)
        for path in sorted(clips.glob("*.mp4")):
            z.write(path, "clips/"+path.name)
    with zipfile.ZipFile(out/"edit.zip") as z:
        require(z.testzip() is None, "素材包校验失败")


def export(args, data, sources):
    p = args.project
    require(not (args.draft and args.pack), "预览不能作为正式剪辑包")
    name = "draft" if args.draft else "release"
    target = (args.out or p/(name + ("-silent" if args.silent else ""))).resolve()
    require(not target.exists(), f"{target} 已存在，使用 --out 另存新版")
    target.parent.mkdir(exist_ok=True, parents=True)
    music = None if args.silent else p/"music.m4a"
    size = data["size"]
    if args.draft:
        size = [max(2, 2*round(v * min(1, 640/max(size))/2)) for v in size]
    effective = dict(data, size=size)
    if args.draft:
        effective["shots"] = [dict(s, source="still") if not pair[1] else s
                              for s, pair in zip(data["shots"], sources)]
    meta = dict(plan=data, size=size, draft=args.draft,
                fallback=[i for (i, _, _, s), pair in zip(timeline(data), sources) if s["source"]=="flow" and not pair[1]],
                audio_sha256=audio_hash(music) if music else None)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".city-film-") as tmp:
        out = Path(tmp)/"result"
        out.mkdir()
        (out/"export.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        captions(out, effective)
        encode(out, effective, sources, music)
        verify(out, data)
        board(out, effective)
        if args.pack:
            pack(p, out, data, sources, music)
        out.rename(target)
    print(target)
