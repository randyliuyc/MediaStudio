"""Cut the recorded performances and render the extended vertical episode offline."""
from array import array
from concurrent.futures import ThreadPoolExecutor
import importlib.util
from itertools import groupby
import json
from pathlib import Path
import subprocess
import sys
import wave

from record import EPISODE, HERE, TAKES, VOICES, chosen_takes, dialogue

WORK = HERE / "work"
CAPTIONS = HERE / "captions"
BASENAME = "Ancestors-EP02-Roundtable-Extended"
OUTPUT = EPISODE / (BASENAME + ".mp4")
sys.path.insert(0, str(EPISODE))
spec = importlib.util.spec_from_file_location("original_assembly", EPISODE / "assemble.py")
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
sys.path.remove(str(EPISODE))
FFMPEG, FPS, RATE, SAMPLES = original.FFMPEG, original.FPS, original.RATE, original.FRAME_SAMPLES
CREDITS = (8 * FPS, 8 * FPS)
FOLEY = {1: "metal", 2: "ledger", 5: "sack", 30: "ledger", 36: "ledger",
         46: "metal", 57: "metal", 59: "ledger"}

def write_wave(path, audio):
    with wave.open(str(path), "wb") as dest:
        dest.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        dest.writeframes(audio.tobytes())

def srt_time(frame):
    ms = round(frame * 1000 / FPS)
    hours, ms = divmod(ms, 3_600_000)
    minutes, ms = divmod(ms, 60_000)
    seconds, ms = divmod(ms, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{ms:03d}"

def split_recording(path, ids):
    with wave.open(str(path), "rb") as src:
        assert (src.getnchannels(), src.getsampwidth(), src.getframerate()) == (1, 2, RATE)
        audio = array("h", src.readframes(src.getnframes()))
    cuts = [0]
    position = 0
    # The 1.6 s SSML markers remain silent in the WAV; short dramatic pauses stay in each take.
    for silent, samples in groupby(audio, key=lambda sample: sample == 0):
        length = sum(1 for _ in samples)
        if silent and length >= RATE * 1.58 and position and position + length < len(audio):
            cuts.append(position + length // 2)
        position += length
    cuts.append(len(audio))
    if len(cuts) != len(ids) + 1:
        raise ValueError(f"{path.name}: {len(cuts) - 1} marker sections for {len(ids)} cues")
    for i, start, end in zip(ids, cuts[:-1], cuts[1:], strict=True):
        write_wave(WORK / f"speech-{i:02}.wav", audio[start:end])
    print(f"{path.name} → {', '.join(map(str, ids))}", flush=True)

def load_recordings():
    retakes = {}
    for path in sorted(TAKES.glob("*-*.wav")):
        key, *values = path.stem.split("-")
        ids = [int(n) for n in values]
        for i in ids:
            if i in retakes or not chosen_takes(key, [i]):
                raise ValueError(f"Invalid or duplicate retake {path.name}")
            retakes[i] = path.name
    for key in VOICES:
        ids = [i for i, _ in chosen_takes(key)]
        if all(i in retakes for i in ids):
            continue
        split_recording(TAKES / f"{key}.wav", ids)
    for path in sorted(TAKES.glob("*-*.wav")):
        split_recording(path, [int(n) for n in path.stem.split("-")[1:]])
    return retakes

def prepare():
    WORK.mkdir(exist_ok=True)
    CAPTIONS.mkdir(exist_ok=True)
    original_lines = original.lines()
    retakes = load_recordings()
    mix, cues, subtitles = array("h"), [], []
    rows = dialogue()
    for index, (actor, shot, chapter, reuse, caption) in enumerate(rows, 1):
        text = caption.split("/")
        assert len(text) <= 2 and all(len(row) <= 20 for row in text), (index, text)
        if int(reuse):
            assert "".join(text) == original_lines[int(reuse) - 1][-1], (index, text, reuse)
            source = EPISODE / "assets" / "speech" / f"{int(reuse):02}.wav"
        else:
            source = WORK / f"speech-{index:02}.wav"
        voice = original.normalize(original.trim(original.raw(source)))
        start = len(mix) // SAMPLES
        is_section = index == 1 or chapter != rows[index - 2][2]
        lead = 4 if index in FOLEY else 2 if is_section else 1
        tail = 16 if index in (25, 42, 53) else 66 if index == len(rows) else 6
        if index in (14, 17, 29, 45, 52):
            tail = 3
        mix.extend(array("h", [0]) * (lead * SAMPLES))
        voice_start = len(mix) / RATE
        mix.extend(voice)
        voice_end = len(mix) / RATE
        mix.extend(array("h", [0]) * ((-len(mix)) % SAMPLES + tail * SAMPLES))
        if index in FOLEY:
            original.add_effect(mix, start * SAMPLES, FOLEY[index])
        end = len(mix) // SAMPLES
        cue = dict(id=index, actor=actor, shot=shot, chapter=chapter, text=text,
                   start=start / FPS, end=end / FPS, frames=end - start,
                   voice_start=voice_start, voice_end=voice_end,
                   audio=retakes.get(index, str(source.relative_to(EPISODE))))
        cues.append(cue)
        subtitles.append(f"{index}\n{srt_time(start)} --> {srt_time(end)}\n" + "\n".join(text))
    mix.extend(array("h", [0]) * (sum(CREDITS) * SAMPLES))
    write_wave(WORK / "mix.wav", mix)
    (WORK / "timeline.json").write_text(json.dumps(cues, ensure_ascii=False, indent=2) + "\n")
    (CAPTIONS / (BASENAME + ".srt")).write_text("\n\n".join(subtitles) + "\n")
    print(f"{len(cues)} cues, {len(mix)/RATE:.3f}s, {len(mix)//SAMPLES} frames", flush=True)

def chapters(cues):
    events = [(cue["start"], cue["chapter"]) for index, cue in enumerate(cues)
              if index == 0 or cue["chapter"] != cues[index - 1]["chapter"]]
    screen_end = cues[-1]["end"]
    events.extend([(screen_end, "题引、史料与诗歌"), (screen_end + sum(CREDITS) / FPS, "")])
    metadata = [";FFMETADATA1", "title=老祖宗抖起来 EP02 · 天下分合，真有定数吗？（长版）"]
    for (start, title), (end, _) in zip(events[:-1], events[1:], strict=True):
        metadata.extend(["[CHAPTER]", "TIMEBASE=1/1000", f"START={round(start*1000)}",
                         f"END={round(end*1000)}", f"title={title}"])
    path = WORK / "chapters.ffmetadata"
    path.write_text("\n".join(metadata) + "\n")
    return path

def render():
    subprocess.run(["swift", "-module-cache-path", str(WORK / "swift-cache"),
                    str(HERE / "graphics.swift"), str(HERE)], check=True)
    cues = json.loads((WORK / "timeline.json").read_text())
    clips = WORK / "clips"
    clips.mkdir(exist_ok=True)
    encoder = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-threads", "2",
               "-pix_fmt", "yuv420p", "-r", str(FPS), "-colorspace", "bt709",
               "-color_trc", "bt709", "-color_primaries", "bt709"]

    def clip(cue):
        index, frames, shot = cue["id"], cue["frames"], cue["shot"]
        target = clips / f"{index:02}.mp4"
        art = WORK / f"art-{shot}.png"
        overlay = WORK / f"overlay-{index:02}.png"
        amplitude = 0.015 if shot in {"wide", "reaction", "caosun", "suitang", "dusong"} else 0.028
        speed = amplitude / max(1, frames - 1)
        crop = (f"scale=1904:1904:flags=bicubic,zoompan=z='1+on*{speed:.9f}'"
                f":x='(iw-iw/zoom)/2':y='(ih-ih/zoom)*0.42':d={frames}"
                f":s=952x952:fps={FPS},format=yuv420p,pad=1080:1920:64:324")
        subprocess.run(FFMPEG + ["-filter_complex_threads", "1", "-i", str(art),
                       "-i", str(overlay), "-filter_complex", f"[0:v]{crop}[art];[art][1:v]overlay",
                       "-frames:v", str(frames)] + encoder + [str(target)], check=True)
        print(f"镜头 {index:02} · {frames} 帧", flush=True)
        return target.name

    with ThreadPoolExecutor(max_workers=4) as pool:
        names = list(pool.map(clip, cues))
    for i, frames in enumerate(CREDITS, 1):
        name = f"credits-{i}"
        target = clips / (name + ".mp4")
        subprocess.run(FFMPEG + ["-loop", "1", "-framerate", str(FPS), "-i",
                       str(WORK / (name + ".png")), "-frames:v", str(frames)] + encoder + [str(target)], check=True)
        names.append(target.name)
    manifest = clips / "concat.txt"
    frame_counts = [cue["frames"] for cue in cues] + list(CREDITS)
    manifest.write_text("".join(f"file '{name}'\nduration {frames / FPS:.9f}\n"
                                for name, frames in zip(names, frame_counts, strict=True)))
    duration = sum(frame_counts) / FPS
    temporary = WORK / "mux.mp4"
    subprocess.run(FFMPEG + ["-f", "concat", "-safe", "1", "-i", str(manifest),
                  "-i", str(WORK / "mix.wav"), "-i", str(chapters(cues)),
                  "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "2", "-map_chapters", "2",
                  "-c:v", "copy", "-af", "loudnorm=I=-17:TP=-1.5:LRA=7",
                  "-c:a", "aac", "-ar", "48000", "-b:a", "160k", "-t", f"{duration:.9f}",
                  "-movflags", "+faststart",
                  "-metadata:s:a:0", "language=zho", str(temporary)], check=True)
    temporary.replace(OUTPUT)
    print(OUTPUT, flush=True)

if __name__ == "__main__":
    {"prepare": prepare, "render": render}[sys.argv[1]]()
