from pathlib import Path
import json
import subprocess as sp
import wave

import numpy as np

ROOT = Path(__file__).resolve().parent
WORK = ROOT / 'work'
WORK.mkdir(exist_ok=True)
SR = 48000
DURATION = 51.6

# Each group shares a shot window. Lines within a group are spoken separately
# to align the burned-in caption and preserve a short natural breath.
GROUPS = [
    (0.28, 3.88, 195, ['这两袋面包，哪一袋的钠更多？']),
    (4.16, 8.80, 205, ['我是宋医生。', '今天，我们把这个健康问题讲清楚。']),
    (9.22, 16.82, 192, ['先把包装翻过来，', '找到营养成分表里的“钠”。', '再看这个数字是按多少克标的。']),
    (17.16, 24.86, 206, ['这两款都是按每一百克标的。', '重量一样，', '钠这一行数字更低的这款，钠就更少。']),
    (25.16, 33.62, 190, ['如果早餐吃了五十克，', '那你吃进去的钠，', '就是每一百克标示量的一半。']),
    (34.16, 39.90, 202, ['想少摄入一点钠，', '下次买同类面包，把这两处放在一起看。']),
    (40.12, 51.27, 215, ['还有什么健康问题想弄明白？', '欢迎在评论区留言。', '我会挑大家关心的问题，做成下一期。', '关注我，我们下期见。']),
]


def decode(path, tempo=1):
    pcm = sp.check_output(['ffmpeg', '-v', 'error', '-i', str(path), '-af',
                           f'atempo={tempo:.5f}', '-ac', '1', '-ar', str(SR),
                           '-f', 'f32le', '-'])
    samples = np.frombuffer(pcm, dtype='<f4').copy()
    stride = SR // 100
    windows = samples[:len(samples) // stride * stride].reshape(-1, stride)
    active = np.flatnonzero(np.sqrt(np.mean(windows**2, axis=1)) > 0.0025)
    assert len(active), path
    begin = max(0, (active[0] - 4) * stride)
    end = min(len(samples), (active[-1] + 8) * stride)
    samples = samples[begin:end]
    fade = np.linspace(0, 1, 240)
    samples[:240] *= fade
    samples[-240:] *= fade[::-1]
    peak = np.max(np.abs(samples))
    return samples * (0.76 / peak)


def timestamp(sec):
    milliseconds = round(sec * 1000)
    minutes, remain = divmod(milliseconds, 60000)
    seconds, millis = divmod(remain, 1000)
    return f'00:{minutes:02}:{seconds:02},{millis:03}'


def build():
    track = np.zeros(round(DURATION * SR), dtype=np.float32)
    cues = []
    for group, (start, stop, rate, lines) in enumerate(GROUPS):
        paths = []
        for index, line in enumerate(lines):
            path = WORK / f'voice-{group}-{index}.aiff'
            sp.run(['say', '-v', 'Tingting', '-r', str(rate), '-o', str(path), line], check=True)
            paths.append(path)
        samples = [decode(path) for path in paths]
        pause = 0.19 if group != 6 else 0.17
        available = stop - start - pause * (len(lines) - 1)
        native_time = sum(len(chunk) / SR for chunk in samples)
        tempo = max(0.96, native_time / available)
        if not 0.99 <= tempo <= 1.01:
            samples = [decode(path, tempo) for path in paths]
        cursor = start
        for line, chunk in zip(lines, samples, strict=True):
            offset = round(cursor * SR)
            track[offset:offset + len(chunk)] = chunk
            end = cursor + len(chunk) / SR
            cues.append({'start': round(cursor, 3), 'end': round(min(stop + 0.095, end + 0.11), 3), 'text': line})
            cursor = end + pause
        assert cursor - pause < stop + 0.08, (group, cursor, stop)
        print(f'镜头 {group + 1}: {start:.2f}–{cursor - pause:.2f} 秒，语速系数 {tempo:.3f}')

    with wave.open(str(WORK / 'narration.wav'), 'wb') as out:
        out.setparams((1, 2, SR, 0, 'NONE', 'not compressed'))
        out.writeframes((track * 32767).astype('<i2').tobytes())
    (WORK / 'cues.json').write_text(json.dumps(cues, ensure_ascii=False, indent=2))
    (ROOT / '面包里的钠-简体字幕.srt').write_text('\n'.join(
        f'{index}\n{timestamp(cue["start"])} --> {timestamp(cue["end"])}\n{cue["text"]}\n'
        for index, cue in enumerate(cues, 1)))


if __name__ == '__main__':
    build()
