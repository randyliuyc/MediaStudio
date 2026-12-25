"""Verify recorded lines and the actual encoded episode."""
from array import array
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

from record import HERE, PRONUNCIATIONS, dialogue
from render import OUTPUT, WORK, FPS, CAPTIONS, BASENAME, CREDITS, srt_time

RATE = 16000
MODEL = Path("/private/tmp/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17")
FFMPEG = ["ffmpeg", "-nostdin", "-v", "error"]

def decode_audio(path, rate=RATE):
    return array("h", subprocess.check_output(
        FFMPEG + ["-i", str(path), "-map", "0:a:0", "-ac", "1", "-ar", str(rate),
                  "-f", "s16le", "pipe:1"],
    ))

def speech_report(arguments):
    import sherpa_onnx
    from pypinyin import lazy_pinyin

    def phonetics(value):
        parts = re.split("(" + "|".join(map(re.escape, PRONUNCIATIONS)) + ")", value)
        sounds = []
        for part in parts:
            if part in PRONUNCIATIONS:
                sounds.extend(re.sub("[1-5]", "", PRONUNCIATIONS[part]).split())
            else:
                sounds.extend(lazy_pinyin(re.sub(r"[^\u3400-\u9fff]", "", part)))
        return sounds

    def edit_count(left, right):
        row = list(range(len(right) + 1))
        for i, a in enumerate(left, 1):
            next_row = [i]
            for j, b in enumerate(right, 1):
                next_row.append(min(next_row[-1] + 1, row[j] + 1, row[j - 1] + (a != b)))
            row = next_row
        return row[-1]

    model = sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=str(MODEL / "model.int8.onnx"), tokens=str(MODEL / "tokens.txt"),
        language="zh", use_itn=False, num_threads=3,
    )
    if arguments:
        windows = [(i, dialogue()[i - 1][0], dialogue()[i - 1][-1].replace("/", ""),
                    decode_audio(WORK / f"speech-{i:02}.wav")) for i in map(int, arguments)]
    else:
        samples = decode_audio(OUTPUT)
        cues = json.loads((WORK / "timeline.json").read_text())
        windows = [(cue["id"], cue["actor"], "".join(cue["text"]),
                    samples[round(cue["start"] * RATE):round(cue["end"] * RATE)]) for cue in cues]
    report = []
    for i, actor, expected, audio in windows:
        stream = model.create_stream()
        stream.accept_waveform(RATE, [x / 32768.0 for x in audio])
        model.decode_stream(stream)
        observed = stream.result.text
        reference = phonetics(expected)
        distance = edit_count(phonetics(observed), reference)
        report.append(dict(cue=i, actor=actor, expected=expected, heard=observed,
                           pinyin_edits=distance, reference_syllables=len(reference),
                           token_start=stream.result.timestamps[0] if stream.result.timestamps else None,
                           token_end=stream.result.timestamps[-1] if stream.result.timestamps else None))
        print(f"{i:02} {actor} · {distance} | {observed} | {expected}", flush=True)
    report_path = "qa-recordings.json" if arguments else "qa-asr.json"
    (WORK / report_path).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(f"{sum(r['reference_syllables'] for r in report)} reference syllables, "
          f"{sum(r['pinyin_edits'] for r in report)} pinyin edits", flush=True)

def fast_start():
    boxes = []
    with OUTPUT.open("rb") as source:
        position = 0
        while header := source.read(8):
            size, name = struct.unpack(">I4s", header)
            boxes.append(name)
            if size == 1:
                size, = struct.unpack(">Q", source.read(8))
            if size == 0:
                break
            position += size
            source.seek(position)
    return boxes.index(b"moov") < boxes.index(b"mdat")

def technical():
    cues = json.loads((WORK / "timeline.json").read_text())
    assert fast_start()
    assert cues[1]["voice_start"] < 3
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                                               "-show_chapters", "-of", "json", str(OUTPUT)]))
    video, audio = [next(stream for stream in probe["streams"] if stream["codec_type"] == kind)
                    for kind in ("video", "audio")]
    assert (video["width"], video["height"], video["codec_name"], video["r_frame_rate"]) == (1080, 1920, "h264", "24/1")
    assert (audio["codec_name"], audio["sample_rate"]) == ("aac", "48000")
    assert int(video["nb_frames"]) == sum(cue["frames"] for cue in cues) + sum(CREDITS)
    assert abs(float(video["duration"]) - int(video["nb_frames"]) / FPS) < 0.002
    assert abs(float(video["duration"]) - float(audio["duration"])) < 0.025
    subprocess.run(FFMPEG + ["-xerror", "-i", str(OUTPUT), "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"], check=True)
    parsed = (CAPTIONS / (BASENAME + ".srt")).read_text().strip().split("\n\n")
    assert len(parsed) == len(cues) == len(dialogue())
    for cue, subtitle, row in zip(cues, parsed, dialogue(), strict=True):
        start, end = [round(cue[edge] * FPS) for edge in ("start", "end")]
        assert subtitle.splitlines() == [str(cue["id"]), f"{srt_time(start)} --> {srt_time(end)}", *cue["text"]]
        assert "".join(cue["text"]) == row[-1].replace("/", "")
        assert cue["start"] <= cue["voice_start"] < cue["voice_end"] <= cue["end"]
    original = decode_audio(WORK / "mix.wav", RATE)
    encoded = decode_audio(OUTPUT, RATE)
    envelope_width = RATE // 100
    def envelope(samples):
        return [sum(abs(x) for x in samples[start:start + envelope_width]) / envelope_width
                for start in range(0, len(samples), envelope_width)]
    before, after = envelope(original), envelope(encoded)
    offsets = []
    for cue in cues:
        start = round(cue["start"] * 100)
        end = round(cue["end"] * 100)
        ref = before[start:end]
        best = max(range(-8, 9), key=lambda lag: sum(value * after[i + lag] for i, value in
                   enumerate(ref, start) if 0 <= i + lag < len(after)))
        offsets.append(best)
    assert max(map(abs, offsets)) <= 1, offsets
    loudness = subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-i", str(OUTPUT), "-vn",
         "-af", "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    result, _ = json.JSONDecoder().raw_decode(loudness.stderr[loudness.stderr.rfind("{"):])
    summary = {
        "duration": float(video["duration"]), "faststart": True, "frames": int(video["nb_frames"]),
        "codec": video["codec_name"], "dimensions": [video["width"], video["height"]],
        "fps": video["r_frame_rate"], "audio_codec": audio["codec_name"],
        "audio_sample_rate": int(audio["sample_rate"]), "chapters": len(probe["chapters"]),
        "subtitles": len(cues), "opening_voice_starts": [round(c["voice_start"],3) for c in cues[:4]], "offsets_ms": [value * 10 for value in offsets],
        "integrated_lufs": float(result["input_i"]), "true_peak_dbtp": float(result["input_tp"]),
        "loudness_range_lu": float(result["input_lra"]),
    }
    (WORK / "qa-technical.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(summary, ensure_ascii=False), flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "speech":
        speech_report(sys.argv[2:])
    elif sys.argv[1] == "technical":
        technical()
