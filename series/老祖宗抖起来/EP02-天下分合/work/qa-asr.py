"""Transcribe each subtitle window from the actual final AAC stream on device."""
from array import array
from pathlib import Path
import json
import re
import subprocess

import sherpa_onnx
from pypinyin import lazy_pinyin

WORK = Path(__file__).resolve().parent
HERE = WORK.parent
RATE = 16000
cues = json.loads((WORK / "timeline.json").read_text())
model_dir = next(WORK.glob("sherpa-onnx-sense-voice-*-2024-07-17"))
model = sherpa_onnx.OfflineRecognizer.from_sense_voice(
    model=str(model_dir / "model.int8.onnx"),
    tokens=str(model_dir / "tokens.txt"), language="zh", use_itn=False, num_threads=3,
)
decoded = subprocess.run(
    ["ffmpeg", "-v", "error", "-i", str(HERE / "Ancestors-EP02-Roundtable.mp4"),
     "-map", "0:a:0", "-ac", "1", "-ar", str(RATE), "-f", "s16le", "pipe:1"],
    stdout=subprocess.PIPE, check=True,
).stdout
samples = array("h", decoded)

def phonetics(value):
    return lazy_pinyin(re.sub(r"[^\u3400-\u9fff]", "", value))

def edit_count(left, right):
    row = list(range(len(right) + 1))
    for i, a in enumerate(left, 1):
        next_row = [i]
        for j, b in enumerate(right, 1):
            next_row.append(min(next_row[-1] + 1, row[j] + 1, row[j - 1] + (a != b)))
        row = next_row
    return row[-1]

scored = []
for cue in cues:
    start = round(cue["start"] * RATE)
    end = round(cue["end"] * RATE)
    stream = model.create_stream()
    stream.accept_waveform(RATE, [x / 32768.0 for x in samples[start:end]])
    model.decode_stream(stream)
    observed = stream.result.text
    expected = "".join(cue["text"])
    points = edit_count(phonetics(observed), phonetics(expected))
    scored.append(dict(cue=cue["id"], actor=cue["actor"], expected=expected, heard=observed,
                       pinyin_edits=points, reference_syllables=len(phonetics(expected)),
                       first_token=stream.result.timestamps[0] if stream.result.timestamps else None,
                       last_token=stream.result.timestamps[-1] if stream.result.timestamps else None))
    print(f"{cue['id']:02} {cue['actor']} {points:2} | {observed} | {expected}", flush=True)
(WORK / "qa-asr.json").write_text(json.dumps(scored, ensure_ascii=False, indent=2))
total, refs = (sum(item[key] for item in scored) for key in ("pinyin_edits", "reference_syllables"))
print(f"{refs} reference syllables, {total} pinyin edits", flush=True)
