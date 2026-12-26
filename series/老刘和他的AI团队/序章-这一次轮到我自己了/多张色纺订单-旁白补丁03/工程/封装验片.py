"""比对成片码流、保护时段与局部发音。可选用现有离线模型核对 AAC。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import numpy as np

from 实施补丁 import AUDIO, OUT, QA, RATE, REV, SOURCE_AUDIO, SOURCE_OUT, TITLE
from 实施补丁 import ff, read_mix, read_mono, samples, unchanged

FIRST = REV.parent / "多张色纺订单-完整私密样片"
sys.path.insert(0, str(FIRST / "工程"))
def packet_lines(path, stream):
    return subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", stream, "-show_packets",
        "-show_entries", "packet=pts,dts,duration,flags,data_hash",
        "-show_data_hash", "sha256", "-of", "compact", path,
    ])


def audio_clock(packets):
    return re.sub(rb"\|data_hash=[^|\n]*", b"", packets)


def verify_subtitles(timeline):
    from 制作 import srt_time
    source = (SOURCE_OUT / f"{TITLE}.srt").read_bytes()
    delivered = (OUT / f"{TITLE}·序章·03.srt").read_bytes()
    assert source == delivered
    cues = timeline["cues"]
    blocks = delivered.decode("utf-8").strip().split("\n\n")
    assert len(cues) == len(blocks) == 79
    previous_end = 0
    for index, (cue, block) in enumerate(zip(cues, blocks), 1):
        assert previous_end <= cue["start"] < cue["end"] <= timeline["frames"] / 30
        time = f"{srt_time(cue['start'])} --> {srt_time(cue['end'])}"
        assert block.splitlines() == [str(index), time, *cue["text"]]
        previous_end = cue["end"]
    return hashlib.sha256(delivered).hexdigest()


def wav_samples(movie, start, end):
    decoded = ff("-ss", start, "-i", movie, "-t", round(end-start, 6),
                 "-vn", "-ac", 1, "-ar", RATE, "-f", "s16le", "pipe:1")
    return np.frombuffer(decoded, dtype="<i2").astype(np.float64)


def suite_bins(older, newer):
    start, end, step = 166.520, 166.630, .005
    dry = read_mono(SOURCE_AUDIO / "纪录片旁白.wav")[samples(start):samples(end)].astype(float)
    old_aac = wav_samples(older, start, end)
    new_aac = wav_samples(newer, start, end)
    assert len(dry) == len(old_aac) == len(new_aac)
    bins = []
    for at in range(0, len(dry), samples(step)):
        row = {"time": round(start + at / RATE, 3)}
        for name, track in (("干声", dry), ("前版 AAC", old_aac), ("03 AAC", new_aac)):
            block = track[at:at+samples(step)]
            energy = np.sqrt(np.mean(block**2))
            high = np.sqrt(np.mean(np.diff(block)**2))
            row[name] = {"RMS": round(energy, 2), "差分 RMS": round(high, 2)}
        bins.append(row)
    return bins


def verify_container():
    from 验片 import check_render
    timeline_file = AUDIO / "时间轴.json"
    timeline_bytes = timeline_file.read_bytes()
    assert timeline_bytes == (SOURCE_AUDIO / "时间轴.json").read_bytes()
    timeline = json.loads(timeline_bytes)
    assert len(timeline["shots"]) == 68
    report = {"镜头": 68, "字幕": 79, "SRT SHA-256": verify_subtitles(timeline)}
    boundaries = json.loads((QA / "补丁边界与声轨核对.json").read_text())
    for name in ("纪录片旁白.wav", "混音.wav"):
        load = read_mix if name == "混音.wav" else read_mono
        still = unchanged(load(SOURCE_AUDIO / name), load(AUDIO / name), boundaries["edits"])
        assert still == boundaries["common_samples_each_channel"]
        report[f"{name} 补丁外每通道相同采样"] = still
    for kind, resolution in (("母版", (1920, 1080)), ("审片", (1280, 720))):
        old = SOURCE_OUT / f"{TITLE}·{kind}.mp4"
        new = OUT / f"{TITLE}·序章·{kind}03.mp4"
        previous_video = packet_lines(old, "v:0")
        video = packet_lines(new, "v:0")
        assert video == previous_video and len(video.splitlines()) == timeline["frames"]
        assert audio_clock(packet_lines(new, "a:0")) == audio_clock(packet_lines(old, "a:0"))
        report[kind] = check_render(new, resolution, timeline)
        report[kind]["H264 包及 PTS/DTS SHA-256"] = hashlib.sha256(video).hexdigest()
        if kind == "审片":
            assert new.stat().st_size < 43_000_000
            report["Suite 尾音 5ms 波形"] = suite_bins(old, new)
    (QA / "成片技术核验.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps({k: v for k, v in report.items() if not isinstance(v, list)},
                     ensure_ascii=False, indent=2))


def verify_local_asr(model_path):
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    sys.path.insert(0, str(REV / "工程"))
    from mlx_audio.stt.utils import load_model
    from 离线语音 import recognition
    asr = load_model(str(model_path.resolve()))
    excerpts = (
        ("第5条", 18.333, 22.256, "zh"),
        ("软件1", 46.60, 48.06, "zh"),
        ("软件2", 338.70, 340.65, "zh"),
        ("Suite词尾", 165.390, 166.625, "en"),
    )
    report = {}
    for label, start, end, language in excerpts:
        report[label] = {"start": start, "end": end}
        for kind, movie in (("校订版", SOURCE_OUT / f"{TITLE}·审片.mp4"),
                            ("补丁03", OUT / f"{TITLE}·序章·审片03.mp4")):
            destination = QA / f"{label}-{kind}.wav"
            ff("-ss", start, "-i", movie, "-t", round(end-start, 6), "-vn", "-ac", 1,
               "-ar", RATE, "-c:a", "pcm_s16le", destination)
            recognized = recognition(asr, destination, language, True)
            report[label][kind] = recognized
            print(label, kind, recognized["text"], flush=True)
    (QA / "审片AAC局部识别.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asr", type=Path)
    args = parser.parse_args()
    if args.asr:
        verify_local_asr(args.asr)
    else:
        verify_container()
