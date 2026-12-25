"""Check the final MP4, cue timing, image cuts, player and local Mandarin ASR."""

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

from record import HERE, PRONUNCIATIONS
from render import FF, FPS, OUTPUT, RATE, SRT, WORK, save, srt_time

ASR_RATE = 16000
MODEL = Path("/private/tmp/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17")


def read(name):
    return json.loads((WORK / name).read_text())


def audio(path):
    return array("h", subprocess.check_output(FF + ["-i", str(path), "-map", "0:a:0", "-ac", "1",
                                                     "-ar", str(ASR_RATE), "-f", "s16le", "pipe:1"]))


def asr(path):
    import sherpa_onnx
    from pypinyin import lazy_pinyin

    model = sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=str(MODEL / "model.int8.onnx"), tokens=str(MODEL / "tokens.txt"),
        language="zh", use_itn=False, num_threads=4)
    pronunciation = "(" + "|".join(map(re.escape, PRONUNCIATIONS)) + ")"

    def phones(value):
        return [sound for part in re.split(pronunciation, value)
                for sound in (re.sub("[1-5]", "", PRONUNCIATIONS[part]).split() if part in PRONUNCIATIONS
                              else lazy_pinyin(re.sub(r"[^\u3400-\u9fff]", "", part)))]

    def edits(expected, decoded):
        row = list(range(len(decoded) + 1))
        for i, syllable in enumerate(expected, 1):
            result = [i]
            for j, guess in enumerate(decoded, 1):
                result.append(min(row[j] + 1, result[-1] + 1, row[j - 1] + (syllable != guess)))
            row = result
        return row[-1]

    signal = audio(path)
    reports = []
    for cue in read("timeline.json"):
        start, end = (round(cue[key] * ASR_RATE / FPS) for key in ("start", "end"))
        stream = model.create_stream()
        stream.accept_waveform(ASR_RATE, [sample / 32768 for sample in signal[start:end]])
        model.decode_stream(stream)
        text = "".join(cue["lines"])
        transcript = stream.result.text
        expected, recognized = phones(text), phones(transcript)
        row = dict(id=cue["id"], actor=cue["actor"], text=text, asr=transcript,
                   expected_pinyin=" ".join(expected), asr_pinyin=" ".join(recognized),
                   edits=edits(expected, recognized), syllables=len(expected))
        reports.append(row)
        print(f'{row["id"]:02} [{row["edits"]}] {transcript} | {text}', flush=True)
    save("qa-asr.json" if path == OUTPUT else "qa-asr-preview.json", reports)
    print(f"{sum(row['edits'] for row in reports)} edits / {sum(row['syllables'] for row in reports)} syllables")


def boxes(path):
    atoms = []
    with path.open("rb") as media:
        size = path.stat().st_size
        while media.tell() < size:
            start = media.tell()
            length, kind = struct.unpack(">I4s", media.read(8))
            if length == 1:
                length = struct.unpack(">Q", media.read(8))[0]
            if length == 0:
                length = size - start
            assert 8 <= length <= size - start
            atoms.append(kind.decode("ascii"))
            media.seek(start + length)
    return atoms


def technical():
    cues, shots = (read(name) for name in ("timeline.json", "shots.json"))
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                                             "-show_chapters", "-of", "json", str(OUTPUT)]))
    video, speech = (next(s for s in probe["streams"] if s["codec_type"] == kind) for kind in ("video", "audio"))
    assert (video["width"], video["height"], video["codec_name"], video["pix_fmt"], video["avg_frame_rate"]) == (
        1080, 1920, "h264", "yuv420p", "24/1"), video
    assert (speech["codec_name"], speech["sample_rate"]) == ("aac", "48000")
    runtime = float(probe["format"]["duration"])
    frames = shots[-1]["end"]
    assert runtime < 180.0 and abs(runtime - frames / FPS) < .002, runtime
    assert abs(float(speech["duration"]) - runtime) < .024
    assert int(video["nb_frames"]) == frames
    mp4_atoms = boxes(OUTPUT)
    assert mp4_atoms.index("moov") < mp4_atoms.index("mdat")
    subprocess.run(FF + ["-xerror", "-i", str(OUTPUT), "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"],
                   check=True)

    srt = SRT.read_text().strip().split("\n\n")
    for index, (cue, entry) in enumerate(zip(cues, srt, strict=True), 1):
        ordinal, timing, *words = entry.splitlines()
        start, end = timing.split(" --> ")
        assert int(ordinal) == index and start < end and words == cue["lines"]
        assert (start, end) == (srt_time(cue["start"]), srt_time(cue["end"]))
        assert index == 1 or cues[index - 2]["end"] <= cue["start"]
        assert cue["start"] / FPS <= cue["voice_start"] / RATE < cue["voice_end"] / RATE <= cue["end"] / FPS
        matching = [shot for shot in shots if cue["start"] <= shot["start"] < cue["end"]]
        assert matching[0]["start"] == cue["start"] and matching[-1]["end"] == cue["end"]
        assert all(shot["actor"] == cue["actor"] and shot["lines"] == words for shot in matching)

    def envelope(path):
        signal = audio(path)
        step = ASR_RATE // 100
        return [sum(map(abs, signal[i:i + step])) / step for i in range(0, len(signal), step)]

    pcm, aac = envelope(WORK / "mix.wav"), envelope(OUTPUT)
    offsets = []
    for cue in cues:
        a, b = (round(cue[key] * 100 / FPS) for key in ("start", "end"))
        offsets.append(10 * max(range(-8, 9), key=lambda lag: sum(
            pcm[i] * aac[i + lag] for i in range(a, b) if 0 <= i + lag < len(aac))))
    assert max(map(abs, offsets)) <= 10, offsets
    stats = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", str(OUTPUT), "-vn", "-af",
                            "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True,
                           check=True, text=True).stderr
    loudness, _ = json.JSONDecoder().raw_decode(stats[stats.rfind("{"):])
    assert all(shot["shot"] == "fork" for shot in shots if shot["start"] < 3 * FPS)
    assert cues[1]["voice_start"] < 3 * RATE
    report = dict(duration=runtime, frames=frames, resolution=[1080, 1920], fps=FPS, video="H.264",
                  audio="AAC", audio_hz=48000, boxes=mp4_atoms, full_decode="passed", cues=len(cues),
                  audio_offsets_ms=offsets, integrated_lufs=float(loudness["input_i"]),
                  true_peak_dbtp=float(loudness["input_tp"]), opening_voice=cues[0]["voice_start"]/RATE,
                  first_reply=cues[1]["voice_start"]/RATE, credits=shots[-1]["start"]/FPS,
                  chapters=len(probe["chapters"]), bytes=OUTPUT.stat().st_size)
    save("qa-technical.json", report)
    (WORK / "sha256.txt").write_text("".join(f"{sha256(path.read_bytes()).hexdigest()}  {path.name}\n"
                                           for path in (OUTPUT, SRT)))
    print(json.dumps(report, ensure_ascii=False))


def visuals():
    shots = read("shots.json")
    thumbs = WORK / "qa-thumbs"
    thumbs.mkdir(exist_ok=True)

    def sample(item):
        index, shot = item
        frame = (shot["start"] + shot["end"]) // 2
        second = frame / FPS
        target = thumbs / f"{index:02}.jpg"
        subprocess.run(FF + ["-ss", f"{second:.6f}", "-i", str(OUTPUT), "-frames:v", "1", "-vf", "scale=270:480",
                             "-q:v", "3", str(target)], check=True)

        def pixels(path):
            return subprocess.check_output(FF + ["-i", str(path), "-frames:v", "1", "-vf", "scale=54:96,format=gray",
                                                "-f", "rawvideo", "pipe:1"])

        actual = pixels(target)
        expected = pixels(shot["file"])
        mae = sum(abs(a - b) for a, b in zip(actual, expected, strict=True)) / len(expected)
        assert mae <= 5.0, (index, second, mae)
        return dict(shot=index, time=second, image=shot["shot"], mae=round(mae, 3))

    with ThreadPoolExecutor(max_workers=4) as pool:
        comparisons = list(pool.map(sample, enumerate(shots)))
    for start in range(0, len(shots), 12):
        count = min(12, len(shots) - start)
        subprocess.run(FF + ["-framerate", "1", "-start_number", str(start), "-i", str(thumbs / "%02d.jpg"),
                        "-vf", f"tile=4x{(count + 3) // 4}:nb_frames={count}:padding=5:margin=5:color=0x15252a",
                        "-frames:v", "1", "-q:v", "3", str(WORK / f"qa-contact-{start // 12 + 1}.jpg")], check=True)
    save("qa-visuals.json", comparisons)
    print(f"Compared {len(comparisons)} decoded shots to their captioned plates")


def playback():
    binary = WORK / "playback"
    with TemporaryDirectory(prefix="ep05-swift-") as cache:
        subprocess.run(["swiftc", "-module-cache-path", cache, "playback.swift", "-o", str(binary)],
                       cwd=HERE, check=True)
    checks = [.2, 1.0, 2.5, 3.5, 6.2]
    cues = read("timeline.json")
    checks.extend(cues[index-1]["start"] / FPS + .4 for index in (8, 11, 16, 19, 21, 25, 28, 30, 32))
    checks.append(read("shots.json")[-1]["start"] / FPS + 1)
    result = subprocess.run([str(binary), str(OUTPUT), *[f"{t:.3f}" for t in checks]], stdout=subprocess.PIPE,
                            text=True, check=True)
    (WORK / "qa-playback.log").write_text(result.stdout)
    print(result.stdout, end="")


if __name__ == "__main__":
    {"technical": technical, "visuals": visuals, "playback": playback, "asr": lambda: asr(OUTPUT),
     "preview-asr": lambda: asr(WORK / "mix.wav")}[sys.argv[1]]()
