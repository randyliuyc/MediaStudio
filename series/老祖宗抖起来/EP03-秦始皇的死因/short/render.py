"""Build the vertical cut and timed subtitles from the saved performances."""
from array import array
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
import json
import math
import random
import subprocess
import sys
import wave

from record import HERE, SESSIONS, TAKES, VOICES, chosen, dialogue

WORK = HERE / "work"
BASENAME = "Ancestors-EP03-Shaqiu-Short"
OUTPUT = HERE.parent / (BASENAME + ".mp4")
SRT = HERE / (BASENAME + ".srt")
FPS, RATE = 24, 24000
FRAME = RATE // FPS
CREDITS = (5 * FPS, 5 * FPS)
FFMPEG = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
CHAPTERS = {
    "hook": "车里谁在答话",
    "clue": "车队的怪味",
    "turn": "把线索摆回去",
    "test": "丹药疑云",
    "close": "最后一声",
}
FOLEY = {7: "paper", 10: "wheel", 13: "wood", 15: "wood", 16: "paper", 18: "wood", 24: "paper"}
TAILS = {1: 0, 2: 9, 3: 4, 4: 4, 5: 25, 6: 6, 7: 5, 8: 1, 9: 3, 10: 5, 11: 2,
         12: 7, 13: 4, 14: 7, 15: 7, 16: 4, 17: 3, 18: 7, 19: 14, 20: 8, 21: 3,
         22: 5, 23: 8, 24: 4, 25: 21}


def wave_out(path, samples):
    with wave.open(str(path), "wb") as target:
        target.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        target.writeframes(samples.tobytes())


def split_take(path, ids):
    with wave.open(str(path), "rb") as source:
        assert (source.getnchannels(), source.getsampwidth(), source.getframerate()) == (1, 2, RATE)
        audio = array("h", source.readframes(source.getnframes()))
    cuts = [0]
    pauses = []
    position = 0
    for silent, values in groupby(audio, key=lambda sample: sample == 0):
        length = sum(1 for _ in values)
        if silent and length >= RATE * 2.20 and position and position + length < len(audio):
            pauses.append((position, length))
        position += length
    if len(pauses) == len(ids) - 1:
        cuts.extend(position + length // 2 for position, length in pauses)
    cuts.append(len(audio))
    if len(cuts) != len(ids) + 1:
        raise ValueError(f"{path.name} has {len(cuts)-1} marked sections for {len(ids)} lines")
    for i, start, end in zip(ids, cuts[:-1], cuts[1:], strict=True):
        wave_out(WORK / f"speech-{i:02}.wav", audio[start:end])


def cut_takes():
    sources = {}
    for name in SESSIONS:
        path = TAKES / f"{name}.wav"
        ids = [i for i, _ in chosen(name)]
        split_take(path, ids)
        sources.update(dict.fromkeys(ids, path.name))
    replaced = set()
    for path in sorted(TAKES.glob("*-*.wav")):
        name, *numbers = path.stem.split("-")
        ids = [int(value) for value in numbers]
        if replaced.intersection(ids) or not set(ids).issubset({i for i, _ in chosen(name)}):
            raise ValueError(f"Invalid pickup {path.name}")
        replaced.update(ids)
        split_take(path, ids)
        sources.update(dict.fromkeys(ids, path.name))
    return sources


def cleaned(index):
    filters = "highpass=f=105,lowpass=f=4100" if index == 2 else "highpass=f=72,lowpass=f=10700"
    raw = subprocess.check_output(FFMPEG + ["-i", str(WORK / f"speech-{index:02}.wav"),
                                 "-af", filters, "-f", "s16le", "-ac", "1", "-ar", str(RATE), "pipe:1"])
    samples = array("h", raw)
    window = RATE // 100
    active = [i for i in range(0, len(samples), window)
              if max(map(abs, samples[i:i+window]), default=0) > 140]
    if not active:
        raise ValueError(f"No audible samples in dialog {index}")
    samples = samples[max(0, active[0] - 3 * window):active[-1] + 5 * window]
    square_mean = sum(sample * sample for sample in samples) / len(samples)
    target = -23 if index == 2 else -21
    gain = min(10**(target / 20) * 32768 / math.sqrt(square_mean),
               27300 / max(map(abs, samples)))
    return array("h", (round(s * gain * min(1, i/120, (len(samples)-1-i)/120))
                       for i, s in enumerate(samples)))


def foley(track, start, kind, duration=None):
    rng = random.Random(start)
    if duration is None:
        duration = {"wheel": .60, "wood": .29, "paper": .46}[kind]
    smooth = 0
    slow = 0
    for i in range(round(duration * RATE)):
        t = i / RATE
        white = rng.uniform(-1, 1)
        smooth = .85 * smooth + .15 * white
        slow = .984 * slow + .016 * white
        if kind == "wheel":
            bump = max(0, math.sin(2 * math.pi * 7.8 * t)) ** 5
            signal = (9500 * slow + (1050 * smooth + 380 * math.sin(2*math.pi*67*t)) * bump)
            signal *= min(1, t/.07, (duration-t)/.008)
        elif kind == "paper":
            folds = .6 + .4 * math.sin(2*math.pi*11*t)
            signal = (2200*smooth + 480*white) * folds * math.sin(math.pi*t/duration)
        else:
            rustle = 1500 * smooth + 1300 * math.sin(2*math.pi*112*t)
            signal = rustle * math.exp(-24*t) * min(1, t*230)
        j = start + i
        if j < len(track):
            track[j] = max(-32768, min(32767, track[j] + round(signal)))


def srt_time(frames):
    ms = round(frames * 1000 / FPS)
    hours, ms = divmod(ms, 3600000)
    minutes, ms = divmod(ms, 60000)
    seconds, ms = divmod(ms, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"


def prepare():
    source_names = cut_takes()
    track, cues, subtitles = array("h"), [], []
    rows = dialogue()
    for index, (chapter, mode, shot, actor, caption) in enumerate(rows, 1):
        lines = caption.split("/")
        assert 1 <= len(lines) <= 2 and all(0 < len(line) <= 20 for line in lines), (index, lines)
        speech = cleaned(index)
        start = len(track) // FRAME
        lead = 2 if index == 1 else 0 if index in (2, 3, 9) else 2
        track.extend(array("h", [0]) * (lead * FRAME))
        voice_start = len(track) / RATE
        track.extend(speech)
        voice_end = len(track) / RATE
        track.extend(array("h", [0]) * ((-len(track)) % FRAME + TAILS.get(index, 6) * FRAME))
        if index in FOLEY:
            foley(track, start * FRAME, FOLEY[index])
        end = len(track) // FRAME
        cues.append({"id": index, "chapter": chapter, "mode": mode, "shot": shot, "actor": actor,
                     "text": lines, "start": start/FPS, "end": end/FPS, "frames": end-start,
                     "voice_start": voice_start, "voice_end": voice_end, "take": source_names[index]})
        subtitles.append(f"{index}\n{srt_time(start)} --> {srt_time(end)}\n" + "\n".join(lines))
    foley(track, 0, "wheel", duration=cues[1]["voice_end"])
    foley(track, round(.08 * RATE), "paper")
    track.extend(array("h", [0]) * (sum(CREDITS) * FRAME))
    assert len(track) < 180 * RATE, f"Short cut runs {len(track) / RATE:.3f}s"
    SRT.write_text("\n\n".join(subtitles) + "\n")
    wave_out(WORK / "mix.wav", track)
    (WORK / "timeline.json").write_text(json.dumps(cues, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(cues)} lines · {len(track) / RATE:.3f}s")


def metadata(cues):
    edges = [(cue["start"], CHAPTERS[cue["chapter"]]) for i, cue in enumerate(cues)
             if i == 0 or cue["chapter"] != cues[i-1]["chapter"]]
    end = cues[-1]["end"]
    edges += [(end, "史料与制作"), (end + sum(CREDITS) / FPS, "")]
    tags = [";FFMETADATA1", "title=老祖宗抖起来 EP03 · 秦始皇的死因 · 沙丘车队里的怪味（短版）"]
    for (start, name), (end, _) in zip(edges[:-1], edges[1:], strict=True):
        tags.extend(["[CHAPTER]", "TIMEBASE=1/1000", f"START={round(start * 1000)}",
                     f"END={round(end * 1000)}", f"title={name}"])
    path = WORK / "chapters.ffmetadata"
    path.write_text("\n".join(tags) + "\n")
    return path


def render():
    subprocess.run(["swift", "-module-cache-path", str(WORK / "swift-cache"),
                    str(HERE / "graphics.swift"), str(HERE)], check=True)
    cues = json.loads((WORK / "timeline.json").read_text())
    frames = [(f"shot-{cue['id']:02}", cue["frames"]) for cue in cues]
    frames.extend((f"credits-{i}", n) for i, n in enumerate(CREDITS, 1))
    clips = WORK / "clips"
    clips.mkdir(exist_ok=True)

    def encode(item):
        name, n = item
        subprocess.run(FFMPEG + ["-loop", "1", "-framerate", str(FPS), "-i", str(WORK / f"{name}.png"),
                                  "-frames:v", str(n), "-filter_threads", "1", "-pix_fmt", "yuv420p",
                                  "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
                                  "-tune", "stillimage", "-crf", "17",
                                  "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
                                  str(clips / f"{name}.mp4")], check=True)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(encode, frames))
    mux()


def mux():
    cues = json.loads((WORK / "timeline.json").read_text())
    frames = [(f"shot-{cue['id']:02}", cue["frames"]) for cue in cues]
    frames.extend((f"credits-{i}", n) for i, n in enumerate(CREDITS, 1))
    clips = WORK / "clips"
    concat = clips / "concat.txt"
    concat.write_text("".join(f"file '{name}.mp4'\nduration {n / FPS:.9f}\n" for name, n in frames))
    duration = sum(n for _, n in frames) / FPS
    temporary = WORK / "master.mp4"
    audio_filters = "loudnorm=I=-17:TP=-1.5:LRA=7,aresample=48000,asetpts=N/SR/TB"
    subprocess.run(FFMPEG + ["-f", "concat", "-safe", "1", "-i", str(concat), "-i", str(WORK / "mix.wav"),
                              "-i", str(metadata(cues)), "-map", "0:v:0", "-map", "1:a:0",
                              "-map_metadata", "2", "-map_chapters", "2", "-c:v", "copy",
                              "-af", audio_filters, "-c:a", "aac", "-ar", "48000",
                              "-b:a", "160k", "-t", f"{duration:.9f}", "-movflags", "+faststart",
                              "-metadata:s:a:0", "language=zho", str(temporary)], check=True)
    temporary.replace(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    {"prepare": prepare, "render": render, "mux": mux}[sys.argv[1]]()

