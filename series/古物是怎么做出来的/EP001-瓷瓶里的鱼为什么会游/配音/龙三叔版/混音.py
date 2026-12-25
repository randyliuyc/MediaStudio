"""离线复建首集龙三叔版。输出到新的 build 目录，不调用云端。"""
from pathlib import Path
import json
import subprocess
import tempfile
import wave

import numpy as np
from scipy import signal
from scipy.io.wavfile import read, write
from scipy.ndimage import uniform_filter1d

HERE = Path(__file__).resolve().parent
EP = HERE.parents[1]
ROOT = EP.parents[2]
S = 24000
# 起点、保音高倍速、句增益 dB、源音频区间（秒）。A 是已认可原声，B 是一次补录。
# 同句多区间用于缩短气口。第 8 句末尾借用 A 的“瓶颈”。
plan = [
    (.13, 1, 0, [('A', .15, 1.955)]),
    (2.12, 1, 0, [('A', 2.28, 4.735)]),
    (4.84, 1.209, .1, [('A', 5.105, 7.835)]),
    (7.21, 1, -.1, [('A', 8.26, 11.285)]),
    (10.58, 1, .2, [('A', 11.56, 12.91)]),
    (12.42, 1, .1, [('A', 13.225, 15.06)]),
    (14.63, 1.164, 0, [('B', .27, 1.984), ('B', 2.22, 3.812)]),
    (17.62, 1.04, -.1, [('B', 4.308, 5.31), ('A', 2.879, 3.604)]),
    (19.45, 1.15, .2, [('B', 6.176, 6.959), ('B', 7.182, 8.14)]),
    (21.37, 1.28, 0, [('B', 9.026, 9.924), ('B', 10.236, 11.596)]),
    (23.89, 1, 0, [('B', 12.536, 13.987)]),
    (26.52, .946, .05, [('B', 14.734, 16.13)]),
    (28.60, 1.175, 0, [('B', 16.544, 17.329), ('B', 17.64, 19.218)]),
    (31.47, .953, -.15, [('B', 20.502, 21.811)]),
    (33.23, 1.104, -.15, [('B', 22.751, 24.084), ('B', 24.493, 25.51)]),
    (35.57, 1.012, -.15, [('B', 26.012, 27.184), ('B', 27.536, 28.475)]),
    (39.00, 1.071, -.12, [('B', 29.36, 31.024)]),
    (40.92, 1.32, -.12, [('B', 31.35, 31.866), ('B', 32.088, 34.573), ('B', 35.01, 35.589)]),
]


def load(name):
    with wave.open(str(HERE / name)) as f:
        assert f.getparams()[:3] == (1, 2, S)
        return np.frombuffer(f.readframes(f.getnframes()), '<i2') / 32768.


def seg(source, start, end):
    a = source[round(S*start):round(S*end)].copy()
    ramp = np.linspace(0, 1, 144)
    a[:144] *= ramp
    a[-144:] *= ramp[::-1]
    return a


def stretch(x, rate):
    if rate == 1:
        return x
    # 末端补静音供 WSOLA 重叠，按实际能量保留声尾。
    cmd = ['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(S), '-ac', '1',
           '-i', '-', '-af', f'atempo={rate}', '-f', 'f32le', '-']
    raw = subprocess.check_output(cmd, input=np.pad(x, (0, 6000)).astype('<f4').tobytes())
    y = np.frombuffer(raw, '<f4').astype(float)
    return y[:np.flatnonzero(abs(y) > .0015)[-1] + 1250]


def rms(x):
    return np.mean(x*x)**.5


def shape(x, gain):
    y = signal.sosfilt(signal.butter(2, 58, 'highpass', fs=S, output='sos'), x)
    y *= 10**(-18/20) / rms(y)
    envelope = np.sqrt(np.maximum(1.e-9, uniform_filter1d(y*y, size=1800)))
    y *= uniform_filter1d(np.minimum(1., (.135/envelope)**.51), size=820)
    return y * 10**((-17.9 + gain)/20) / rms(y)


def stamp(t):
    return next(i/25 for i in range(1126) if i/25 >= t)


def build():
    base = ROOT / 'build'
    base.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='ep001-long-', dir=base))
    print(work, flush=True)
    stems = work / '分句'
    stems.mkdir()
    cues = json.loads((EP / '文案/cue.json').read_text())
    tracks = {'A': load('01-06.wav'), 'B': load('07-18.wav')}
    timeline = []
    voice = np.zeros(S * 45)
    last = 0
    assert len(plan) == len(cues) == 18
    for i, (start, rate, gain, spans) in enumerate(plan):
        left, right, text = cues[i]
        cap_start = stamp(left - .06)
        cap_end = stamp(min(right + .23, cues[i+1][0] - .06 if i < 17 else 45))
        parts = [seg(tracks[key], a, b) for key, a, b in spans]
        x = shape(stretch(np.concatenate(parts), rate), gain)
        x[:144] *= np.linspace(0, 1, 144)
        x[-240:] *= np.linspace(1, 0, 240)
        pos = round(start*S)
        end = (pos+len(x))/S
        assert pos >= last
        voice[pos:pos+len(x)] = x
        write(stems/f'{i+1:02}.wav', S, x.astype('float32'))
        audible = np.flatnonzero(abs(x) > .004) / S + start
        assert cap_start <= audible[0] and audible[-1] <= cap_end, text
        print(i+1, text, *(round(t, 3) for t in (start, end, audible[0], audible[-1], cap_start, cap_end, start-last/S)))
        timeline.append(dict(index=i+1, text=text, source=spans, tempo=rate, gain_db=gain,
                             track=[start, end], audible=[float(audible[0]), float(audible[-1])],
                             subtitle=[cap_start, cap_end], gap_before=start-last/S))
        last = pos+len(x)
    (work/'对时.json').write_text(json.dumps(timeline, ensure_ascii=False, indent=2))
    vo = signal.resample_poly(voice, 2, 1)
    sr, bed = read(HERE.parent/'music.wav')
    assert sr == 48000 and bed.shape == vo.shape
    bed = bed.astype(float)
    bed *= 1.26 - .31 * np.clip(uniform_filter1d(np.abs(vo), size=15840)*24, 0, 1)
    print("rms dB", 20*np.log10([rms(vo), rms(bed)]))
    write(work/'旁白.wav', sr, vo.astype('float32'))
    master = (vo+bed)*1.06
    m = np.abs(master)
    master = np.sign(master)*np.where(m < .47, m, .47 + .2*np.tanh((m-.47)/.2))
    write(work/'混音.wav', sr, np.round(master*32767).astype('<i2'))
    title = '瓷瓶里的鱼为什么会游'
    out = work / f'{title}-龙三叔版.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-n', '-i', EP/'成片'/f'{title}.mp4',
                    '-i', work/'混音.wav', '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)


if __name__ == '__main__':
    build()
