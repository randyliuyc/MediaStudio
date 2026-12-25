"""Assemble the frame-accurate vertical episode and its captions."""
from array import array
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import random
import re
import subprocess
import sys
import wave

from speech import HERE, LOCAL_DIR, SPEECH_DIR, lines

WORK = HERE / "work"
FPS = 24
RATE = 24000
FRAME_SAMPLES = RATE // FPS
END_FRAMES = 10 * FPS
FFMPEG = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
MANUAL_BREAKS = {
    3: "这桌刚坐稳就开吵。都说/分久必合，合久必分。先看这把秤。",
    7: "秦末，陈胜、吴广起事，/各地响应。",
    8: "秦亡之后，楚汉又争了几年。/这秤怎么就压不住？",
    10: "所以啊，/打下来和过日子，是两回事。",
    11: "我到了关中，跟父老约法三章，/先把秦的苛法撤了。",
    12: "老百姓送来酒食，我没要。/仗还没打完，别先掏空人家的粮袋。",
    14: "唉，打仗要人帮，赢了要分地。/封完了，还得防人家坐大。",
    15: "郡县照设，诸侯照封。/这笔账，可没约法三章那么好算。",
    16: "杨坚，你平了陈，南北重新合上。/后来呢？",
    17: "开皇九年是我在位，领兵的就有杨广。/后来他当了皇帝，连年征发。",
    19: "修仁寿宫的时候，我也征过人。/我的名字也在这本簿子上。",
    20: "后来修渠、打仗，差事一桩接一桩。/人一走，地里就少了劳力。",
    23: "秦统一才十几年就亡，/隋平陈到唐建国也不过二十九年。",
    25: "要我说，年头再长，/也得问问这一袋粮够不够过冬。",
    26: "分合哪有倒计时？朝廷怎么收税、/怎么派役，百姓得拿日子来扛。",
    27: "要你挑一样先改，你先改收粮的规矩，/还是服役的规矩？",
}
FOLEY = {4: "metal", 6: "sack", 19: "ledger"}

def visual_width(text):
    return sum(0.88 if char in "，。？！、" else 1 for char in text)

def caption(index, text):
    if index in MANUAL_BREAKS:
        result = MANUAL_BREAKS[index].split("/")
        assert "".join(result) == text, (index, result, text)
        return result
    if visual_width(text) <= 15.5:
        return [text]
    candidates = [m.end() for m in re.finditer("[，。？！、]", text[:-1])]
    mid = len(text) / 2
    split = min(candidates or range(1, len(text)), key=lambda n: abs(n - mid))
    if max(visual_width(text[:split]), visual_width(text[split:])) > 16:
        split = round(mid)
    return [text[:split], text[split:]]

def raw(path, tempo=1.0, pitch=1.0, pipe=None):
    chain = ["highpass=f=78", "lowpass=f=10500"]
    if pitch != 1:
        chain += [f"asetrate={RATE * pitch:.0f}", f"aresample={RATE}", f"atempo={1 / pitch:.5f}"]
    if abs(tempo - 1) > 0.001:
        chain.append(f"atempo={tempo:.6f}")
    inp = ["-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "pipe:0"] if pipe is not None else ["-i", str(path)]
    cmd = FFMPEG + inp + ["-af", ",".join(chain), "-ac", "1", "-ar", str(RATE), "-f", "s16le", "pipe:1"]
    return array("h", subprocess.run(cmd, input=pipe, stdout=subprocess.PIPE, check=True).stdout)

def trim(samples):
    window = RATE // 100
    active = [
        i for i in range(0, len(samples), window)
        if max((abs(x) for x in samples[i:i + window]), default=0) > 185
    ]
    if not active:
        raise ValueError("Voice clip has no audible samples")
    return samples[max(0, active[0] - 3 * window):active[-1] + 5 * window]

def normalize(samples):
    square_mean = sum(x * x for x in samples) / len(samples)
    factor = min(10 ** (-21 / 20) * 32768 / math.sqrt(square_mean),
                 25500 / max(abs(x) for x in samples))
    fade = min(105, len(samples) // 2)
    return array("h", (
        round(sample * factor * min(1, i / fade, (len(samples) - 1 - i) / fade))
        for i, sample in enumerate(samples)
    ))

def add_effect(mix, start, kind):
    rng = random.Random(start)
    duration = {"metal": .32, "sack": .31, "ledger": .33}[kind]
    previous = 0.0
    for i in range(round(duration * RATE)):
        t = i / RATE
        noise = rng.uniform(-1, 1)
        previous = .87 * previous + .13 * noise
        if kind == "metal":
            signal = math.exp(-21 * t) * (420 * math.sin(2 * math.pi * 877 * t)
                     + 180 * math.sin(2 * math.pi * 1379 * t) + 250 * noise * math.exp(-30 * t))
        elif kind == "ledger":
            signal = math.exp(-21 * t) * (860 * previous + 560 * math.sin(2 * math.pi * 135 * t))
        else:
            signal = 900 * previous * math.sin(math.pi * t / duration) * math.exp(-5 * t)
        position = start + i
        if 0 <= position < len(mix):
            mix[position] = max(-32768, min(32767, mix[position] + round(signal)))

def srt_time(seconds):
    ms = round(seconds * 1000)
    minute, ms = divmod(ms, 60000)
    second, ms = divmod(ms, 1000)
    return f"00:{minute:02}:{second:02},{ms:03}"

def prepare(provider):
    scene = lines()
    pitches = {"秦始皇": .93, "司马光": .98, "杨坚": .96, "刘邦": 1.035}
    clips = []
    for i, (actor, *_rest) in enumerate(scene, 1):
        chosen = (SPEECH_DIR / f"{i:02}.wav") if provider == "qwen" else (LOCAL_DIR / f"{i:02}.aiff")
        pitch = 1.0 if provider == "qwen" else pitches[actor]
        voice = trim(raw(chosen, pitch=pitch))
        if i == 1 and len(voice) > 2.76 * RATE:
            voice = trim(raw(None, tempo=len(voice) / (2.68 * RATE), pipe=voice.tobytes()))
        clips.append(voice)
    voiced_duration = sum(map(len, clips)) / RATE
    tempo = max(.92, min(1.25, voiced_duration / 112))
    mix = array("h")
    cues = []
    srt = []
    for i, ((actor, shot, chapter, _, words), voice) in enumerate(zip(scene, clips, strict=True), 1):
        if i != 1 and abs(tempo - 1) > .025:
            voice = trim(raw(None, tempo=tempo, pipe=voice.tobytes()))
        voice = normalize(voice)
        cue_start = len(mix) // FRAME_SAMPLES
        lead_frames = 1 if i == 1 else 2
        tail_frames = {
            1: 2, 2: 9, 3: 8, 5: 1, 8: 4, 9: 9, 12: 1, 13: 2, 17: 2,
            18: 3, 21: 9, 22: 11, 24: 8, 26: 8, 27: 34,
        }.get(i, 4)
        mix.extend(array("h", [0]) * (lead_frames * FRAME_SAMPLES))
        voice_start = len(mix) / RATE
        mix.extend(voice)
        voice_end = len(mix) / RATE
        mix.extend(array("h", [0]) * ((-len(mix)) % FRAME_SAMPLES + tail_frames * FRAME_SAMPLES))
        if i in FOLEY:
            add_effect(mix, cue_start * FRAME_SAMPLES - 2500, FOLEY[i])
        cue_end = len(mix) // FRAME_SAMPLES
        text = caption(i, words)
        assert all(len(row) <= 17 for row in text), (i, text)
        cues.append(dict(id=i, actor=actor, shot=shot, chapter=chapter, text=text,
                         start=cue_start / FPS, end=cue_end / FPS, frames=cue_end - cue_start,
                         voice_start=voice_start, voice_end=voice_end))
        srt.append(f"{i}\n{srt_time(cue_start / FPS)} --> {srt_time(cue_end / FPS)}\n"
                   + actor + "  " + "\n".join(text))
    mix.extend(array("h", [0]) * (END_FRAMES * FRAME_SAMPLES))
    with wave.open(str(WORK / "mix.wav"), "wb") as file:
        file.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        file.writeframes(mix.tobytes())
    (WORK / "timeline.json").write_text(json.dumps(cues, ensure_ascii=False, indent=2))
    (HERE / "Ancestors-EP02-Roundtable.srt").write_text("\n\n".join(srt) + "\n")
    print(f"{len(cues)} cues, {len(mix) / RATE:.3f} seconds, hook transition {cues[0]['end']:.3f}s", flush=True)

def render():
    subprocess.run(["swift", "-module-cache-path", str(WORK / "swift-cache"),
                    str(HERE / "graphics.swift"), str(HERE)], check=True)
    cues = json.loads((WORK / "timeline.json").read_text())
    clips_dir = WORK / "clips"
    clips_dir.mkdir(exist_ok=True)
    encoder = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-threads", "2",
               "-pix_fmt", "yuv420p", "-r", str(FPS), "-colorspace", "bt709",
               "-color_trc", "bt709", "-color_primaries", "bt709"]

    def clip(cue):
        name = f"{cue['id']:02}.mp4"
        frames = cue["frames"]
        art = WORK / f"art-{cue['shot']}.png"
        overlay = WORK / f"overlay-{cue['id']:02}.png"
        amplitude = .014 if cue["shot"] in {"wide", "reaction"} else .031
        speed = amplitude / max(1, frames - 1)
        scale = (f"scale=2856:2856:flags=bicubic,zoompan=z='1+on*{speed:.8f}'"
                 f":x='(iw-iw/zoom)/2':y='(ih-ih/zoom)*0.42':d={frames}"
                 f":s=952x952:fps={FPS},format=yuv420p,pad=1080:1920:64:324")
        cmd = FFMPEG + ["-filter_complex_threads", "1", "-i", str(art), "-i", str(overlay),
                        "-filter_complex", f"[0:v]{scale}[art];[art][1:v]overlay", "-frames:v", str(frames)]
        subprocess.run(cmd + encoder + [str(clips_dir / name)], check=True)
        return name

    with ThreadPoolExecutor(max_workers=4) as pool:
        names = list(pool.map(clip, cues))
    subprocess.run(FFMPEG + ["-loop", "1", "-framerate", str(FPS), "-i", str(WORK / "credits.png"),
                             "-frames:v", str(END_FRAMES)] + encoder + [str(clips_dir / "credits.mp4")],
                   check=True)
    concat = clips_dir / "concat.txt"
    concat.write_text("".join(f"file '{name}'\n" for name in names + ["credits.mp4"]))
    mux()

def mux():
    concat = WORK / "clips" / "concat.txt"
    output = HERE / "Ancestors-EP02-Roundtable.mp4"
    temporary = WORK / "final-mux.mp4"
    with wave.open(str(WORK / "mix.wav"), "rb") as file:
        duration = f"{file.getnframes() / file.getframerate():.9f}"
    subprocess.run(FFMPEG + ["-f", "concat", "-safe", "1", "-i", str(concat),
                             "-i", str(WORK / "mix.wav"), "-map", "0:v:0", "-map", "1:a:0",
                             "-c:v", "copy", "-af", "loudnorm=I=-17:TP=-1.5:LRA=7",
                             "-c:a", "aac", "-ar", "48000", "-b:a", "160k",
                             "-t", duration, "-movflags", "+faststart",
                             "-metadata", "title=老祖宗抖起来 EP02 天下分合，真有定数吗？",
                             "-metadata:s:a:0", "language=zho", str(temporary)], check=True)
    temporary.replace(output)
    print(output, flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "render":
        render()
    elif sys.argv[1] == "mux":
        mux()
    else:
        prepare(sys.argv[1])
