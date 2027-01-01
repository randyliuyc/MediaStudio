#!/usr/bin/env python3
"""
TotalLINK Suite Academy R03 Audio Engine
- Splits Veritas v01 TTS WAV into exact narration segments
- Places segments on a master timeline with natural breath & reading pauses
- Synthesizes clean, warm, royalty-free corporate-tech underscore (Rhodes + plucked marimba + airy pad)
- Applies smooth sentence-level ducking (VO ~13-14 LU above BGM, zero pumping) & natural chord decay tail
- Generates tactile UI/animation micro-SFX
- Exports separate stems (vo.wav, bgm.wav, sfx.wav) + mastered mix.wav (48 kHz stereo)
- Generates punctuation-aware, speech-aligned SRT subtitles
"""
import json, math, os
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000

def load_and_split_vo(wav_path, expected_count):
    y, sr = sf.read(str(wav_path), dtype='float64')
    if y.ndim > 1:
        y = y.mean(axis=1)
    # Detect active regions separated by >= 0.68s silence
    a = np.flatnonzero(np.abs(y) > 1.5e-5)
    gaps = np.where(np.diff(a) > int(0.68 * sr))[0]
    starts = [int(a[0])] + [int(a[g + 1]) for g in gaps]
    ends = [int(a[g]) + 1 for g in gaps] + [int(a[-1]) + 1]
    assert len(starts) == expected_count, f"Expected {expected_count} segments, got {len(starts)}"
    segs = []
    for s, e in zip(starts, ends):
        chunk = y[s:e]
        # Resample 24k -> 48k cleanly
        if sr != SR:
            chunk = signal.resample_poly(chunk, SR // math.gcd(SR, sr), sr // math.gcd(SR, sr))
        # Gentle 80Hz high-pass to remove sub rumble
        sos = signal.butter(2, 80.0 / (SR / 2), btype='highpass', output='sos')
        chunk = signal.sosfiltfilt(sos, chunk)
        # Normalize per-segment RMS evenly so loudness stays steady across lines
        rms = math.sqrt(float(np.mean(chunk ** 2)) + 1e-12)
        target_rms = 0.135  # ~ -17.4 dBFS RMS while speaking
        gain = min(0.88 / (float(np.max(np.abs(chunk))) + 1e-9), target_rms / rms)
        chunk = chunk * gain
        # Smooth 12ms fade in/out to avoid any clicks
        nfade = min(int(0.012 * SR), len(chunk) // 4)
        if nfade > 1:
            ramp = 0.5 * (1 - np.cos(np.linspace(0, math.pi, nfade)))
            chunk[:nfade] *= ramp
            chunk[-nfade:] *= ramp[::-1]
        segs.append(chunk)
    return segs

def wrap_subtitle_lines(text, max_chars=22):
    """Wrap into 1 or 2 balanced lines at natural punctuation or before quotes, never mid-word."""
    text = text.strip()
    if len(text) <= max_chars:
        return [text]
    punct = set('，。？！；、：')
    best = None
    for k in range(max(4, len(text) - max_chars), min(max_chars, len(text) - 3) + 1):
        is_p = text[k - 1] in punct
        is_quote_start = text[k] == '「'
        is_quote_end = text[k - 1] == '」'
        penalty = 0 if is_p else (1.5 if (is_quote_start or is_quote_end) else 12)
        score = penalty + abs(k - len(text) / 2.0) * 0.35
        if best is None or score < best[0]:
            best = (score, k)
    if best is not None:
        k = best[1]
        return [text[:k], text[k:]]
    return [text[:max_chars], text[max_chars:]]

def split_into_sub_cues(text, seg_audio, t_start):
    """Split a long spoken sentence (> 24 chars) into 2 sequential subtitle cues aligned to real internal pauses."""
    text = text.strip()
    dur = len(seg_audio) / SR
    if len(text) <= 24:
        return [(t_start, t_start + dur, wrap_subtitle_lines(text))]
    punct = set('。？！，；：')
    cands = [i + 1 for i, ch in enumerate(text[:-3]) if ch in punct and 6 <= i + 1 <= len(text) - 4]
    if not cands:
        return [(t_start, t_start + dur, wrap_subtitle_lines(text))]
    # Prefer sentence-ending punctuation (。？！) first, else comma closest to midpoint
    strong = [c for c in cands if text[c - 1] in '。？！']
    pool = strong if strong else cands
    split_idx = min(pool, key=lambda c: abs(c - len(text) * 0.5))
    part1, part2 = text[:split_idx].strip(), text[split_idx:].strip()
    # Find actual lowest-energy pause in audio near expected character ratio
    ratio = len(part1) / len(text)
    exp_s = int(ratio * len(seg_audio))
    win = int(0.45 * SR)
    lo = max(int(0.25 * SR), exp_s - win)
    hi = min(len(seg_audio) - int(0.25 * SR), exp_s + win)
    if hi > lo + int(0.06 * SR):
        # 50ms moving average energy
        step = int(0.02 * SR)
        best_pos = exp_s
        best_cost = 1e9
        for pos in range(lo, hi, step):
            e = float(np.mean(np.abs(seg_audio[pos - step:pos + step])))
            dist = abs(pos - exp_s) / SR * 0.004
            if e + dist < best_cost:
                best_cost = e + dist
                best_pos = pos
        t_mid = t_start + best_pos / SR
    else:
        t_mid = t_start + dur * ratio
    return [
        (t_start, t_mid, wrap_subtitle_lines(part1)),
        (t_mid, t_start + dur, wrap_subtitle_lines(part2)),
    ]

def format_srt_time(sec):
    ms = max(0, int(round(sec * 1000)))
    h = ms // 3600000
    m = (ms % 3600000) // 60000
    s = (ms % 60000) // 1000
    rem = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{rem:03d}"

def write_srt(cues, out_path):
    blocks = []
    for idx, (t0, t1, lines) in enumerate(cues, 1):
        blocks.append(f"{idx}\n{format_srt_time(t0)} --> {format_srt_time(t1)}\n" + "\n".join(lines))
    Path(out_path).write_text("\n\n".join(blocks) + "\n", encoding='utf-8')

def midi_to_hz(m):
    return 440.0 * (2.0 ** ((m - 69) / 12.0))

def synth_rhodes_note(freq, dur, vel=0.5):
    """Warm, glassy Rhodes electric piano voice with bell tine attack & smooth decay."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env_body = (1 - np.exp(-t / 0.008)) * np.exp(-t / max(0.7, dur * 0.55))
    env_tine = (1 - np.exp(-t / 0.002)) * np.exp(-t / 0.09)
    sig = (
        1.00 * np.sin(2 * math.pi * freq * t) * env_body
        + 0.24 * np.sin(2 * math.pi * 2 * freq * t) * env_body * np.exp(-t / 0.5)
        + 0.08 * np.sin(2 * math.pi * 3 * freq * t) * env_body * np.exp(-t / 0.28)
        + 0.06 * np.sin(2 * math.pi * 6.0 * freq * t) * env_tine
    )
    return sig * vel

def synth_marimba_pluck(freq, dur=0.55, vel=0.35):
    """Clean wooden marimba / kalimba pluck for gentle forward momentum."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env1 = (1 - np.exp(-t / 0.003)) * np.exp(-t / 0.14)
    env2 = (1 - np.exp(-t / 0.002)) * np.exp(-t / 0.045)
    sig = (
        1.0 * np.sin(2 * math.pi * freq * t) * env1
        + 0.28 * np.sin(2 * math.pi * 3.98 * freq * t) * env2
    )
    return sig * vel

def add_stereo_reverb(stereo, wet=0.22):
    """Lush, clean multi-tap stereo feedback-free room tail."""
    out = stereo.copy()
    taps = [
        (0.029, 0.22, 0.16), (0.047, 0.15, 0.21), (0.073, 0.14, 0.11),
        (0.113, 0.10, 0.13), (0.167, 0.08, 0.07), (0.233, 0.05, 0.06),
        (0.317, 0.035, 0.04), (0.421, 0.022, 0.025)
    ]
    rev = np.zeros_like(stereo)
    for delay_s, gl, gr in taps:
        d = int(delay_s * SR)
        if d < len(stereo):
            rev[d:, 0] += stereo[:-d, 0] * gl + stereo[:-d, 1] * (gl * 0.35)
            rev[d:, 1] += stereo[:-d, 1] * gr + stereo[:-d, 0] * (gr * 0.35)
    sos = signal.butter(2, 3400.0 / (SR / 2), btype='lowpass', output='sos')
    rev[:, 0] = signal.sosfilt(sos, rev[:, 0])
    rev[:, 1] = signal.sosfilt(sos, rev[:, 1])
    return out * (1.0 - wet * 0.3) + rev * wet

def synth_underscore(total_sec, bpm=92.0, seed=42):
    """
    Generate original, warm, bright, ultra-clean corporate-tech underscore in D major:
    Progression: Dmaj9 | Bm9 | Gmaj9 | A6sus4 (8 bars loop) with clean final Dmaj9 resolution & 2.2s decay.
    """
    rng = np.random.default_rng(seed)
    total_n = int(math.ceil(total_sec * SR))
    bgm = np.zeros((total_n, 2), dtype='float64')
    beat = 60.0 / bpm
    bar = beat * 4.0

    # Voicings (MIDI notes)
    chords = [
        ([50, 57, 61, 64, 66], [62, 66, 69, 73, 76]),  # Dmaj9
        ([47, 54, 57, 61, 62], [59, 62, 66, 69, 73]),  # Bm9
        ([43, 50, 54, 57, 59], [55, 59, 62, 66, 69]),  # Gmaj9
        ([45, 52, 57, 61, 64], [57, 61, 64, 66, 69]),  # A6add9
    ]
    # Leave last 2.4s purely for final resolving chord decay!
    music_end = max(bar, total_sec - 2.4)
    t_bar = 0.0
    bar_idx = 0
    while t_bar < music_end - 0.15:
        voicing, arp = chords[bar_idx % len(chords)]
        # 1. Warm Rhodes chord struck softly on beat 1 (slightly strummed 18ms apart)
        for ni, m in enumerate(voicing):
            t0 = t_bar + ni * 0.018
            if t0 >= music_end:
                break
            note = synth_rhodes_note(midi_to_hz(m), min(bar * 1.15, total_sec - t0), vel=0.13 if ni == 0 else 0.085)
            idx = int(t0 * SR)
            end = min(total_n, idx + len(note))
            pan = 0.42 + 0.16 * (ni / max(1, len(voicing) - 1))
            bgm[idx:end, 0] += note[:end - idx] * math.cos(pan * math.pi / 2)
            bgm[idx:end, 1] += note[:end - idx] * math.sin(pan * math.pi / 2)

        # 2. Soft harmonic anticipation on beat 3.5
        t_mid = t_bar + beat * 2.5
        if t_mid < music_end - 0.4:
            for ni, m in enumerate(voicing[2:4]):
                note = synth_rhodes_note(midi_to_hz(m), min(beat * 1.8, total_sec - t_mid), vel=0.055)
                idx = int(t_mid * SR)
                end = min(total_n, idx + len(note))
                bgm[idx:end, 0] += note[:end - idx] * 0.65
                bgm[idx:end, 1] += note[:end - idx] * 0.75

        # 3. Light wooden marimba arpeggio (airy, sparse, never busy)
        pattern = [(0.0, 0), (1.0, 2), (1.5, 3), (2.5, 1), (3.0, 4), (3.5, 2)]
        for b_off, ai in pattern:
            tp = t_bar + b_off * beat
            if tp >= music_end - 0.35:
                break
            m = arp[ai % len(arp)]
            vel = 0.055 + 0.015 * (0 if b_off in (0.0, 2.5) else 1)
            pl = synth_marimba_pluck(midi_to_hz(m), 0.55, vel=vel)
            idx = int(tp * SR)
            end = min(total_n, idx + len(pl))
            pan = 0.32 if (ai % 2 == 0) else 0.68
            bgm[idx:end, 0] += pl[:end - idx] * math.cos(pan * math.pi / 2)
            bgm[idx:end, 1] += pl[:end - idx] * math.sin(pan * math.pi / 2)

        t_bar += bar
        bar_idx += 1

    # Final resolving Dmaj9 chord at music_end - 0.25s with natural 2.4s decay!
    t_res = max(0.0, total_sec - 2.55)
    final_chord = [50, 57, 62, 66, 69, 73]
    for ni, m in enumerate(final_chord):
        t0 = t_res + ni * 0.032
        rem = total_sec - t0
        if rem <= 0.1:
            continue
        note = synth_rhodes_note(midi_to_hz(m), rem, vel=0.14 if ni == 0 else 0.09)
        idx = int(t0 * SR)
        end = min(total_n, idx + len(note))
        pan = 0.35 + 0.30 * (ni / max(1, len(final_chord) - 1))
        bgm[idx:end, 0] += note[:end - idx] * math.cos(pan * math.pi / 2)
        bgm[idx:end, 1] += note[:end - idx] * math.sin(pan * math.pi / 2)

    # Gentle warm pad underneath (pure sine/5th low-passed)
    t_all = np.arange(total_n) / SR
    pad_env = np.minimum(1.0, t_all / 1.0) * np.clip((total_sec - t_all) / 2.2, 0.0, 1.0) ** 1.6
    pad = (
        0.022 * np.sin(2 * math.pi * midi_to_hz(50) * t_all)
        + 0.015 * np.sin(2 * math.pi * midi_to_hz(57) * t_all)
        + 0.010 * np.sin(2 * math.pi * midi_to_hz(66) * t_all)
    ) * pad_env
    bgm[:, 0] += pad
    bgm[:, 1] += pad

    # Add clean room reverb
    bgm = add_stereo_reverb(bgm, wet=0.25)

    # Gentle lowpass at 5.5kHz & midrange vocal pocket dip (~1.4kHz) so voice cuts right through
    sos_lp = signal.butter(2, 5500.0 / (SR / 2), btype='lowpass', output='sos')
    for ch in range(2):
        bgm[:, ch] = signal.sosfiltfilt(sos_lp, bgm[:, ch])
    b_notch, a_notch = signal.iirpeak(1400.0 / (SR / 2), Q=1.1)
    # Subtract 35% of bandpass to create ~ -3.8 dB gentle vocal scoop
    for ch in range(2):
        mid = signal.filtfilt(b_notch, a_notch, bgm[:, ch])
        bgm[:, ch] -= 0.35 * mid

    # Final smooth 250ms fade-in and 450ms natural tail-to-zero
    fin = int(0.25 * SR)
    fout = int(0.55 * SR)
    bgm[:fin] *= np.linspace(0, 1, fin)[:, None]
    bgm[-fout:] *= (0.5 * (1 + np.cos(np.linspace(0, math.pi, fout))))[:, None]
    return bgm

def synth_sfx_event(kind):
    """Tactile, understated corporate-tech UI & diagram micro-SFX."""
    if kind == 'click':
        n = int(0.055 * SR)
        t = np.arange(n) / SR
        f = 920 * np.exp(-t / 0.012) + 260
        env = (1 - np.exp(-t / 0.0015)) * np.exp(-t / 0.014)
        return 0.24 * np.sin(2 * math.pi * np.cumsum(f) / SR) * env
    elif kind == 'pop':
        n = int(0.14 * SR)
        t = np.arange(n) / SR
        env = (1 - np.exp(-t / 0.003)) * np.exp(-t / 0.042)
        return 0.18 * (np.sin(2 * math.pi * 587.33 * t) + 0.35 * np.sin(2 * math.pi * 880.0 * t)) * env
    elif kind == 'warn':
        n = int(0.28 * SR)
        t = np.arange(n) / SR
        e1 = (1 - np.exp(-t / 0.004)) * np.exp(-t / 0.06)
        t2 = np.maximum(0, t - 0.10)
        e2 = (t >= 0.10) * (1 - np.exp(-t2 / 0.004)) * np.exp(-t2 / 0.08)
        return 0.20 * (np.sin(2 * math.pi * 493.88 * t) * e1 + np.sin(2 * math.pi * 392.0 * t2) * e2)
    elif kind == 'success':
        n = int(0.42 * SR)
        t = np.arange(n) / SR
        e1 = (1 - np.exp(-t / 0.003)) * np.exp(-t / 0.11)
        t2 = np.maximum(0, t - 0.085)
        e2 = (t >= 0.085) * (1 - np.exp(-t2 / 0.003)) * np.exp(-t2 / 0.16)
        return 0.18 * (np.sin(2 * math.pi * 587.33 * t) * e1 + np.sin(2 * math.pi * 880.0 * t2) * e2)
    elif kind == 'chime':
        n = int(0.65 * SR)
        t = np.arange(n) / SR
        env = (1 - np.exp(-t / 0.006)) * np.exp(-t / 0.22)
        return 0.15 * (
            np.sin(2 * math.pi * 587.33 * t)
            + 0.7 * np.sin(2 * math.pi * 739.99 * t)
            + 0.5 * np.sin(2 * math.pi * 1174.66 * t)
        ) * env
    return np.zeros(1)

def master_course_audio(vo_wav, lines, segment_starts, total_sec, sfx_cues, out_dir, srt_path, bpm=92.0, seed=42):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    segs = load_and_split_vo(vo_wav, len(lines))
    assert len(segment_starts) == len(segs)

    total_n = int(math.ceil(total_sec * SR))
    vo_mono = np.zeros(total_n, dtype='float64')
    speech_mask = np.zeros(total_n, dtype='float64')
    srt_cues = []
    placed_spans = []

    for idx, (seg, t0, text) in enumerate(zip(segs, segment_starts, lines)):
        s_idx = int(round(t0 * SR))
        e_idx = min(total_n, s_idx + len(seg))
        vo_mono[s_idx:e_idx] += seg[:e_idx - s_idx]
        # Mark speech window with 0.22s pre-roll and 0.40s post-hold so ducking bridges natural pauses smoothly
        m0 = max(0, s_idx - int(0.22 * SR))
        m1 = min(total_n, e_idx + int(0.40 * SR))
        speech_mask[m0:m1] = 1.0
        placed_spans.append((t0, t0 + (e_idx - s_idx) / SR))
        srt_cues.extend(split_into_sub_cues(text, seg[:e_idx - s_idx], t0))

    # Smooth sentence-level ducking envelope (zero pumping!)
    win_n = int(0.32 * SR)
    kernel = np.hanning(win_n)
    kernel /= kernel.sum()
    smooth_mask = np.convolve(speech_mask, kernel, mode='same')
    smooth_mask = np.clip(smooth_mask, 0.0, 1.0)

    # Synthesize & level BGM:
    # Active VO RMS is ~0.135 (-17.4 dBFS).
    # During speech we want BGM ~13.5 dB below VO -> RMS ~0.028 (-31 dBFS).
    # During open intro/outro/transitions we lift BGM by ~5.5 dB -> RMS ~0.053 (-25.5 dBFS).
    raw_bgm = synth_underscore(total_sec, bpm=bpm, seed=seed)
    bgm_rms = math.sqrt(float(np.mean(raw_bgm ** 2)) + 1e-12)
    base_bgm = raw_bgm * (0.055 / bgm_rms)
    duck_gain = 1.0 - 0.52 * smooth_mask  # -6.4 dB ducking relative to open level -> ~13.5 dB below VO!
    bgm_ducked = base_bgm * duck_gain[:, None]

    # Build SFX track
    sfx_stereo = np.zeros((total_n, 2), dtype='float64')
    for t_cue, kind in sfx_cues:
        ev = synth_sfx_event(kind)
        s_idx = int(round(t_cue * SR))
        e_idx = min(total_n, s_idx + len(ev))
        if s_idx >= 0 and e_idx > s_idx:
            sfx_stereo[s_idx:e_idx, 0] += ev[:e_idx - s_idx] * 0.42
            sfx_stereo[s_idx:e_idx, 1] += ev[:e_idx - s_idx] * 0.42

    vo_stereo = np.stack([vo_mono, vo_mono], axis=1)
    mix = vo_stereo + bgm_ducked + sfx_stereo

    # Gentle soft-knee true-peak safety limiter at -1.5 dBFS (0.84)
    peak = float(np.max(np.abs(mix)))
    if peak > 0.84:
        mix = mix * (0.84 / peak)

    sf.write(out_dir / 'vo.wav', vo_stereo, SR, subtype='PCM_24')
    sf.write(out_dir / 'bgm.wav', bgm_ducked, SR, subtype='PCM_24')
    sf.write(out_dir / 'sfx.wav', sfx_stereo, SR, subtype='PCM_24')
    sf.write(out_dir / 'mix.wav', mix, SR, subtype='PCM_24')
    write_srt(srt_cues, srt_path)

    # Measure VO vs BGM separation during speech
    active = speech_mask > 0.5
    vo_db = 20 * math.log10(math.sqrt(float(np.mean(vo_stereo[active] ** 2)) + 1e-12))
    bgm_db = 20 * math.log10(math.sqrt(float(np.mean(bgm_ducked[active] ** 2)) + 1e-12))
    return {
        'total_sec': round(total_sec, 2),
        'vo_speech_dbfs': round(vo_db, 2),
        'bgm_ducked_dbfs': round(bgm_db, 2),
        'vo_minus_bgm_db': round(vo_db - bgm_db, 2),
        'mix_peak_dbfs': round(20 * math.log10(float(np.max(np.abs(mix))) + 1e-12), 2),
        'srt_count': len(srt_cues),
        'placed_spans': [[round(a, 3), round(b, 3)] for a, b in placed_spans],
        'srt_cues': [[round(a, 3), round(b, 3), lines] for a, b, lines in srt_cues],
    }

if __name__ == '__main__':
    print('audio_engine module ready')
