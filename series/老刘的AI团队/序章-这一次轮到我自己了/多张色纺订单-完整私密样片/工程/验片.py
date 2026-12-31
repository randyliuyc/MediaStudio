"""程序核查视频、字幕、安静段和每个镜头的拼帧。"""
from array import array
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont
from 制作 import AUDIO, FILM, FPS, OUT, WORK, dump, read_script, srt_time

QA = WORK / "检片"


def run(*command, **kwargs):
    return subprocess.run(command, check=True, capture_output=True, **kwargs)


def atoms(path):
    found = []
    with path.open("rb") as stream:
        while header := stream.read(8):
            size, kind = struct.unpack(">I4s", header)
            start = stream.tell() - 8
            found.append(kind)
            if size == 0:
                break
            if size == 1:
                size = struct.unpack(">Q", stream.read(8))[0]
            assert size >= 8
            stream.seek(start + size)
    return found


def audio_window(path, start, length):
    result = run("ffmpeg", "-v", "error", "-ss", f"{start:.4f}", "-i", path,
                 "-t", f"{length:.4f}", "-vn", "-c:a", "pcm_s16le", "-f", "s16le", "-")
    audio = array("h")
    audio.frombytes(result.stdout)
    return max(map(abs, audio), default=0)


def check_render(path, resolution, timeline):
    result = run("ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", path, text=True)
    probe = json.loads(result.stdout)
    v, a = probe["streams"]
    duration = float(probe["format"]["duration"])
    assert (v["width"], v["height"]) == resolution
    assert (v["codec_name"], v["pix_fmt"], v["r_frame_rate"]) == ("h264", "yuv420p", "30/1")
    assert (v["sample_aspect_ratio"], v["color_space"], v["color_range"]) == ("1:1", "bt709", "tv")
    assert (a["codec_name"], a["sample_rate"], a["channels"]) == ("aac", "48000", 2)
    assert int(v["nb_frames"]) == timeline["frames"]
    assert abs(duration - timeline["frames"] / FPS) < .035
    chunks = atoms(path)
    assert chunks.index(b"moov") < chunks.index(b"mdat")
    run("ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-xerror", "-i", path,
        "-map", "0:v", "-map", "0:a", "-f", "null", "-")
    stats = run("ffmpeg", "-hide_banner", "-nostdin", "-i", path, "-vn",
                "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-", text=True)
    last = stats.stderr.rsplit("Summary:", 1)[-1]
    loudness = float(re.search(r"\bI:\s+(-?[\d.]+) LUFS", last)[1])
    peak = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", last)[1])
    assert -19 <= loudness <= -14 and peak < -1.0, (loudness, peak)
    record = timeline["sections"][16]
    record_start, record_end = record["start"]/FPS, record["end"]/FPS
    silence = audio_window(path, record_start+.12, record_end-record_start-.24)
    assert silence <= 8, silence
    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    return dict(bytes=path.stat().st_size, seconds=duration, width=v["width"], height=v["height"],
                frames=int(v["nb_frames"]), fps=FPS, lufs=loudness, true_peak_dbtp=peak,
                record_peak_pcm16=silence, sha256=digest,
                faststart=True, decode_complete=True)


def subtitle_validation(timeline):
    srt = (OUT/(FILM+".srt")).read_text()
    items = srt.strip().split("\n\n")
    assert len(items) == len(timeline["cues"])
    for index, (item, expected) in enumerate(zip(items,timeline["cues"]),1):
        idx, times, *lines = item.splitlines()
        assert idx == str(index)
        assert times == f"{srt_time(expected['start'])} --> {srt_time(expected['end'])}"
        assert lines == expected["text"]
    assert all(a["end"] <= b["start"] for a, b in zip(timeline["cues"],timeline["cues"][1:]))
    assert all(0 <= c["start"] < c["end"] <= timeline["frames"]/FPS for c in timeline["cues"])
    parts = read_script()
    assert [(p["number"],p["lines"]) for p in parts] == [(p["section"],p["lines"]) for p in timeline["sections"]]


def label(frame):
    return srt_time(frame/FPS).replace(",", ".")


def shot_log(timeline):
    rows = ["# 分段时码", "", "| 段 | 入点 | 出点 | 台本标记 | 首句或上屏文字 |",
            "| --- | --- | --- | --- | --- |"]
    for part in timeline["sections"]:
        rows.append(f"| {part['section']:02d} | {label(part['start'])} | {label(part['end'])} | "
                    f"{part['role']} | {part['lines'][0]} |")
    (QA/"分段时码.md").write_text("\n".join(rows) + "\n")


def samples(timeline):
    shots = timeline["shots"]
    main = [(shot["start"] + round((shot["end"]-shot["start"])*.59),
             f"{i:02d} / S{shot['section']:02d}   {shot['kind']}") for i,shot in enumerate(shots,1)]
    detail = []
    keys = ["orders", "preflight", "dispatch-roving", "domains", "blue-tote:3", "receipt",
            "copies", "rules", "record", "end-title", "end-question"]
    for shot in shots:
        if shot["kind"] not in keys:
            continue
        head, tail = shot["start"], shot["end"]
        steps = [head+round((tail-head)*p) for p in (.27,.80)]
        if shot["kind"] == "record":
            steps = [head-3, head+14, tail-6, tail+12]
        if shot["kind"] == "receipt":
            beat = head+round(shot["beat"]*FPS)
            steps = [head-1, head+12, (head+beat)//2, beat-5, beat+4, (beat+tail)//2, tail-4]
        for frame in steps:
            detail.append((frame, f"S{shot['section']:02d}   {shot['kind']}"))
    detail.extend([(0,"OPEN"), (timeline["frames"]-31,"FADE"), (timeline["frames"]-1,"END")])
    return main, sorted(detail)


def contact_sheets(path, timeline):
    main, detail = samples(timeline)
    frames = sorted(set(frame for group in (main,detail) for frame,_ in group))
    text = ["# 抽帧定位", "", "各镜中后段一帧，另排业务关键阶段、首尾和停工切点。时间来自 30 fps 母版。", ""]
    font_path = Path("/System/Library/Fonts/Menlo.ttc")
    font = ImageFont.truetype(str(font_path), 17) if font_path.exists() else ImageFont.load_default()
    with tempfile.TemporaryDirectory(dir=QA) as scratch:
        root = Path(scratch)
        filters = "select=" + "+".join(f"eq(n\\,{frame})" for frame in frames) + ",scale=600:338"
        run("ffmpeg", "-v", "error", "-nostdin", "-i", path, "-vf", filters,
            "-fps_mode", "vfr", "-q:v", "2", root/"%04d.jpg")
        jpgs = sorted(root.glob("*.jpg"))
        assert len(jpgs) == len(frames)
        thumbnails = dict(zip(frames,jpgs))
        for prefix, group in (("逐镜",main),("转场与业务",detail)):
            for page, start in enumerate(range(0,len(group),9),1):
                selected = group[start:start+9]
                page_name = f"{prefix}-{page:02d}.jpg"
                sheet = Image.new("RGB",(1848, 30+387*((len(selected)+2)//3)),(19,27,31))
                draw = ImageDraw.Draw(sheet)
                draw.text((14,10),f"PROLOGUE / {'SHOTS' if prefix == '逐镜' else 'DETAILS'}  {page:02d}",
                          font=font,fill=(230,190,144))
                for index,(frame,caption) in enumerate(selected):
                    x = 12+(index%3)*612
                    y = 37+(index//3)*387
                    with Image.open(thumbnails[frame]) as thumbnail:
                        sheet.paste(thumbnail,(x,y))
                    draw.text((x,y+348),f"{label(frame)}    {caption}",font=font,fill=(238,232,214))
                sheet.save(QA/page_name, quality=91, subsampling=0)
                text.extend([f"## [{page_name}]({page_name})","",
                             *[f"- {label(frame)}　{caption}" for frame,caption in selected],""])
    (QA/"抽帧定位.md").write_text("\n".join(text))


def main():
    QA.mkdir(parents=True,exist_ok=True)
    timeline = json.loads((AUDIO/"时间轴.json").read_text())
    subtitle_validation(timeline)
    master = OUT/(FILM+"·母版.mp4")
    review = OUT/(FILM+"·审片.mp4")
    assert review.stat().st_size < 43_000_000
    summary = {"母版": check_render(master,(1920,1080),timeline),
               "审片": check_render(review,(1280,720),timeline),
               "分段": len(timeline["sections"]), "镜头": len(timeline["shots"]),
               "字幕": len(timeline["cues"])}
    dump(QA/"技术核查.json",summary)
    shot_log(timeline)
    contact_sheets(master,timeline)
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
