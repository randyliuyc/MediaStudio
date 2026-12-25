"""Check the delivered file against the subtitle and audio timeline."""
from array import array
import json
from math import sqrt
from pathlib import Path
import statistics
import subprocess
import wave

WORK = Path(__file__).resolve().parent
HERE = WORK.parent
MOVIE = HERE / "Ancestors-EP02-Roundtable.mp4"
RATE = 24000
cues = json.loads((WORK / "timeline.json").read_text())
probe = json.loads(subprocess.check_output([
    "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(MOVIE)
]))
video, audio = probe["streams"]
assert (video["codec_name"], video["width"], video["height"], video["pix_fmt"]) == ("h264", 1080, 1920, "yuv420p")
assert audio["codec_name"] == "aac" and int(audio["sample_rate"]) == 48000
assert 100 <= float(probe["format"]["duration"]) <= 145
assert int(video["nb_frames"]) == round(cues[-1]["end"] * 24) + 240
assert cues[0]["voice_start"] <= .1 and cues[1]["voice_start"] <= 3
assert all(c["start"] <= c["voice_start"] < c["voice_end"] <= c["end"] for c in cues)
assert all(a["end"] == b["start"] for a, b in zip(cues, cues[1:]))
subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(MOVIE), "-map", "0:v:0",
                "-map", "0:a:0", "-f", "null", "-"], check=True)
final = array("h", subprocess.check_output([
    "ffmpeg", "-v", "error", "-i", str(MOVIE), "-map", "0:a:0", "-ac", "1", "-ar",
    str(RATE), "-f", "s16le", "pipe:1"
]))
with wave.open(str(WORK / "mix.wav"), "rb") as handle:
    dry = array("h", handle.readframes(handle.getnframes()))
step = RATE // 100
def envelope(audio):
    return [sqrt(sum(k * k for k in audio[n:n + step]) / step)
            for n in range(0, len(audio), step)]
final_env = envelope(final)
dry_env = envelope(dry)
shifts = []
for c in cues:
    first = round(c["voice_start"] * 100) + 5
    last = round(c["voice_end"] * 100) - 5
    reference = dry_env[first:last]
    candidates = range(-4, 5)
    shift = max(candidates, key=lambda k: statistics.correlation(reference, final_env[first + k:last + k]))
    shifts.append(shift)
    assert abs(shift) <= 2, (c["id"], shift)
tail = final[round((cues[-1]["end"] + .2) * RATE):]
assert max(map(abs, tail)) < 50, "Unintended sound under the source card"

midpoints = [round((c["start"] + c["end"]) * 12) for c in cues]
midpoints += [int(video["nb_frames"]) - 2]
expression = "+".join(f"eq(n\\,{n})" for n in midpoints)
subprocess.run([
    "ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(MOVIE),
    "-vf", f"select={expression},scale=216:384,tile=7x4:padding=4:margin=4:color=0x201818",
    "-frames:v", "1", str(WORK / "all-cues.jpg")
], check=True)
print(f"Full decode OK, {video['nb_frames']} frames, {probe['format']['duration']} s")
print(f"{len(cues)} visually sampled subtitle windows plus the end card")
print(f"Liu Bang voice at {cues[0]['voice_start']:.3f}s, Qin reply at {cues[1]['voice_start']:.3f}s")
print(f"Final audio envelope delay across all turns: {min(shifts)*10:+} to {max(shifts)*10:+} ms")
