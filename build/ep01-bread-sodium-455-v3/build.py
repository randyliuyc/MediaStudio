from io import BytesIO
from math import ceil
from pathlib import Path
import json
import re
import subprocess as sp
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import visuals as picture

ROOT = Path(__file__).resolve().parent
WORK = ROOT / 'work'
NAME = '面包里的钠-第三版-全中文版'
VIDEO = ROOT / (NAME + '.mp4')
AUDIO = ROOT / '面包里的钠-Vivian音色试听.wav'
RATE = 48000


def ffmpeg(parameters):
    return sp.check_output(['ffmpeg', '-v', 'error', '-nostdin', *parameters])


def read_audio(path):
    data = ffmpeg(['-i', str(path), '-vn', '-ar', str(RATE), '-ac', '1', '-f', 'f32le', '-'])
    return np.frombuffer(data, dtype='<f4')


def silence(seconds):
    return np.zeros(round(seconds * RATE), dtype=np.float32)


def write_audio(path, data, rate=RATE):
    with wave.open(str(path), 'wb') as out:
        out.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
        out.writeframes(np.rint(np.clip(data, -1.0, 1.0) * 32767).astype('<i2').tobytes())


def timecode(seconds):
    mm, ss = divmod(round(seconds * 1000), 60000)
    ss, ms = divmod(ss, 1000)
    return f'00:{mm:02}:{ss:02},{ms:03}'


def mix():
    plan = json.loads((ROOT / 'timing.json').read_text())
    shot_plan = plan['shots']
    script = json.loads((ROOT / 'script.json').read_text())
    clips = {i: read_audio(WORK / f'master-vivian-{i}.wav') for i in range(1, 5)}
    parts = [silence(.23)]
    cursor = len(parts[0])
    starts = [0.0]
    cues = []
    for i, (shot, texts) in enumerate(zip(shot_plan, script, strict=True)):
        take, a, b, pad, bounds = shot
        holes = [(l, r) for l, r in plan['quiet_centers'][str(take)] if a <= l < r <= b]
        edges = [a, *(edge for gap in holes for edge in gap), b]
        kept = []
        for start, end in zip(edges[::2], edges[1::2], strict=True):
            segment = clips[take][round(start * RATE):round(end * RATE)].copy()
            assert len(segment) > 480, (start, end)
            for sample in (segment[:144], segment[-144:]):
                assert np.sqrt(np.mean(sample**2)) < .023, (take, start, end)
            segment[:144] *= np.linspace(0, 1, 144)
            segment[-144:] *= np.linspace(1, 0, 144)
            kept.append(segment)
        data = np.concatenate(kept)
        offset = cursor / RATE - a

        def timeline(sec):
            # Captions follow removal of the middle of silent gaps.
            removed = sum(max(0.0, min(sec, right) - left) for left, right in holes)
            return sec + offset - removed

        if i:
            starts.append(max(starts[-1] + .20, timeline(bounds[0][0]) - .12))
        for (begin, end), words in zip(bounds, texts, strict=True):
            assert a <= begin <= end <= b, (shot, words)
            assert not re.search(r'[A-Za-z]', words), words
            cues.append({'start': max(cursor/RATE, timeline(begin)-.04),
                         'end': timeline(end)+.15, 'text': words.replace('‘', '“').replace('’', '”')})
        parts.extend([data, silence(pad)])
        cursor += len(data) + len(parts[-1])
    for left, right in zip(cues, cues[1:]):
        left['end'] = min(left['end'], right['start'] - .035)
        assert left['start'] < left['end'] < right['start'], (left, right)
    cue_index = 0
    for i, texts in enumerate(script):
        if i and starts[i] < cues[cue_index - 1]['end']:
            starts[i] = (cues[cue_index - 1]['end'] + cues[cue_index]['start']) / 2
        cue_index += len(texts)
    frames = max(ceil(cursor / RATE * picture.FPS), 49 * picture.FPS)
    total = frames / picture.FPS
    track = np.concatenate(parts)
    track = np.pad(track, (0, round(total * RATE) - len(track)))
    pre = WORK / 'narration-unmastered.wav'
    write_audio(pre, track)
    qc = sp.run(['ffmpeg', '-hide_banner', '-nostdin', '-i', str(pre), '-af', 'ebur128=peak=true',
                 '-f', 'null', '-'], check=True, capture_output=True, text=True).stderr
    integrated = float(re.findall(r'I:\s+(-?\d+\.\d+) LUFS', qc)[-1])
    gain = -18.0 - integrated
    ffmpeg(['-y', '-i', str(pre), '-af',
            f'volume={gain:+.2f}dB,alimiter=limit=0.76:attack=5:release=55:level=false:latency=true',
            '-c:a', 'pcm_s16le', str(WORK / 'narration.wav')])
    schedule = {'starts': starts, 'cues': cues, 'duration': total}
    (WORK / 'sync.json').write_text(json.dumps(schedule, ensure_ascii=False, indent=2))
    (ROOT / (NAME + '.srt')).write_text('\n'.join(f'{i}\n{timecode(cue["start"])} --> '
                                                 f'{timecode(cue["end"])}\n{cue["text"]}\n'
                                       for i, cue in enumerate(cues, 1)))
    return schedule, frames


def render():
    schedule, frames = mix()
    picture.cover()
    ffmpeg(['-y', '-i', str(WORK / 'audition-vivian-1.wav'), '-vn', '-c:a', 'pcm_s16le', str(AUDIO)])
    command = ['ffmpeg', '-nostdin', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
               '-s', f'{picture.W}x{picture.H}', '-r', str(picture.FPS), '-i', 'pipe:0',
               '-i', str(WORK / 'narration.wav'), '-map', '0:v:0', '-map', '1:a:0',
               '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
               '-vf', 'scale=out_color_matrix=bt709', '-colorspace', 'bt709', '-color_trc', 'bt709',
               '-color_primaries', 'bt709', '-c:a', 'aac', '-b:a', '144k', '-movflags', '+faststart',
               '-metadata', 'title=面包里的钠', '-metadata:s:a:0', 'language=zho', str(VIDEO)]
    with sp.Popen(command, stdin=sp.PIPE) as process:
        for index in range(frames):
            process.stdin.write(picture.animation(index/picture.FPS, schedule).tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError('视频编码失败')
    print(f'{schedule["duration"]:.2f} 秒，{len(schedule["cues"])} 条字幕')


def contact():
    sync = json.loads((WORK / 'sync.json').read_text())
    cues = sync['cues']
    points = [cues[i]['start'] + (cues[i]['end'] - cues[i]['start']) * .65 for i in (0, 2, 4, 8, 11, 13, 15, 17)]
    sheet = Image.new('RGB', (1080, 1006), picture.PAPER)
    draw = ImageDraw.Draw(sheet)
    label = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 15)
    for i, t in enumerate(points):
        frame_data = ffmpeg(['-ss', str(t), '-i', str(VIDEO), '-frames:v', '1', '-vf', 'scale=270:480',
                             '-c:v', 'png', '-f', 'image2pipe', '-'])
        x, y = i % 4 * 270, i // 4 * 503
        sheet.paste(Image.open(BytesIO(frame_data)), (x, y))
        draw.text((x+12, y+483), f'{t:.2f}秒', fill=picture.INK, font=label)
    sheet.save(WORK / '解码抽帧.jpg', quality=93)


if __name__ == '__main__':
    import sys

    if sys.argv[1:] == ['contact']:
        contact()
    else:
        render()
