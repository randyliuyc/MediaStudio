from math import ceil
from io import BytesIO
from pathlib import Path
import json
import re
import subprocess as sp
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
WORK = ROOT / 'work'
FIRST = ROOT.parent / 'ep01-bread-sodium-455'
sys.path.insert(0, str(FIRST))
import film as picture
from voice import GROUPS, timestamp

SAMPLE_RATE = 48000
TEMPO = .94
NAME = '面包里的钠-第二版-龙安灵心'
VIDEO = ROOT / f'{NAME}.mp4'
CAPTIONS = ROOT / f'{NAME}.srt'

# Cuts use the quiet centers between whole passages. Phrase bounds are the
# transcribed word locations corrected to openings and releases in the WAV.
SHOTS = [
    ('a', 0, 2.645, 1.00, [(0.00, 2.49)]),
    ('a', 2.645, 6.351, .62, [(2.81, 3.55), (3.81, 6.20)]),
    ('a', 6.351, 12.230, 1.15, [(6.51, 7.76), (7.99, 9.53), (9.76, 12.09)]),
    ('a', 12.230, 18.880, 1.20, [(12.39, 14.64), (14.95, 15.61), (15.98, 18.71)]),
    ('b', 0, 5.700, 1.50, [(0.00, 2.02), (2.31, 3.50), (3.60, 5.55)]),
    ('b', 5.700, 10.875, .80, [(5.87, 7.27), (7.45, 10.78)]),
    ('b', 10.875, 19.760, 1.35, [(10.99, 13.01), (13.26, 14.78), (15.11, 17.82), (18.08, 19.62)]),
]


def command(args):
    return sp.check_output(['ffmpeg', '-nostdin', '-v', 'error', *args])


def pcm(path):
    data = command(['-i', str(path), '-vn', '-ar', str(SAMPLE_RATE), '-ac', '1', '-f', 'f32le', '-'])
    return np.frombuffer(data, dtype='<f4')


def silence(seconds):
    return np.zeros(round(seconds * SAMPLE_RATE), dtype=np.float32)


def stretch(samples):
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-f', 'f32le', '-ar', str(SAMPLE_RATE), '-ac', '1',
           '-i', 'pipe:0', '-af', f'atempo={TEMPO:.5f}', '-f', 'f32le', 'pipe:1']
    return np.frombuffer(sp.check_output(cmd, input=samples.astype('<f4').tobytes()), dtype='<f4').copy()


def write_wav(path, track):
    with wave.open(str(path), 'wb') as out:
        out.setparams((1, 2, SAMPLE_RATE, 0, 'NONE', 'not compressed'))
        out.writeframes(np.rint(np.clip(track, -1, 1) * 32767).astype('<i2').tobytes())


def master_audio():
    source = {name: pcm(WORK / f'master-{name}.wav') for name in 'ab'}
    leading = silence(.28)
    parts = [leading]
    total = len(leading)
    starts, cues, spans = [], [], []
    for shot, (take, raw_start, raw_end, pad, bounds) in zip(GROUPS, SHOTS, strict=True):
        clip = source[take][round(raw_start * SAMPLE_RATE):round(raw_end * SAMPLE_RATE)]
        if raw_start:
            assert np.max(np.abs(clip[:200])) < .018, (take, raw_start)
        if raw_end not in (18.880, 19.760):
            assert np.max(np.abs(clip[-200:])) < .018, (take, raw_end)
        adjusted = stretch(clip)
        # De-click the splice within the original silent gap only.
        if raw_start:
            adjusted[:240] *= np.linspace(0, 1, 240)
        adjusted[-240:] *= np.linspace(1, 0, 240)
        start = total / SAMPLE_RATE
        starts.append(start)
        factor = len(adjusted) / len(clip)
        for words, (begin, end) in zip(shot[3], bounds, strict=True):
            cues.append({'start': max(start, start + (begin - raw_start) * factor - .045),
                         'end': start + (end - raw_start) * factor + .13, 'text': words})
        parts.extend([adjusted, silence(pad)])
        total += len(adjusted) + len(parts[-1])
        spans.append((start, len(adjusted) / SAMPLE_RATE, pad))

    for old, new in zip(cues, cues[1:]):
        old['end'] = min(old['end'], new['start'] - .04)
    track = np.concatenate(parts)
    frames = max(ceil(len(track) / SAMPLE_RATE * picture.FPS), ceil(49.6 * picture.FPS))
    duration = frames / picture.FPS
    track = np.pad(track, (0, round(duration * SAMPLE_RATE) - len(track)))
    # One global gain keeps the original phrase dynamics intact.
    pre = WORK / 'aligned-before-gain.wav'
    write_wav(pre, track)
    measured = sp.run(['ffmpeg', '-nostdin', '-hide_banner', '-i', str(pre), '-af',
                       'ebur128=peak=true', '-f', 'null', '-'], check=True, capture_output=True, text=True).stderr
    loudness = float(re.findall(r'I:\s+(-?\d+\.\d+) LUFS', measured)[-1])
    peak = float(re.findall(r'Peak:\s+(-?\d+\.\d+) dBFS', measured)[-1])
    gain = min(-17.0 - loudness, -2.5 - peak)
    track *= 10 ** (gain / 20)
    write_wav(WORK / 'narration-v2.wav', track)
    print(f'语音轨 {duration:.2f} 秒，原音响度 {loudness:.1f} LUFS，增益 {gain:+.1f} dB')
    CAPTIONS.write_text('\n'.join(f'{i}\n{timestamp(cue["start"])} --> {timestamp(cue["end"])}\n{cue["text"]}\n'
                                 for i, cue in enumerate(cues, 1)))
    anchors = [(0, 0), (starts[1] - .07, 4), (starts[2] - .07, 9),
               (cues[3]['start'] + .25, 9.60), (cues[4]['start'] + .58, 11.50),
               (cues[5]['start'] + .57, 14), (starts[3] - .07, 17),
               (cues[8]['start'] + .72, 22.08), (starts[4] - .07, 25),
               (cues[10]['start'] + .16, 27.7), (cues[11]['start'] + .62, 30.1),
               (starts[5] - .07, 34), (cues[12]['start'] + .58, 34.8), (cues[13]['start'] + .45, 36.6),
               (starts[6] - .07, 40), (cues[15]['start'], 42.55), (cues[17]['start'], 48.08),
               (duration, 51.6)]
    assert all(a[0] < b[0] for a, b in zip(anchors, anchors[1:]))
    assert all(a['start'] < a['end'] <= b['start'] for a, b in zip(cues, cues[1:]))
    (WORK / 'sync.json').write_text(json.dumps({'cues': cues, 'visual_anchors': anchors,
                                              'spans': spans, 'duration': duration}, ensure_ascii=False, indent=2))
    return cues, np.array(anchors), frames


def render():
    cues, anchors, frames = master_audio()
    cmd = ['ffmpeg', '-y', '-nostdin', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', f'{picture.W}x{picture.H}', '-r', str(picture.FPS), '-i', 'pipe:0',
           '-i', str(WORK / 'narration-v2.wav'), '-map', '0:v:0', '-map', '1:a:0',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
           '-vf', 'scale=out_color_matrix=bt709', '-colorspace', 'bt709', '-color_trc', 'bt709',
           '-color_primaries', 'bt709', '-c:a', 'aac', '-b:a', '144k', '-movflags', '+faststart',
           '-metadata', 'title=面包里的钠', '-metadata:s:a:0', 'language=zho', str(VIDEO)]
    with sp.Popen(cmd, stdin=sp.PIPE) as process:
        for index in range(frames):
            seconds = index / picture.FPS
            visual_time = float(np.interp(seconds, anchors[:, 0], anchors[:, 1]))
            im = picture.animate(visual_time, [])
            picture.caption(im, seconds, cues)
            process.stdin.write(im.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError('FFmpeg did not finish encoding')


def contact():
    sync = json.loads((WORK / 'sync.json').read_text())
    positions = [1.20, 5.52, 13.55, 21.65, 29.70, 36.60, 42.10, 47.00]
    sheet = Image.new('RGB', (1080, 1008), '#f7eddb')
    draw = ImageDraw.Draw(sheet)
    small = ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 16)
    for i, t in enumerate(positions):
        image = command(['-ss', str(t), '-i', str(VIDEO), '-frames:v', '1', '-vf', 'scale=270:480',
                         '-f', 'image2pipe', '-c:v', 'png', '-'])
        x, y = i % 4 * 270, i // 4 * 504
        sheet.paste(Image.open(BytesIO(image)), (x, y))
        draw.text((x + 14, y + 484), f'{t:.2f}s', font=small, fill=picture.INK)
    sheet.save(WORK / 'decoded-contact.jpg', quality=92)
    print(f'{len(sync["cues"])} captions, {sync["duration"]:.2f} seconds')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'contact':
        contact()
    else:
        render()
