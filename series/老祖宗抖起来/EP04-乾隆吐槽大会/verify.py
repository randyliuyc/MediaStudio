"""Check final file, cue timing, representative playback, and local Mandarin ASR."""
from array import array
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

from record import HERE, PRONUNCIATIONS, VOICES
from render import CREDITS, FPS, INTRO, OUTPUT, SRT, WORK, cuts, srt_time, timings

ASR_RATE = 16000
MODEL = Path("/private/tmp/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17")
FF = ["ffmpeg", "-v", "error", "-nostdin", "-y"]


def decode(path):
    return array("h", subprocess.check_output(FF + ["-i", str(path), "-map", "0:a:0", "-ac", "1",
                                                    "-ar", str(ASR_RATE), "-f", "s16le", "pipe:1"]))


def save(name, data):
    (WORK / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def speech(path):
    import sherpa_onnx
    from pypinyin import lazy_pinyin

    model = sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=str(MODEL/"model.int8.onnx"), tokens=str(MODEL/"tokens.txt"),
        language="zh", use_itn=False, num_threads=4
    )
    pattern = "(" + "|".join(map(re.escape, PRONUNCIATIONS)) + ")"

    def phones(text):
        text = text.replace("28", "二十八").replace("4", "四")
        pieces = re.split(pattern, text)
        return [syllable for piece in pieces for syllable in
                (re.sub("[1-5]", "", PRONUNCIATIONS[piece]).split() if piece in PRONUNCIATIONS
                 else lazy_pinyin(re.sub(r"[^\u3400-\u9fff]", "", piece)))]

    def distance(a, b):
        previous = list(range(len(b)+1))
        for i, expected in enumerate(a, 1):
            row = [i]
            for j, read in enumerate(b, 1):
                row.append(min(row[-1]+1, previous[j]+1, previous[j-1]+(expected != read)))
            previous = row
        return previous[-1]

    signal = decode(path)
    results = []
    for cue in timings():
        start, end = (round(cue[t]*ASR_RATE) for t in ("start", "end"))
        stream = model.create_stream()
        stream.accept_waveform(ASR_RATE, [value/32768 for value in signal[start:end]])
        model.decode_stream(stream)
        line = "".join(cue["text"])
        expected, read = phones(line), phones(stream.result.text)
        result = dict(id=cue["id"], actor=VOICES[cue["actor"]][0], subtitle=line,
                      asr=stream.result.text, edits=distance(expected, read),
                      expected_pinyin=" ".join(expected), asr_pinyin=" ".join(read),
                      syllables=len(expected))
        print(f'{result["id"]:02} [{result["edits"]}] {result["asr"]} | {line}', flush=True)
        results.append(result)
    save("qa-asr.json" if path == OUTPUT else "qa-asr-preview.json", results)
    print(f"{sum(r['edits'] for r in results)} edits / {sum(r['syllables'] for r in results)} syllables")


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
                length = size-start
            assert 8 <= length <= size-start
            atoms.append(kind.decode("ascii"))
            media.seek(start+length)
    return atoms


def technical():
    cues = timings()
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams",
                       "-show_format", "-show_chapters", "-of", "json", str(OUTPUT)]))
    video, audio = (next(s for s in probe["streams"] if s["codec_type"] == kind)
                    for kind in ("video", "audio"))
    expected_frames = sum(n for _,n in cuts(cues))
    runtime = float(probe["format"]["duration"])
    assert (video["width"], video["height"], video["codec_name"], video["pix_fmt"], video["r_frame_rate"]) == (
            1080, 1920, "h264", "yuv420p", "24/1")
    assert (audio["codec_name"], audio["sample_rate"]) == ("aac", "48000")
    assert runtime < 180 and abs(runtime - expected_frames/FPS) <= .004
    assert abs(float(audio["duration"]) - runtime) <= .024
    assert int(video["nb_frames"]) == expected_frames
    atoms = boxes(OUTPUT)
    assert atoms.index("moov") < atoms.index("mdat")
    subprocess.run(FF + ["-xerror", "-i", str(OUTPUT), "-map", "0:v:0",
                         "-map", "0:a:0", "-f", "null", "-"], check=True)

    srt = SRT.read_text().strip().split("\n\n")
    assert len(srt) == len(cues) + 2
    windows = []
    for entry in srt:
        ordinal, interval, *words = entry.splitlines()
        start, end = interval.split(" --> ")
        assert int(ordinal) == len(windows)+1 and start < end
        if windows:
            assert windows[-1][1] <= start
        windows.append((start, end, words))

    def stamp(t):
        return srt_time(round(t*FPS))

    spoken = [window for window in windows if window[2] != ["［盖章声］"]]
    for cue, (start,end,words) in zip(cues, spoken, strict=True):
        assert (start,end,words) == (stamp(cue["start"]), stamp(cue["end"]), cue["text"])
        assert cue["start"] <= cue["voice_start"] < cue["voice_end"] <= cue["end"]
    assert windows[0][:2] == (srt_time(INTRO[0]), srt_time(sum(INTRO)))
    assert windows[-2][:2] == (srt_time(round(cues[-2]["end"]*FPS)), stamp(cues[-1]["start"]))
    assert INTRO[0]/FPS < 3 and cues[0]["voice_start"] < 3

    def envelope(path):
        audio = decode(path)
        n = ASR_RATE//100
        return [sum(map(abs, audio[i:i+n])) / n for i in range(0, len(audio), n)]

    pcm, aac = envelope(WORK/"mix.wav"), envelope(OUTPUT)
    offsets = []
    for cue in cues:
        a,b = round(cue["start"]*100),round(cue["end"]*100)
        offsets.append(10*max(range(-8,9), key=lambda lag:
                       sum(pcm[i]*aac[i+lag] for i in range(a,b) if 0<=i+lag<len(aac))))
    assert max(map(abs, offsets)) <= 10
    stats = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", str(OUTPUT), "-vn", "-af",
                            "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True,
                           check=True, text=True).stderr
    loudness, _ = json.JSONDecoder().raw_decode(stats[stats.rfind("{"):])
    report = dict(duration=runtime, frames=expected_frames, resolution=[1080,1920],
                  fps=24, video="H.264", audio="AAC", audio_hz=48000, mp4_boxes=atoms,
                  full_decode="passed", spoken_cues=len(cues), srt_entries=len(srt),
                  audio_offsets_ms=offsets, integrated_lufs=float(loudness["input_i"]),
                  true_peak_dbtp=float(loudness["input_tp"]),
                  opening_stamp=INTRO[0]/FPS, opening_voice=cues[0]["voice_start"],
                  final_stamp=cues[-2]["end"], chapters=len(probe["chapters"]), size=OUTPUT.stat().st_size)
    save("qa-technical.json", report)
    (WORK/"sha256.txt").write_text("".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
                                          for p in (OUTPUT, SRT)))
    print(json.dumps(report, ensure_ascii=False))


def playback():
    cues = timings()
    by_id = {cue["id"]: cue for cue in cues}
    picks = [0.06, 0.77, *(by_id[i]["start"]+.20 for i in (3,5,7,10,13,16,19,22,27)),
             cues[-2]["end"]+.12, cues[-1]["end"]+.25, cues[-1]["end"]+CREDITS[0]/FPS+.30]
    output = subprocess.run(["swift", "-module-cache-path", str(WORK/"swift-cache"), str(HERE/"playback.swift"),
                             str(OUTPUT), *[f"{s:.3f}" for s in picks]], capture_output=True, text=True, check=True)
    (WORK/"qa-playback.log").write_text(output.stdout)
    print(output.stdout, end="")


def stills():
    cues = timings()
    targets = [.3,.9] + [(c["start"]+c["end"])/2 for c in cues]
    river = next(c for c in cues if c["id"] == 13)
    targets += [river["start"]+river["mark_at"]/FPS+.10, cues[-2]["end"]+.13,
                cues[-1]["end"]+1, cues[-1]["end"]+CREDITS[0]/FPS+1]
    thumbs = WORK/"qa-thumbs"
    thumbs.mkdir(exist_ok=True)

    def frame(item):
        i,t = item
        subprocess.run(FF + ["-ss", f"{t:.6f}", "-i", str(OUTPUT), "-an", "-filter_threads", "1",
                             "-vf", "scale=270:480:flags=lanczos", "-frames:v", "1", "-threads", "1",
                             "-q:v", "2", str(thumbs/f"{i:02}.jpg")], check=True)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(frame, enumerate(targets, 1)))
    for page, start in enumerate(range(1, len(targets)+1, 12), 1):
        subprocess.run(FF + ["-start_number", str(start), "-i", str(thumbs/"%02d.jpg"),
                             "-vf", "tile=4x3:padding=5:margin=6:color=0x141917",
                             "-frames:v", "1", "-q:v", "2", str(WORK/f"qa-contact-{page}.jpg")], check=True)


if __name__ == "__main__":
    actions = {"preview": lambda: speech(WORK/"mix.wav"), "speech": lambda: speech(OUTPUT),
               "technical": technical, "playback": playback, "stills": stills}
    for action in sys.argv[1:]:
        actions[action]()
