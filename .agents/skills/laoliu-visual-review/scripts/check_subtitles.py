#!/usr/bin/env python3
"""Validate an episode SRT and compare replacement windows to approved segment SRTs."""
import argparse
from pathlib import Path
import re


TIMESTAMP = r"(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})"
TIMING = re.compile(rf"{TIMESTAMP} --> {TIMESTAMP}")


def milliseconds(parts):
    hours, minutes, seconds, decimal = map(int, parts)
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + decimal


def read_srt(path, end_ms):
    content = path.read_text(encoding="utf-8-sig").strip("\n")
    if not content.strip():
        raise ValueError(f"{path}: expected a nonempty SRT")
    cues = []
    previous_end = 0
    for number, block in enumerate(re.split(r"\n(?:[ \t]*\n)+", content), 1):
        lines = block.splitlines()
        timing = TIMING.fullmatch(lines[1].strip()) if len(lines) >= 3 else None
        if lines[0].strip() != str(number) or timing is None or not any(
            line.strip() for line in lines[2:]
        ):
            raise ValueError(f"{path}: invalid number, timing or text at cue {number}")
        start = milliseconds(timing.groups()[:4])
        end = milliseconds(timing.groups()[4:])
        if not previous_end <= start < end <= end_ms:
            raise ValueError(f"{path}: cue {number} overlaps, runs backwards or exceeds {end_ms} ms")
        cues.append((start, end, tuple(lines[2:])))
        previous_end = end
    return cues


def check_replacements(cues, replacements, episode_end):
    previous_end = 0
    for source, start, end, wav_in in sorted(replacements, key=lambda row: row[1]):
        if not previous_end <= start <= wav_in < end <= episode_end:
            raise ValueError(f"{source}: invalid or overlapping replacement window [{start}, {end})")
        expected = [
            (wav_in + cue_start, wav_in + cue_end, text)
            for cue_start, cue_end, text in read_srt(source, end - wav_in)
        ]
        actual = [cue for cue in cues if cue[0] < end and cue[1] > start]
        if actual != expected:
            raise ValueError(
                f"{source}: replacement [{start}, {end}) differs from the SRT shifted once "
                f"by {wav_in} ms ({len(actual)} actual cues, {len(expected)} expected)"
            )
        previous_end = end


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode", type=Path)
    parser.add_argument("end_ms", type=int, help="episode end in timeline milliseconds")
    parser.add_argument(
        "--replace", action="append", nargs=4, default=[],
        metavar=("SOURCE_SRT", "WINDOW_IN_MS", "WINDOW_OUT_MS", "WAV_IN_MS"),
        help="compare all cues intersecting the window to the source SRT shifted by WAV_IN_MS",
    )
    args = parser.parse_args()
    try:
        cues = read_srt(args.episode, args.end_ms)
        replacements = [
            (Path(source), int(start), int(end), int(wav_in))
            for source, start, end, wav_in in args.replace
        ]
        check_replacements(cues, replacements, args.end_ms)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"OK: {len(cues)} cues, {len(replacements)} replacement windows")


if __name__ == "__main__":
    main()
