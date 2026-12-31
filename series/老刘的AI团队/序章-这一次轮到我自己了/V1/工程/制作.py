"""从相对路径离线复建全片。所有临时文件与导出均写到指定的新目录。"""
import argparse
from array import array
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import wave


HERE = Path(__file__).resolve().parent
VERSION = HERE.parent
FPS = 24
RATE = 48000
FRAME_SAMPLES = RATE // FPS
TITLE = "这一次，轮到我自己了"


def cmd(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def ff(*args, **kwargs):
    return cmd("ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-n", *args, **kwargs)


def read_script():
    scenes = []
    for line in (VERSION / "旁白稿.md").read_text().splitlines():
        if line.startswith("## "):
            number, heading = line[3:].split(maxsplit=1)
            scenes.append({"scene": int(number), "heading": heading, "lines": []})
        elif scenes and line.strip():
            scenes[-1]["lines"].append(line.strip())
    storyboard = json.loads((HERE / "分镜.json").read_text())
    if [s["scene"] for s in scenes] != [s["scene"] for s in storyboard]:
        raise SystemExit("分镜与旁白稿的场号不一致。")
    for scene, cut in zip(scenes, storyboard):
        triggers = [shot["cue"] for shot in cut["shots"]]
        if not triggers or triggers != sorted(set(triggers)) or min(triggers) < 0 or max(triggers) > len(scene["lines"]):
            raise SystemExit(f"第 {scene['scene']} 场有无效或重复的触发句。")
    return [{**scene, **shots} for scene, shots in zip(scenes, storyboard)]


def pcm_write(path, samples):
    with wave.open(str(path), "wb") as target:
        target.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        target.writeframes(samples.tobytes())


def decode(path, filters=""):
    audio_filter = ["-af", filters] if filters else []
    result = ff("-i", str(path), *audio_filter, "-ar", str(RATE), "-ac", "1",
                "-f", "s16le", "pipe:1", stdout=subprocess.PIPE)
    return array("h", result.stdout)


def temporary(text, target, rate):
    # 仅改本机预设的读音提示。SRT 与画面保留项目名称和英文拼写。
    spoken = (text.replace("TotalLINKSuite", "Total Link Sweet")
              .replace("TotalLINK", "Total Link").replace("Orca", "奥卡").replace("AI", "诶艾"))
    source = target.with_suffix(".aiff")
    cmd("say", "-v", "Tingting", "-r", str(rate), "-o", str(source), spoken)
    audio = decode(source)
    if len(audio) < RATE // 2:
        raise RuntimeError("系统语音未返回有效录音，请确认 Tingting 可用及本机语音服务权限。")
    pcm_write(target, audio)
    source.unlink()


def prep(out, take_dir, rate):
    scenes = read_script()
    phrase_list = [line for s in scenes for line in s["lines"]]
    if take_dir is None:
        take_dir = out / "分句原声"
        take_dir.mkdir()
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs = [pool.submit(temporary, line, take_dir / f"{n:03}.wav", rate)
                    for n, line in enumerate(phrase_list, 1)]
            for job in jobs:
                job.result()

    return scenes, take_dir


def edges(samples):
    # 10 ms 包络寻找读音边缘，保留头尾余量以免裁掉轻辅音。
    gate = 120
    step = RATE // 100
    active = [offset for offset in range(0, len(samples), step)
              if max(map(abs, samples[offset:offset + step])) > gate]
    if not active:
        raise RuntimeError("旁白分句没有有效的语音。")
    return max(0, active[0] - int(0.075 * RATE)), min(len(samples), active[-1] + int(0.13 * RATE))


def shaped_take(path):
    samples = decode(path)
    start, end = edges(samples)
    segment = samples[start:end]
    # 头尾仅相干越零抑噪。分句原始文件保持原样。
    taper = int(0.012 * RATE)
    for i in range(taper):
        weight = i / taper
        segment[i] = round(segment[i] * weight)
        segment[-i - 1] = round(segment[-i - 1] * weight)
    norm = math.sqrt(sum(x*x for x in segment) / len(segment))
    volume = min(10 ** (4 / 20), 3400 / max(1, norm), 23500 / max(map(abs, segment)))
    return array("h", (round(x * volume) for x in segment)), start, end


def wrapped(line):
    def units(s):
        return sum(1 if ord(c) > 255 else 0.58 for c in s)
    if units(line) <= 27:
        return [line]
    points = [m.end() for m in re.finditer("[，。？！、：； ]", line)]
    usable = [i for i in points if units(line[:i]) <= 27 and units(line[i:]) <= 27
              and min(units(line[:i]), units(line[i:])) >= 8]
    if not usable:
        usable = [m.end() for m in re.finditer(r"[\u3400-\u9fff]|[，。？！]", line)
                  if units(line[:m.end()]) <= 27 and units(line[m.end():]) <= 27]
    if not usable:
        raise ValueError(f"请把这条分句拆成两条字幕。{line}")
    cut = min(usable, key=lambda i: abs(units(line[:i]) - units(line[i:])))
    return [line[:cut].strip(), line[cut:].strip()]


def make_timeline(out, scenes, take_dir, track):
    cues, shots, blocks = [], [], []
    voice = array("h")
    index = 0
    for scene in scenes:
        start = len(voice)
        voice.extend(array("h", [0]) * round(scene["lead"] * RATE))
        scene_cues = []
        for line in scene["lines"]:
            index += 1
            audio, orig_in, orig_out = shaped_take(take_dir / f"{index:03}.wav")
            start_voice = len(voice)
            voice.extend(audio)
            end_voice = len(voice)
            gap = 0.23 if line.endswith(("。", "？", "！")) else 0.095
            if line in ("我叫老刘。", "现在，轮到我自己了。", "我也想做整个洪流中的一滴水。"):
                gap += 0.45
            voice.extend(array("h", [0]) * round(gap * RATE))
            cue = {"id": index, "scene": scene["scene"], "text": wrapped(line),
                   "start": max(start, start_voice - 2160) / RATE,
                   "end": (end_voice + min(round(gap * RATE) - 480, 3600)) / RATE,
                   "voiceStart": start_voice / RATE, "voiceEnd": end_voice / RATE,
                   "takeIn": orig_in / RATE, "takeOut": orig_out / RATE}
            cues.append(cue)
            scene_cues.append(cue)
        voice.extend(array("h", [0]) * round(scene["tail"] * RATE))
        voice.extend(array("h", [0]) * (-len(voice) % FRAME_SAMPLES))
        end = len(voice) / RATE
        for n, shot in enumerate(scene["shots"]):
            shot = dict(shot)
            shot["start"] = (start / RATE if n == 0 else scene_cues[shot["cue"] - 1]["start"])
            shot["end"] = end
            if shots:
                shots[-1]["end"] = shot["start"]
            shots.append(shot)
        blocks.append({"scene": scene["scene"], "heading": scene["heading"],
                       "start": start / RATE, "end": end})
    for cue, following in zip(cues, cues[1:]):
        cue["end"] = min(cue["end"], following["start"])
    timeline = {"fps": FPS, "frames": len(voice) // FRAME_SAMPLES, "track": track,
                "cues": cues, "shots": shots, "scenes": blocks}
    (out / "时间轴.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2) + "\n")
    pcm_write(out / "旁白干声.wav", voice)
    return timeline


def stamp(seconds):
    value = round(seconds * 1000)
    whole, ms = divmod(value, 1000)
    minutes, second = divmod(whole, 60)
    hours, minute = divmod(minutes, 60)
    return f"{hours:02}:{minute:02}:{second:02},{ms:03}"


def subtitles(out, cues):
    blocks = []
    for cue in cues:
        lines = "\n".join(cue["text"])
        blocks.append(f'{cue["id"]}\n{stamp(cue["start"])} --> {stamp(cue["end"])}\n{lines}')
    (out / f"{TITLE}.srt").write_text("\n\n".join(blocks) + "\n")


def ambience(out, timeline):
    duration = timeline["frames"] / FPS
    # 独立环境轨。滤波噪声只模拟室内和机器底声；场景切换有留白。
    mill = [1, 4, 6, 8, 9, 10]
    windows = [f"between(t,{s['start']+.65:.3f},{s['end']-.35:.3f})"
               for s in timeline["scenes"] if s["scene"] in mill]
    level = "+".join(windows)
    handoff = timeline["scenes"][-1]["start"] + 3.3
    paper_hits = [0.42, handoff, handoff + 0.26]
    rustle = "+".join(f"if(between(t,{hit:.3f},{hit + .4:.3f}),exp(-17*(t-{hit:.3f})),0)"
                      for hit in paper_hits)
    graph = (
        "[0:a]highpass=f=58,lowpass=f=230,volume=0.024[room];"
        f"[1:a]highpass=f=155,lowpass=f=1300,volume='0.009+0.037*({level})':eval=frame[mill];"
        f"[2:a]highpass=f=660,lowpass=f=3400,volume='0.2*({rustle})':eval=frame[paper];"
        "[room][mill][paper]amix=inputs=3:normalize=0,afade=t=in:d=0.27,"
        f"afade=t=out:st={duration-2.9:.3f}:d=1.25[a]"
    )
    ff("-f", "lavfi", "-i", "anoisesrc=seed=503:color=brown:r=48000",
       "-f", "lavfi", "-i", "anoisesrc=seed=206:color=pink:r=48000",
       "-f", "lavfi", "-i", "anoisesrc=seed=71:color=white:r=48000",
       "-filter_complex", graph, "-map", "[a]", "-t", f"{duration:.6f}",
       "-ac", "1", "-c:a", "pcm_s16le", str(out / "环境拟音.wav"))
    ff("-i", str(out / "旁白干声.wav"), "-i", str(out / "环境拟音.wav"),
       "-filter_complex", "[0:a]highpass=f=67,acompressor=threshold=0.19:ratio=2:attack=8:release=125[v];"
       "[v][1:a]amix=inputs=2:normalize=0,volume=3dB,alimiter=limit=0.76:level=false:latency=true[a]",
       "-map", "[a]", "-c:a", "pcm_s24le", str(out / "混音.wav"))


def render(out, timeline, review=True):
    binary = out / "render-visuals.exe"
    cmd("swiftc", "-O", "-module-cache-path", str(out / "swift.cache"),
        str(HERE / "画面.swift"), "-o", str(binary))
    filters = "scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p"
    master = out / f"{TITLE}·母版.mp4"
    arguments = [str(binary), str(out / "时间轴.json"), str(VERSION / "素材")]
    color = ["-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    with subprocess.Popen(arguments, stdout=subprocess.PIPE) as producer:
        ff("-f", "rawvideo", "-pixel_format", "bgra", "-video_size", "1920x1080",
           "-framerate", str(FPS), "-i", "pipe:0", "-i", str(out / "混音.wav"),
           "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "-1", "-vf", filters,
           "-c:v", "libx264", "-preset", "veryfast", "-threads", "6", "-crf", "17",
           "-profile:v", "high", "-pix_fmt", "yuv420p", *color,
           "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
           "-movflags", "+faststart", "-metadata", f"title={TITLE}", str(master),
           stdin=producer.stdout)
        if producer.wait() != 0:
            raise RuntimeError("Swift 画面渲染失败。")
    if review:
        review_path = out / f"{TITLE}·审片.mp4"
        length = timeline["frames"] / FPS
        available = int(41_500_000 * 8 / length / 1000) - 105
        ff("-i", str(master), "-map", "0:v:0", "-map", "0:a:0", "-map_metadata", "-1",
           "-c:v", "libx264", "-preset", "fast", "-threads", "6",
           "-b:v", f"{available}k", "-maxrate", f"{available}k", "-bufsize", f"{available*2}k",
           "-profile:v", "high", "-pix_fmt", "yuv420p", *color, "-c:a", "aac", "-b:a", "96k",
           "-movflags", "+faststart", "-metadata", f"title={TITLE}", str(review_path))
        if review_path.stat().st_size >= 45_000_000:
            raise RuntimeError("审片版超过 45 MB。")
    binary.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--temporary-voice", action="store_true", help="本地合成 Tingting 临时音轨")
    options.add_argument("--take-dir", type=Path, help="可替换的 001.wav 起编号无损分句")
    parser.add_argument("--voice-label", default="合成旁白", help="指定替换音轨的片头说明")
    parser.add_argument("--rate", type=int, default=200)
    parser.add_argument("--audio-only", action="store_true")
    parser.add_argument("--existing-timeline", action="store_true",
                        help="从本脚本上次生成的混音和时间轴继续，输出目录必须已存在")
    parser.add_argument("--no-review", action="store_true")
    args = parser.parse_args()
    out = args.output.resolve()
    if args.existing_timeline and not args.audio_only:
        timeline = json.loads((out / "时间轴.json").read_text())
    elif args.temporary_voice or args.take_dir:
        out.mkdir(parents=True, exist_ok=False)
        scenes, take_dir = prep(out, args.take_dir, args.rate)
        label = "临时旁白 · 本地系统合成" if args.temporary_voice else args.voice_label
        timeline = make_timeline(out, scenes, take_dir, label)
        subtitles(out, timeline["cues"])
        ambience(out, timeline)
    else:
        parser.error("需要指定临时旁白、无损分句目录或已有时间轴。")
    print(f"{len(timeline['cues'])} 条字幕，{timeline['frames'] / FPS:.3f} 秒。", flush=True)
    if not args.audio_only:
        render(out, timeline, review=not args.no_review)
        shutil.rmtree(out / "swift.cache")


if __name__ == "__main__":
    main()
