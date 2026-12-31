#!/usr/bin/env python3
"""Render the private 45-second cut locally with Core Graphics, Python and FFmpeg."""

import argparse
from array import array
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave


PROJECT = Path(__file__).resolve().parent
SOURCES = PROJECT / '源素材'
OUTPUT = PROJECT.parent
STEM = '老刘和他的AI团队-EP01-全面停工-45秒样片'
VOICE = PROJECT / '旁白-45秒-替换位.wav'
ORIGINAL = SOURCES / 'music-45s-e7659f5472d9.wav'
SAMPLE_RATE = 48_000
CHANNELS = 2
DURATION = 45
FRAMES = 1350
FPS = 30


def run(*command, **options):
    subprocess.run(command, check=True, **options)


def samples(seconds):
    return round(seconds * SAMPLE_RATE)


def inspect_wave(file):
    signature = (file.getnchannels(), file.getsampwidth(), file.getframerate(), file.getnframes())
    if signature != (CHANNELS, 2, SAMPLE_RATE, DURATION * SAMPLE_RATE):
        raise ValueError('旁白须为 45.000 秒、48 kHz、16 位双声道 PCM WAV')


def edit_voice():
    with wave.open(str(ORIGINAL), 'rb') as source:
        inspect_wave(source)
        original = array('h', source.readframes(source.getnframes()))
    if sys.byteorder != 'little':
        original.byteswap()

    # Entries are original in/out times in seconds, followed by fades in/out in ms.
    keep = ((0, 3.930, 0, 8), (5.850, 26.080, 6, 8),
            (28.700, 43.412, 8, 10), (43.800, 45.000, 6, 0))
    gain = 10 ** (2.7 / 20)
    edited = array('h', [0]) * (DURATION * SAMPLE_RATE * CHANNELS)
    for start, end, fade_in_ms, fade_out_ms in keep:
        first, stop = samples(start), samples(end)
        duration = stop - first
        destination = samples(43.412) if start == 43.800 else first
        fade_in = samples(fade_in_ms / 1000)
        fade_out = samples(fade_out_ms / 1000)
        for offset in range(duration):
            envelope = 1.0
            if offset < fade_in:
                envelope = offset / (fade_in - 1)
            if offset >= duration - fade_out:
                envelope = (duration - 1 - offset) / (fade_out - 1)
            for channel in range(CHANNELS):
                value = original[(first + offset) * CHANNELS + channel]
                edited[(destination + offset) * CHANNELS + channel] = round(value * gain * envelope)

    if sys.byteorder != 'little':
        edited.byteswap()
    with wave.open(str(VOICE), 'wb') as output:
        output.setparams((CHANNELS, 2, SAMPLE_RATE, 0, 'NONE', 'not compressed'))
        output.writeframes(edited.tobytes())


def srt_time(seconds):
    whole, milliseconds = divmod(round(seconds * 1000), 1000)
    minutes, seconds = divmod(whole, 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}'


def write_srt(path):
    cues = json.loads((PROJECT / '字幕节奏.json').read_text(encoding='utf-8'))
    blocks = [f'{index}\n{srt_time(cue["start"])} --> {srt_time(cue["end"])}\n{cue["text"]}'
              for index, cue in enumerate(cues, 1)]
    path.write_text('\n\n'.join(blocks) + '\n', encoding='utf-8')


def render_video(binary, voice, video):
    with subprocess.Popen([str(binary), str(PROJECT)], stdout=subprocess.PIPE) as frames:
        try:
            run('ffmpeg', '-hide_banner', '-loglevel', 'warning', '-y',
                '-f', 'rawvideo', '-pixel_format', 'bgra', '-video_size', '1920x1080',
                '-framerate', str(FPS), '-i', 'pipe:0', '-i', str(voice),
                '-map', '0:v:0', '-map', '1:a:0', '-frames:v', str(FRAMES),
                '-vf', 'scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p',
                '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-profile:v', 'high',
                '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709',
                '-color_primaries', 'bt709', '-color_trc', 'bt709',
                '-c:a', 'aac', '-b:a', '256k', '-ar', str(SAMPLE_RATE),
                '-movflags', '+faststart', str(video), stdin=frames.stdout)
        finally:
            frames.stdout.close()
        if frames.wait() != 0:
            raise RuntimeError('Core Graphics 渲染中断')


def contact_sheet(binary, video, output, scratch):
    # Frame numbers include heads and tails, both sides of major cuts, and the form reveal.
    frames = (0, 54, 152, 179, 180, 288, 390, 419, 420, 483,
              545, 546, 657, 701, 702, 719, 720, 817, 925, 1049,
              1050, 1131, 1259, 1267, 1279, 1305, 1349)
    selected = '+'.join(f'eq(n,{number})' for number in frames)
    pattern = str(scratch / 'check-%02d.png')
    run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(video),
        '-vf', f"select='{selected}',scale=640:360", '-fps_mode', 'vfr',
        '-start_number', '0', '-threads', '1', pattern)
    run(str(binary), '--contact-sheet', str(scratch), str(output), *map(str, frames))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--voice-only', action='store_true', help='仅按原音重建旁白替换位 WAV')
    parser.add_argument('--voice', type=Path, help='使用已对齐的 45 秒替换 WAV')
    parser.add_argument('--preview', type=Path, help='输出代表帧预览到该目录，无需编码整片')
    args = parser.parse_args()
    if args.voice_only:
        edit_voice()
        return

    with TemporaryDirectory(prefix='ep01-cut-') as temporary:
        scratch = Path(temporary)
        binary = scratch / 'DrawCut'
        run('swiftc', '-O', '-module-cache-path', str(scratch / 'modules'),
            str(PROJECT / 'DrawCut.swift'), '-o', str(binary))
        if args.preview:
            args.preview.mkdir(parents=True, exist_ok=True)
            run(str(binary), str(PROJECT), '--preview', str(args.preview.resolve()))
            return

        if args.voice is None and not VOICE.exists():
            edit_voice()
        voice = (args.voice or VOICE).resolve()
        with wave.open(str(voice), 'rb') as file:
            inspect_wave(file)

        # Only replace deliverables after every stage has succeeded.
        video = scratch / (STEM + '.mp4')
        subtitle = scratch / (STEM + '.srt')
        contact = scratch / '拼帧核查.jpg'
        render_video(binary, voice, video)
        write_srt(subtitle)
        contact_sheet(binary, video, contact, scratch)
        for file in (video, subtitle, contact):
            shutil.move(file, OUTPUT / file.name)


if __name__ == '__main__':
    main()
