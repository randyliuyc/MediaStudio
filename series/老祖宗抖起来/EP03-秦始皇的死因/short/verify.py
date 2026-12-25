"""Check the encoded MP4, every caption window, and each line with local ASR."""
from array import array
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from record import PRONUNCIATIONS, TAKES, VOICES, chosen, dialogue
from render import CREDITS, FPS, HERE, OUTPUT, SRT, WORK, srt_time, split_take

ASR_RATE = 16000
FFMPEG = ["ffmpeg", "-nostdin", "-v", "error"]
MODEL = Path("/private/tmp/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17")


def decoded(path):
    return array("h", subprocess.check_output(FFMPEG + ["-i", str(path), "-map", "0:a:0",
                               "-ac", "1", "-ar", str(ASR_RATE), "-f", "s16le", "pipe:1"]))


def load_cues():
    return json.loads((WORK / "timeline.json").read_text())


def save(name, data):
    (WORK / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def speech(takes):
    import sherpa_onnx
    from pypinyin import lazy_pinyin

    def phonetics(value):
        value = value.replace("210", "二百一十")
        pattern = "(" + "|".join(map(re.escape, PRONUNCIATIONS)) + ")"
        parts = []
        for part in re.split(pattern, value):
            if part in PRONUNCIATIONS:
                parts += re.sub("[1-5]", "", PRONUNCIATIONS[part]).split()
            else:
                parts += lazy_pinyin(re.sub(r"[^\u3400-\u9fff]", "", part))
        return parts

    def distance(expected, recognized):
        last = list(range(len(recognized) + 1))
        for i, syllable in enumerate(expected, 1):
            current = [i]
            for j, observed in enumerate(recognized, 1):
                current.append(min(current[-1]+1, last[j]+1, last[j-1] + (syllable != observed)))
            last = current
        return last[-1]

    asr = sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=str(MODEL / "model.int8.onnx"), tokens=str(MODEL / "tokens.txt"),
        language="zh", use_itn=False, num_threads=4,
    )
    if takes:
        ids = []
        for name in takes:
            indices = [i for i, _ in chosen(name)]
            split_take(TAKES / f"{name}.wav", indices)
            ids.extend(indices)
        rows = dialogue()
        windows = [(i, rows[i-1][3], rows[i-1][-1].replace("/", ""), decoded(WORK / f"speech-{i:02}.wav"))
                   for i in sorted(ids)]
    else:
        samples = decoded(OUTPUT)
        windows = [(c["id"], c["actor"], "".join(c["text"]),
                    samples[round(c["start"]*ASR_RATE):round(c["end"]*ASR_RATE)]) for c in load_cues()]

    rows = []
    for i, actor, expected, signal in windows:
        stream = asr.create_stream()
        stream.accept_waveform(ASR_RATE, [s/32768 for s in signal])
        asr.decode_stream(stream)
        recognized = stream.result.text
        source = phonetics(expected)
        target = phonetics(recognized)
        edits = distance(source, target)
        times = stream.result.timestamps
        rows.append(dict(cue=i, speaker=VOICES[actor][0], expected=expected, asr=recognized,
                         expected_pinyin=" ".join(source), asr_pinyin=" ".join(target),
                         syllables=len(source), pinyin_edits=edits, first_token=times[0] if times else None,
                         last_token=times[-1] if times else None))
        print(f"{i:02} [{edits}] {recognized} | {expected}", flush=True)
    save("qa-asr-takes.json" if takes else "qa-asr.json", rows)
    print(f"{len(rows)} lines, {sum(row['syllables'] for row in rows)} syllables, "
          f"{sum(row['pinyin_edits'] for row in rows)} differing", flush=True)


def top_boxes(path):
    result = []
    n = path.stat().st_size
    with path.open("rb") as media:
        offset = 0
        while offset < n:
            media.seek(offset)
            size, kind = struct.unpack(">I4s", media.read(8))
            if size == 1:
                size = struct.unpack(">Q", media.read(8))[0]
            if size == 0:
                size = n-offset
            assert size >= 8 and offset + size <= n
            offset += size
            result.append(kind.decode("ascii"))
    return result


def technical():
    cues = load_cues()
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams",
                "-show_format", "-show_chapters", "-of", "json", str(OUTPUT)]))
    video, audio = [next(s for s in probe["streams"] if s["codec_type"] == key)
                    for key in ("video", "audio")]
    assert (video["width"], video["height"], video["codec_name"], video["r_frame_rate"]) == (1080, 1920, "h264", "24/1")
    assert video["pix_fmt"] == "yuv420p"
    assert (audio["codec_name"], audio["sample_rate"]) == ("aac", "48000")
    frames = sum(cue["frames"] for cue in cues) + sum(CREDITS)
    assert int(video["nb_frames"]) == frames
    duration = frames / FPS
    assert float(probe["format"]["duration"]) < 180
    assert abs(float(video["duration"])-duration) < 0.002
    assert abs(float(audio["duration"])-duration) < 0.025
    boxes = top_boxes(OUTPUT)
    assert boxes.index("moov") < boxes.index("mdat")
    subprocess.run(FFMPEG + ["-xerror", "-i", str(OUTPUT), "-map", "0:v:0", "-map", "0:a:0",
                             "-f", "null", "-"], check=True)
    subtitles = SRT.read_text().strip().split("\n\n")
    assert len(subtitles) == len(cues) == len(dialogue())
    samples = ASR_RATE // 100

    def envelope(audio_path):
        audio = decoded(audio_path)
        return [sum(map(abs, audio[i:i+samples])) / samples for i in range(0, len(audio), samples)]

    original, compressed = envelope(WORK / "mix.wav"), envelope(OUTPUT)
    delays = []
    last_end = 0
    for cue, sub, row in zip(cues, subtitles, dialogue(), strict=True):
        start, end = cue["start"], cue["end"]
        assert last_end == start
        last_end = end
        assert sub.splitlines() == [str(cue["id"]),
                                    f"{srt_time(round(start*FPS))} --> {srt_time(round(end*FPS))}",
                                    *cue["text"]]
        assert "/".join(cue["text"]) == row[-1]
        assert start <= cue["voice_start"] < cue["voice_end"] <= end
        a, b = round(start * 100), round(end * 100)
        lag = max(range(-8, 9), key=lambda offset: sum(original[i] * compressed[i+offset]
              for i in range(a, b) if 0 <= i+offset < len(compressed)))
        delays.append(lag * 10)
    assert max(map(abs, delays)) <= 10
    assert cues[1]["voice_end"] <= 3 and cues[2]["voice_start"] <= 3
    opening_pause = cues[2]["voice_start"] - cues[1]["voice_end"]
    assert .28 <= opening_pause <= .48
    loudness = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(OUTPUT),
                              "-vn", "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                              capture_output=True, text=True, check=True)
    audio_stats, _ = json.JSONDecoder().raw_decode(loudness.stderr[loudness.stderr.rfind("{"):])
    report = dict(duration=duration, frames=frames, size=OUTPUT.stat().st_size, fps=FPS,
                  dimensions=[video["width"], video["height"]], video=video["codec_name"],
                  audio=audio["codec_name"], audio_rate=int(audio["sample_rate"]),
                  full_decode="passed", mp4_boxes=boxes, subtitles=len(subtitles), chapters=len(probe["chapters"]),
                  hook_voice_start=cues[0]["voice_start"], response_end=cues[1]["voice_end"],
                  interruption_start=cues[2]["voice_start"], opening_pause=opening_pause,
                  runtime=float(probe["format"]["duration"]),
                  audio_offsets_ms=delays, integrated_lufs=float(audio_stats["input_i"]),
                  true_peak_dbtp=float(audio_stats["input_tp"]))
    save("qa-technical.json", report)
    parts = []
    for file in (OUTPUT, SRT):
        with file.open("rb") as stream:
            check = sha256()
            for block in iter(lambda: stream.read(1 << 20), b""):
                check.update(block)
        name = file.name if file.parent == HERE else f"../{file.name}"
        parts.append(f"{check.hexdigest()}  {name}")
    (WORK / "sha256.txt").write_text("\n".join(parts) + "\n")
    print(json.dumps(report, ensure_ascii=False))


def playback():
    cues = load_cues()
    samples = [0.12, *(cues[i - 1]["start"] + 0.20 for i in (5, 10, 15, 18, 21, 25))]
    samples.extend([cues[-1]["end"] + 1, cues[-1]["end"] + CREDITS[0] / FPS + 1])
    probe = subprocess.run(["swift", "-module-cache-path", str(WORK / "swift-cache"),
                            str(HERE / "playback.swift"), str(OUTPUT),
                            *[f"{seconds:.3f}" for seconds in samples]],
                           stdout=subprocess.PIPE, check=True, text=True)
    (WORK / "qa-playback.log").write_text(probe.stdout)
    print(probe.stdout, end="")


def frames():
    cues = load_cues()
    times = [(c["start"] + c["end"])/2 for c in cues]
    times += [cues[-1]["end"]+1, cues[-1]["end"]+CREDITS[0]/FPS+1]

    def still(at, target, size):
        subprocess.run(FFMPEG + ["-y", "-ss", f"{at:.5f}", "-i", str(OUTPUT), "-an",
                                 "-filter_threads", "1", "-vf", f"scale={size}:flags=lanczos",
                                 "-frames:v", "1", "-threads", "1", "-q:v", "2", str(target)], check=True)

    with TemporaryDirectory(prefix="ep03-frames-") as location:
        directory = Path(location)

        def thumbnail(item):
            i, at = item
            still(at, directory / f"{i:02}.jpg", "216:384")

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(thumbnail, enumerate(times, 1)))
        for page, start in enumerate(range(1, len(times)+1, 12), 1):
            subprocess.run(FFMPEG + ["-y", "-start_number", str(start),
                "-i", str(directory / "%02d.jpg"), "-vf", "tile=4x3:padding=4:margin=5:color=0x171b1c",
                "-frames:v", "1", "-q:v", "2", str(WORK / f"qa-contact-{page}.jpg")], check=True)
    for i in (1, 2, 5, 10, 18, 25, 26, 27):
        still(times[i-1], WORK / f"qa-still-{i:02}.jpg", "648:1152")
    print(f"Extracted {len(times)} frame positions")


if __name__ == "__main__":
    if sys.argv[1] == "speech":
        speech(sys.argv[2:])
    elif sys.argv[1] == "technical":
        technical()
    elif sys.argv[1] == "playback":
        playback()
    elif sys.argv[1] == "frames":
        frames()

