"""Extract the midpoint of every actual dialogue/credits shot into review images."""
from pathlib import Path
import json
import subprocess

work = Path(__file__).resolve().parent
episode = work.parents[1] / "Ancestors-EP02-Roundtable-Extended.mp4"
cues = json.loads((work / "timeline.json").read_text())
fps = 24
frames = [round(cue["start"] * fps) + cue["frames"] // 2 for cue in cues]
selection = "+".join(f"eq(n,{frame})" for frame in frames)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(episode),
                "-vf", f"select='{selection}',scale=250:444:flags=lanczos,"
                       "tile=5x3:padding=6:margin=6:color=0x222222",
                "-fps_mode", "vfr", "-frames:v", "4", "-q:v", "3",
                str(work / "qa-contact-%02d.jpg")], check=True)
for page in (1, 2):
    t = cues[-1]["end"] + 4 + 8 * (page - 1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.6f}", "-i", str(episode),
                    "-frames:v", "1", "-q:v", "2", str(work / f"qa-credits-{page}.jpg")], check=True)
