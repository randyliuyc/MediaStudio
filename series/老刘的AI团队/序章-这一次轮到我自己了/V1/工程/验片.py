"""离线核对两份成片，并从审片 MP4 解码抽出接触表。"""
import argparse
from array import array
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import re
import subprocess

from 制作 import stamp


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def media_ff(*args, **kwargs):
    return run("ffmpeg", "-nostdin", "-hide_banner", "-v", "error", *args, **kwargs)


def audio_pcm(path):
    result = media_ff("-i", str(path), "-map", "0:a:0", "-ac", "1", "-ar", "8000",
                      "-f", "s16le", "pipe:1", stdout=subprocess.PIPE)
    return array("h", result.stdout)


def atoms(path):
    parts = []
    with path.open("rb") as movie:
        while raw := movie.read(8):
            size = int.from_bytes(raw[:4], "big")
            name = raw[4:8].decode("ascii")
            if size == 0:
                parts.append(name)
                break
            count = 8
            if size == 1:
                size = int.from_bytes(movie.read(8), "big")
                count = 16
            require(size >= count, "MP4 容器块长度无效。")
            movie.seek(size - count, 1)
            parts.append(name)
    return parts


def subtitle_check(path, cues):
    records = path.read_text().strip().split("\n\n")
    require(len(records) == len(cues), "字幕条数与时间轴不一致。")
    previous = 0
    for record, cue in zip(records, cues):
        number, span, *text = record.splitlines()
        require(int(number) == cue["id"] and text == cue["text"], f"字幕 {number} 内容不一致。")
        require(span == f'{stamp(cue["start"])} --> {stamp(cue["end"])}', f"字幕 {number} 时间不一致。")
        require(previous <= cue["start"] <= cue["voiceStart"] < cue["voiceEnd"] <= cue["end"],
                f"字幕 {number} 有交叠或未覆盖口播。")
        previous = cue["end"]


def sync_stats(path, reference, cues):
    encoded = audio_pcm(path)
    results = []
    for cue in cues:
        first = round((cue["voiceStart"] + .28) * 8000)
        last = round((cue["voiceEnd"] - .22) * 8000)
        starts = range(first, last - 640, 400)
        base = max(starts, key=lambda i: sum(v*v for v in reference[i:i+640]))
        ref = reference[base:base + 640]
        power = sum(i*i for i in ref)
        def score(shift):
            match = encoded[base + shift:base + shift + 640]
            amp = sum(i*i for i in match)
            return sum(v*q for v, q in zip(ref, match)) / math.sqrt(power * amp) if amp else 0
        best = max(range(-120, 121), key=score)
        results.append([cue["id"], best, round(score(best), 4)])
    require(all(sim >= .85 and abs(lag) <= 40 for _, lag, sim in results),
            "部分字幕对应的 AAC 波形与混音偏差超标。")
    return {"maximum_lag_ms": max(abs(r[1]) for r in results) / 8,
            "minimum_correlation": min(r[2] for r in results), "checked_cues": len(results)}


def validate(path, timeline, reference):
    proc = run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json",
               str(path), capture_output=True, text=True)
    canonical = json.loads(proc.stdout)
    video, audio = canonical["streams"]
    formats = (video["codec_name"], video["width"], video["height"], video["pix_fmt"],
               video["r_frame_rate"], video["sample_aspect_ratio"], audio["codec_name"], audio["sample_rate"])
    require(formats == ("h264", 1920, 1080, "yuv420p", "24/1", "1:1", "aac", "48000"), "交付规格不符。")
    duration = timeline["frames"] / timeline["fps"]
    require(int(video["nb_frames"]) == timeline["frames"], "视频缺帧。")
    require(all(abs(float(s["duration"]) - duration) < .025 and abs(float(s["start_time"])) < .001
                for s in (video, audio)), "视音轨长度或起点不符。")
    ordering = atoms(path)
    require("moov" in ordering and "mdat" in ordering and ordering.index("moov") < ordering.index("mdat"),
            "MP4 没有 faststart。")
    media_ff("-xerror", "-i", str(path), "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-")
    metering = run("ffmpeg", "-nostdin", "-hide_banner", "-i", str(path), "-vn", "-af",
                   "ebur128=peak=true", "-f", "null", "-", stderr=subprocess.PIPE, text=True)
    summary = metering.stderr.rsplit("Integrated loudness:", 1)[1]
    integrated = float(re.search(r"\bI:\s*(-?[\d.]+)\s+LUFS", summary).group(1))
    peak = float(re.search(r"\bPeak:\s*(-?[\d.]+)\s+dBFS", summary).group(1))
    lra = float(re.search(r"\bLRA:\s*(-?[\d.]+)\s+LU", summary).group(1))
    require(-21 <= integrated <= -15 and peak < -1, "响度或真峰不符。")
    return {"file": path.name, "bytes": path.stat().st_size, "duration": duration, "video_frames": timeline["frames"],
            "video": "H.264 1920×1080 24 fps yuv420p 16:9 BT.709", "audio": "AAC 48000 Hz mono",
            "faststart": True, "complete_decode": True, "integrated_lufs": integrated,
            "true_peak_dbtp": peak, "lra_lu": lra, "sync": sync_stats(path, reference, timeline["cues"])}


def contact_sheets(review, timeline, directory):
    shots = timeline["shots"]
    checks = [{**s, "number": i, "frame": round((s["start"] * .46 + s["end"] * .54) * 24)}
              for i, s in enumerate(shots, 1)]
    transition = [{"number": i, "frame": int(s["start"] * 24) + offset, "asset": label}
                  for i, s in enumerate(shots, 1) if s["asset"] in
                  {"@flow-context", "@flow-merge", "@flow-split", "@checklist", "@recap"} or s.get("overlay") == "title"
                  for offset, label in [(-1, "before cut"), (5, "after cut")]]
    transition.extend({"number": len(shots), "frame": timeline["frames"] - distance, "asset": label}
                      for distance, label in [(78, "end line"), (30, "end hold"), (7, "fade out"), (1, "last frame")])

    def sample(item):
        t = max(0, (item["frame"] - .10) / 24)
        result = media_ff("-ss", f"{t:.6f}", "-i", str(review), "-map", "0:v:0", "-vf",
                          "scale=448:252:flags=lanczos", "-frames:v", "1", "-threads", "1",
                          "-q:v", "3", "-f", "image2pipe", "-vcodec", "mjpeg", "pipe:1",
                          stdout=subprocess.PIPE)
        require(bool(result.stdout), f"未能提取第 {item['frame']} 帧。")
        return result.stdout

    def page(data, name):
        with ThreadPoolExecutor(max_workers=4) as pool:
            frames = list(pool.map(sample, data))
        rows = math.ceil(len(data) / 4)
        filters = f"tile=4x{rows}:padding=8:margin=8:color=0x202324"
        media_ff("-f", "mjpeg", "-i", "pipe:0", "-vf", filters, "-frames:v", "1",
                 "-q:v", "2", "-y", str(directory / name), input=b"".join(frames))

    pages = [("接触表-1.jpg", checks[:16]), ("接触表-2.jpg", checks[16:32]),
             ("接触表-3.jpg", checks[32:]), ("接触表-转场与片尾.jpg", transition)]
    manifest = ["# 接触表定位", "", "每页从左到右、从上到下排列。", ""]
    for name, group in pages:
        page(group, name)
        manifest.extend([f"## [{name}]({name})", "", "| 位置 | 镜号 | 时间 | 素材或状态 |", "|---|---|---|---|"])
        for cell, item in enumerate(group, 1):
            manifest.append(f'| {cell} | {item["number"]:02} | {stamp(item["frame"]/24)} | {item["asset"]} |')
        manifest.append("")
    (directory / "抽帧清单.md").write_text("\n".join(manifest).rstrip() + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("master", "review", "timeline", "mix", "srt", "qa_dir"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.qa_dir.mkdir(parents=True, exist_ok=True)
    timeline = json.loads(args.timeline.read_text())
    subtitle_check(args.srt, timeline["cues"])
    require(args.review.stat().st_size < 45_000_000, "审片版高于附件大小上限。")
    reference = audio_pcm(args.mix)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda p: validate(p, timeline, reference), (args.master, args.review)))
    print(json.dumps(results, ensure_ascii=False, indent=2))
    (args.qa_dir / "技术验收.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
    contact_sheets(args.review, timeline, args.qa_dir)


if __name__ == "__main__":
    main()
