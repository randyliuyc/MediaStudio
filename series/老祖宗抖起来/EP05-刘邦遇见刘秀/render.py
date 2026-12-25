"""Build the frame-accurate subtitle, still-image edit and sound mix from local takes."""

from array import array
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
import json
import math
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

from record import HERE, TAKE_PLAN, TAKES, dialogue

WORK = HERE / "work"
STILLS = WORK / "stills"
CLIPS = WORK / "clips"
NAME = "Ancestors-EP05-LiuBang-LiuXiu"
OUTPUT = HERE / (NAME + ".mp4")
SRT = HERE / (NAME + ".srt")
FPS, RATE = 24, 24000
SAMPLES_PER_FRAME = RATE // FPS
FF = ["ffmpeg", "-v", "error", "-nostdin", "-y"]
TAILS = {1: 3, 2: 4, 3: 13, 6: 10, 8: 4, 9: 4, 11: 6, 12: 8, 14: 7, 17: 13,
         18: 9, 20: 4, 21: 8, 22: 8, 25: 14, 26: 8, 27: 9, 28: 12, 29: 6, 30: 7, 31: 11, 32: 15}
CHAPTERS = [(0, "时光隧道"), (3, "刘邦遇见刘秀"), (7, "先封雍齿"), (18, "邯郸焚文书"), (29, "两条归路")]
PERFORMANCE_PAUSES = {2, 3, 12, 17, 25, 27, 32}


def write_wave(path, signal):
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(signal.tobytes())


def split(path, indices):
    with wave.open(str(path), "rb") as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, RATE)
        signal = array("h", wav.readframes(wav.getnframes()))
    dividers = [0]
    offset = 0
    for quiet, span in groupby(signal, key=lambda sample: sample == 0):
        length = sum(1 for _ in span)
        if quiet and length >= 1.70 * RATE and offset and offset + length < len(signal):
            dividers.append(offset + length // 2)
        offset += length
    dividers.append(len(signal))
    if len(indices) != len(dividers) - 1:
        raise ValueError(f"{path.name}: {len(indices)} lines, {len(dividers)-1} zero-delimited regions")
    for i, start, end in zip(indices, dividers[:-1], dividers[1:], strict=True):
        yield i, signal[start:end]


def performances():
    selected = {}
    for key, ids in TAKE_PLAN.items():
        path = TAKES / f"{key}.wav"
        for i, audio in split(path, ids):
            selected[i] = (audio, path.name)
    for path in sorted(TAKES.glob("*.wav")):
        if path.stem not in TAKE_PLAN:
            planned = [int(n) for n in path.stem.split("-")[2:]]
            for i, audio in split(path, planned):
                selected[i] = (audio, path.name)
    return selected


def clean(index, source):
    speed = 1.10 if index == 1 else (1.0 if index in PERFORMANCE_PAUSES else 1.055)
    if index == 21:
        speed = 1.035  # Keep the inspected cutoff on this take at its review speed.
    filters = f"highpass=f=65,lowpass=f=10800,atempo={speed:.3f}"
    filtered = subprocess.run(FF + ["-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "pipe:0",
                       "-af", filters, "-f", "s16le", "pipe:1"], input=source.tobytes(),
                       stdout=subprocess.PIPE, check=True).stdout
    signal = array("h", filtered)
    step = RATE // 100
    active = [i for i in range(0, len(signal), step)
              if max(map(abs, signal[i:i+step]), default=0) > 115]
    if not active:
        raise ValueError(f"Empty speech at line {index}")
    signal = signal[max(0, active[0] - 3 * step):active[-1] + 6 * step]
    if index == 21:
        del signal[round(4.61 * RATE):]  # Remove two filler syllables after “烧了”.
    if index not in PERFORMANCE_PAUSES:
        tightened = array("h")
        chunks = range(0, len(signal), step)
        for quiet, group in groupby(chunks, key=lambda i: max(map(abs, signal[i:i+step])) <= 150):
            section = list(group)
            if quiet and len(section) >= 42:
                keep = 14 * step
                tightened.extend(signal[section[0]:section[0] + keep])
                tightened.extend(signal[section[-1] + step - keep:section[-1] + step])
            else:
                tightened.extend(signal[section[0]:section[-1] + step])
        signal = tightened
    rms = math.sqrt(sum(sample * sample for sample in signal) / len(signal))
    gain = min(10**(-19.5 / 20) * 32768 / rms, 26300 / max(map(abs, signal)))
    return array("h", (round(s * gain * min(1, i / 96, (len(signal) - i - 1) / 115))
                       for i, s in enumerate(signal)))


def add_effect(track, frame, kind):
    duration = {"portal": 2.4, "return": 1.75, "seal": .38, "papers": .62, "embers": .72}[kind]
    rng = random.Random(489 + frame)
    slow = mid = 0.0
    head = frame * SAMPLES_PER_FRAME
    for idx in range(min(round(duration * RATE), len(track) - head)):
        t = idx / RATE
        noise = rng.uniform(-1, 1)
        slow = .986 * slow + .014 * noise
        mid = .70 * mid + .30 * noise
        if kind in ("portal", "return"):
            envelope = min(1, t / .15) * (1 - t / duration) ** 2
            rush = (11500 * slow + 4100 * mid + 630 * noise) * envelope
            rumble = 950 * math.sin(2 * math.pi * (72 * t - 9 * t * t)) * envelope
            effect = rush + rumble
        elif kind == "seal":
            effect = (1900 * mid + 1900 * math.sin(2 * math.pi * 114 * t)) * math.exp(-26 * t)
            effect *= min(1, 1000 * t)
        else:
            ripple = .48 + .52 * math.sin(2 * math.pi * (12 * t + 5 * t * t)) ** 2
            crackle = 1800 * (noise ** 9) if kind == "embers" else 820 * noise
            effect = (2350 * mid + crackle) * math.sin(math.pi * t / duration) * ripple
        place = head + idx
        track[place] = max(-32768, min(32767, track[place] + round(effect)))


def srt_time(frame):
    value = round(frame * 1000 / FPS)
    hours, value = divmod(value, 3600000)
    minutes, value = divmod(value, 60000)
    seconds, ms = divmod(value, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"


def save(name, data):
    (WORK / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def prepare():
    WORK.mkdir(exist_ok=True)
    STILLS.mkdir(exist_ok=True)
    recorded = performances()
    track = array("h")
    cues, shots, chapters = [], [], []

    def cursor():
        assert len(track) % SAMPLES_PER_FRAME == 0
        return len(track) // SAMPLES_PER_FRAME

    def hold(frames):
        track.extend(array("h", [0]) * (frames * SAMPLES_PER_FRAME))

    def shot(start, end, image, chapter, lines=(), actor=None, fact=None, light=None):
        assert (not shots and start == 0) or shots[-1]["end"] == start, (start, shots[-1:])
        assert end > start
        path = STILLS / f"frame-{len(shots):02}.jpg"
        shots.append(dict(start=start, end=end, shot=image, actor=actor, lines=list(lines),
                          chapter=chapter, fact=fact, light=light, file=str(path)))

    hold(9)
    shot(0, 4, "fork", "时光隧道", light=.64)
    shot(4, 9, "fork", "时光隧道", light=.30)
    chapter_by_line = dict(CHAPTERS)
    chapter = chapter_by_line[0]
    chapters.append(dict(name=chapter, start=0))

    for index, (actor, image, source, text) in enumerate(dialogue(), 1):
        if index == 3:
            start = cursor()
            hold(18)
            shot(start, cursor(), "look", chapter)
        start = cursor()
        if index in chapter_by_line:
            chapter = chapter_by_line[index]
            chapters.append(dict(name=chapter, start=start))
        source_audio, take = recorded[index]
        audio = clean(index, source_audio)
        hold(1 if index <= 3 else 2)
        voice_start = len(track)
        track.extend(audio)
        voice_end = len(track)
        track.extend(array("h", [0]) * ((-len(track)) % SAMPLES_PER_FRAME))
        hold(TAILS.get(index, 5))
        end = cursor()
        lines = text.split("/")
        assert 1 <= len(lines) <= 2 and all(0 < len(line) <= 21 for line in lines), (index, lines)
        if index == 2:
            switch = 3 * FPS
            assert start < switch < end, (start, end)
            shot(start, switch, "fork", chapter, lines, actor)
            shot(switch, end, image, chapter, lines, actor)
        else:
            shot(start, end, image, chapter, lines, actor, source or None)
        cues.append(dict(id=index, actor=actor, take=take, start=start, end=end,
                         voice_start=voice_start, voice_end=voice_end, lines=lines))

    return_at = cursor()
    hold(25)
    shot(return_at, cursor(), "fork", chapter, light=.26)
    credits_at = cursor()
    chapters.append(dict(name="史料出处", start=credits_at))
    hold(171)
    shot(credits_at, cursor(), "credits", "史料出处")
    assert cursor() < 180 * FPS, f"Length {cursor()/FPS:.3f} seconds exceeds the hard cap"

    for frame, effect in ((0, "portal"), (cues[10]["start"] + 1, "seal"),
                          (cues[18]["start"], "papers"), (cues[20]["start"], "embers"),
                          (cues[28]["start"], "return"), (return_at, "portal")):
        add_effect(track, frame, effect)
    write_wave(WORK / "mix.wav", track)
    save("timeline.json", cues)
    save("shots.json", shots)
    save("chapters.json", chapters)
    SRT.write_text("\n\n".join(f"{c['id']}\n{srt_time(c['start'])} --> {srt_time(c['end'])}\n" + "\n".join(c["lines"])
                             for c in cues) + "\n", encoding="utf-8")
    print(f"Prepared {len(cues)} dialogue cues and {len(shots)} still cuts, {cursor()/FPS:.3f} seconds")


def render():
    shots = json.loads((WORK / "shots.json").read_text())
    CLIPS.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix="ep05-swift-") as cache:
        subprocess.run(["swiftc", "-module-cache-path", cache,
                        "graphics.swift", "-o", str(WORK / "graphics")], cwd=HERE, check=True)
    subprocess.run([str(WORK / "graphics"), str(WORK / "shots.json")], cwd=HERE, check=True)

    def video_cut(shot):
        frame = Path(shot["file"])
        target = CLIPS / (frame.stem + ".mp4")
        subprocess.run(FF + ["-loop", "1", "-framerate", str(FPS), "-i", str(frame),
                 "-frames:v", str(shot["end"] - shot["start"]), "-an", "-vf",
                 "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                 "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-crf", "17",
                 "-threads", "3", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709",
                 "-color_trc", "bt709", "-video_track_timescale", "24000", str(target)], check=True)
        return target.name

    with ThreadPoolExecutor(max_workers=4) as pool:
        names = list(pool.map(video_cut, shots))
    listing = CLIPS / "clips.ffconcat"
    entries = ["ffconcat version 1.0\n"]
    for clip, shot in zip(names, shots, strict=True):
        microseconds = round(shot["end"] * 1_000_000 / FPS) - round(shot["start"] * 1_000_000 / FPS)
        entries.append(f"file '{clip}'\nduration {microseconds / 1_000_000:.6f}\n")
    listing.write_text("".join(entries))

    chapters = json.loads((WORK / "chapters.json").read_text())
    metadata = WORK / "chapters.ffmetadata"
    blocks = [";FFMETADATA1\ntitle=老祖宗抖起来 EP05 · 刘邦遇见刘秀"]
    for index, chapter in enumerate(chapters):
        end = chapters[index + 1]["start"] if index + 1 < len(chapters) else shots[-1]["end"]
        blocks.append(f"[CHAPTER]\nTIMEBASE=1/{FPS}\nSTART={chapter['start']}\nEND={end}\ntitle={chapter['name']}")
    metadata.write_text("\n\n".join(blocks) + "\n")
    temporary = WORK / OUTPUT.name
    subprocess.run(FF + ["-f", "concat", "-safe", "1", "-i", str(listing), "-i", str(WORK / "mix.wav"),
                "-i", str(metadata), "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "2", "-map_chapters", "2",
                "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-b:a", "128k", "-movflags", "+faststart",
                str(temporary)], check=True)
    temporary.replace(OUTPUT)


if __name__ == "__main__":
    {"prepare": prepare, "render": render}[sys.argv[1]]()
