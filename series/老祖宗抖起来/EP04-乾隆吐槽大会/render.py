"""Assemble frame-accurate static cuts and the MP4 from reviewed Token Plan takes."""
from array import array
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
import json
import math
import random
import subprocess
import sys
import wave

from record import HERE, TAKE_PLAN, TAKES, dialogue

WORK = HERE / "work"
NAME = "Ancestors-EP04-Qianlong"
OUTPUT = HERE / (NAME + ".mp4")
SRT = HERE / (NAME + ".srt")
FPS, RATE = 24, 24000
FRAME = RATE // FPS
INTRO = (17, 9)
CREDITS = (105, 95)
FFMPEG = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
TAILS = {1: 6, 2: 4, 3: 8, 4: 6, 5: 11, 6: 3, 7: 6, 8: 4, 9: 17,
         10: 9, 11: 12, 12: 4, 13: 15, 14: 5, 15: 6, 16: 7, 17: 6, 18: 5,
         19: 18, 20: 11, 21: 7, 22: 9, 23: 12, 24: 15, 25: 7, 26: 7, 27: 12, 28: 21}
CUT = {2, 4, 11, 15, 23}
# Windows in seconds of the cleaned takes. Keep slips and long dead air out of the cut.
EDITS = {
    5: ((0, 1.62),), 8: ((0, 1.17),), 10: ((4.38, 5.93),),
    14: ((2.32, None),), 25: ((0, 1.26),), 27: ((0, .80), (2.04, 2.34)),
}
SHORT_LINES = {14: "东坡，先把船拴好。"}
CHAPTERS = [(0, "节目名被盖了"), (5, "一封信，几层印"), (12, "东坡也有一笔"),
            (20, "隔着几百年的雪"), (26, "片尾留白")]


def write_wave(path, signal):
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(signal.tobytes())


def zeros(signal, minimum):
    offset = 0
    pauses = []
    for quiet, samples in groupby(signal, key=lambda s: s == 0):
        length = sum(1 for _ in samples)
        if quiet and length >= minimum and offset and offset + length < len(signal):
            pauses.append((offset, length))
        offset += length
    return pauses


def split(path, ids):
    with wave.open(str(path), "rb") as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, RATE)
        source = array("h", wav.readframes(wav.getnframes()))
    pauses = zeros(source, round(1.65 * RATE))
    if len(pauses) != len(ids)-1:
        raise ValueError(f"{path.name} · {len(pauses)} dividers for {len(ids)} lines · {pauses}")
    cuts = [0, *(offset+length//2 for offset, length in pauses), len(source)]
    for index, a, b in zip(ids, cuts[:-1], cuts[1:], strict=True):
        write_wave(WORK / f"speech-{index:02}.wav", source[a:b])


def split_performances():
    sources = {}
    for key, ids in TAKE_PLAN.items():
        path = TAKES / f"{key}.wav"
        split(path, ids)
        sources.update(dict.fromkeys(ids, path.name))
    for path in sorted(TAKES.glob("*.wav")):
        if path.stem in TAKE_PLAN:
            continue
        ids = tuple(int(number) for number in path.stem.split("-") if number.isdecimal())
        if not ids:
            raise ValueError(f"No cue IDs in pickup {path.name}")
        split(path, ids)
        sources.update(dict.fromkeys(ids, path.name))
    return sources


def clean(index):
    with wave.open(str(WORK / f"speech-{index:02}.wav"), "rb") as wav:
        input_signal = array("h", wav.readframes(wav.getnframes()))
    samples = array("h")
    offset = 0
    cap = round((.43 if 20 <= index <= 24 else .27) * RATE)
    for position, length in zeros(input_signal, round(.55*RATE)):
        samples.extend(input_signal[offset:position])
        samples.extend(array("h", [0]) * cap)
        offset = position + length
    samples.extend(input_signal[offset:])
    filtered = subprocess.run(FFMPEG + ["-f", "s16le", "-ar", str(RATE), "-ac", "1",
                              "-i", "pipe:0", "-af", "highpass=f=67,lowpass=f=10700,atempo=1.065",
                              "-f", "s16le", "pipe:1"], input=samples.tobytes(),
                              stdout=subprocess.PIPE, check=True).stdout
    signal = array("h", filtered)
    step = RATE // 100
    active = [i for i in range(0, len(signal), step)
              if max(map(abs, signal[i:i+step]), default=0) > 120]
    if not active:
        raise ValueError(f"Empty speech at cue {index}")
    signal = signal[max(0, active[0]-4*step):active[-1]+6*step]
    rms = math.sqrt(sum(s*s for s in signal) / len(signal))
    gain = min(10**(-20.3/20)*32768/rms, 25600/max(map(abs, signal)))
    for start, end in reversed(EDITS.get(index, ())):
        del signal[round(start*RATE):round(end*RATE) if end is not None else None]
    return array("h", (round(s * gain * min(1, i/100, (len(signal)-i-1)/130))
                       for i, s in enumerate(signal)))


def blend(track, start, kind):
    duration = {"stamp": .33, "brush": .38, "page": .52, "soft-stamp": .22}[kind]
    rng = random.Random(482)
    low, slow = 0.0, 0.0
    for i in range(round(duration*RATE)):
        t = i/RATE
        raw = rng.uniform(-1, 1)
        low = .80*low + .20*raw
        slow = .96*slow + .04*raw
        if kind in ("stamp", "soft-stamp"):
            body = (7500*math.sin(2*math.pi*104*t) + 6100*low + 4300*(raw-low)) * math.exp(-57*t)
            contact = (6100*slow + 2900*raw) * math.exp(-17*t) * max(0, 1-t/.17)
            signal = (body + contact) * min(1, t*800)
            if kind == "soft-stamp":
                signal *= .34
        else:
            ripple = .6 + .4*math.sin(2*math.pi*(9 if kind == "page" else 13)*t)
            signal = (2350*low + 470*raw) * math.sin(math.pi*t/duration) * ripple
        index = start + i
        if index < len(track):
            track[index] = max(-32768, min(32767, track[index] + round(signal)))


def srt_time(frame):
    ms = round(frame * 1000 / FPS)
    hours, ms = divmod(ms, 3600000)
    minutes, ms = divmod(ms, 60000)
    seconds, ms = divmod(ms, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"


def timings():
    return json.loads((WORK / "timeline.json").read_text())


def prepare():
    sources = split_performances()
    track = array("h", [0]) * (sum(INTRO)*FRAME)
    cues, captions = [], []

    def caption(start, end, text):
        captions.append(f"{len(captions)+1}\n{srt_time(start)} --> {srt_time(end)}\n" + "\n".join(text))

    caption(INTRO[0], sum(INTRO), ["［盖章声］"])
    for index, (actor, shot, text) in enumerate(dialogue(), 1):
        if index in CUT:
            continue
        speech = clean(index)
        lines = SHORT_LINES.get(index, text).split("/")
        assert 1 <= len(lines) <= 2 and all(0 < len(line) <= 21 for line in lines), (index, lines)
        start = len(track)//FRAME
        if index == 28:
            caption(start, start+12, ["［盖章声］"])
            track.extend(array("h", [0]) * (12*FRAME))
            blend(track, start*FRAME, "stamp")
            start += 12
        lead = 1 if index in (1, 2, 8, 19, 28) else 2
        track.extend(array("h", [0]) * (lead*FRAME))
        voice_start = len(track) / RATE
        track.extend(speech)
        voice_end = len(track) / RATE
        track.extend(array("h", [0]) * ((-len(track)) % FRAME + TAILS[index]*FRAME))
        end = len(track) // FRAME
        mark_at = None
        if index == 13:
            mark_at = max(1, round((voice_end-start/FPS-1.02)*FPS))
            blend(track, (start+mark_at)*FRAME, "soft-stamp")
        if index in (6, 16, 20, 26):
            blend(track, start*FRAME, "page" if index in (6, 16, 26) else "brush")
        cues.append(dict(id=index, shot=shot, actor=actor, text=lines, start=start/FPS, end=end/FPS,
                         frames=end-start, voice_start=voice_start, voice_end=voice_end,
                         take=sources[index], mark_at=mark_at))
        caption(start, end, lines)
    blend(track, INTRO[0]*FRAME, "stamp")
    track.extend(array("h", [0]) * (sum(CREDITS)*FRAME))
    assert len(track) < RATE*180, f"Running time over limit: {len(track)/RATE:.3f}s"
    SRT.write_text("\n\n".join(captions) + "\n")
    write_wave(WORK / "mix.wav", track)
    (WORK / "timeline.json").write_text(json.dumps(cues, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(cues)} lines · {len(track)/RATE:.3f}s", flush=True)


def metadata(cues, runtime):
    by_id = {cue["id"]: cue for cue in cues}
    edges = [(0 if index == 0 else by_id[index]["start"], name) for index,name in CHAPTERS]
    edges += [(cues[-1]["end"], "馆藏出处与制作"), (runtime, "")]
    tags = [";FFMETADATA1", "title=老祖宗抖起来 EP04 · 乾隆，给画留点空白吧！"]
    for (start, name), (end, _) in zip(edges[:-1], edges[1:], strict=True):
        tags.extend(["[CHAPTER]", "TIMEBASE=1/1000", f"START={round(start*1000)}",
                     f"END={round(end*1000)}", f"title={name}"])
    path = WORK / "chapters.ffmetadata"
    path.write_text("\n".join(tags) + "\n")
    return path


def graphics():
    subprocess.run(["swift", "-module-cache-path", str(WORK/"swift-cache"),
                    str(HERE/"graphics.swift"), str(HERE)], check=True)


def cuts(cues):
    result = [("opening", INTRO[0]), ("opening-hit", INTRO[1])]
    for cue in cues:
        index, n = cue["id"], cue["frames"]
        name = f"shot-{index:02}"
        if index == 28:
            result.append(("last-hit", 12))
        if index == 5:
            result.extend([("wang-first", 45), (name, n-45)])
        elif cue["mark_at"] is not None:
            result.extend([(name, cue["mark_at"]), (name+"-marked", n-cue["mark_at"])])
        else:
            result.append((name, n))
    result.extend((f"credits-{i}", n) for i,n in enumerate(CREDITS, 1))
    return result


def render():
    graphics()
    cues = timings()
    frames = cuts(cues)
    clips = WORK / "clips"
    clips.mkdir(exist_ok=True)

    def encode(item):
        name,n = item
        subprocess.run(FFMPEG + ["-loop", "1", "-framerate", str(FPS), "-i", str(WORK/f"{name}.png"),
                       "-frames:v", str(n), "-filter_threads", "1",
                       "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                       "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-tune", "stillimage",
                       "-crf", "17", "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
                       str(clips/f"{name}.mp4")], check=True)

    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(encode, frames))
    concat = clips / "concat.txt"
    concat.write_text("".join(f"file '{name}.mp4'\nduration {n/FPS:.9f}\n" for name,n in frames))
    runtime = sum(n for _,n in frames)/FPS
    temporary = WORK / "master.mp4"
    subprocess.run(FFMPEG + ["-f", "concat", "-safe", "1", "-i", str(concat), "-i", str(WORK/"mix.wav"),
                   "-i", str(metadata(cues, runtime)), "-map", "0:v", "-map", "1:a", "-map_metadata", "2",
                   "-map_chapters", "2", "-c:v", "copy", "-af",
                   "loudnorm=I=-17:TP=-1.5:LRA=7,aresample=48000,asetpts=N/SR/TB", "-c:a", "aac",
                   "-ar", "48000", "-b:a", "160k", "-t", f"{runtime:.9f}", "-movflags", "+faststart",
                   "-metadata:s:a:0", "language=zho", str(temporary)], check=True)
    temporary.replace(OUTPUT)
    print(OUTPUT, flush=True)


if __name__ == "__main__":
    {"prepare": prepare, "graphics": graphics, "render": render}[sys.argv[1]]()
