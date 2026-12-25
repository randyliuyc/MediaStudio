"""Extract each actual shot and the closing source card for visual QA."""
from pathlib import Path
import json
import subprocess

work = Path(__file__).resolve().parent
movie = work.parents[1] / "Ancestors-EP02-Debate.mp4"
cues = json.loads((work / "timeline.json").read_text())
frames = [round(cue["start"] * 24) + cue["frames"] // 2 for cue in cues]
frames.append(round(cues[-1]["end"] * 24) + 96)
selection = "+".join(f"eq(n,{frame})" for frame in frames)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(movie),
                "-vf", f"select='{selection}',scale=240:426:flags=lanczos,"
                       "tile=5x2:padding=6:margin=6:color=0x222222",
                "-fps_mode", "vfr", "-frames:v", "2", "-q:v", "3",
                str(work / "qa-contact-%02d.jpg")], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(cues[-1]["end"] + 4),
                "-i", str(movie), "-frames:v", "1", "-q:v", "2",
                str(work / "qa-credits.jpg")], check=True)
