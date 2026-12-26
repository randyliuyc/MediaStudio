"""本机版序章。所有声音、渲染输出和实时时间轴写入 work。"""
import argparse
from array import array
import json
import math
from pathlib import Path
import random
import re
import subprocess
import tempfile
import wave

HERE = Path(__file__).resolve().parent
VERSION = HERE.parent
SOURCE = VERSION.parent.parent / "系列策划" / "序章-这一次轮到我自己了-产品定位与时代见证增补试读稿-多张色纺订单修订版.md"
V1 = VERSION.parent / "V1" / "素材"
WORK = VERSION / "work"
ASSETS = WORK / "素材"
AUDIO = WORK / "配音"
OUT = WORK / "成片"
TAKES = AUDIO / "分句原声"
FPS = 30
RATE = 48000
FILM = "这一次，轮到我自己了"
TTS = {"narrator": ("Tingting (中文（中国大陆）)", 188),
       "reader": ("Reed (中文（中国大陆）)", 173)}
NONVOICE = {4, 17, 24}
READER = {3, 19, 23}
LEAD = {1: 2.10, 3: 0.48, 19: 0.66, 23: 0.52}
TAIL = {1: 0.45, 3: 0.80, 19: 0.65, 23: 2.05}
PRONUNCIATION = {
    "TotalLINK Suite": "Total Link Suite",
    "TotalLINK": "Total Link",
    "Orca": "Orca",
    "Vibe Coding": "Vibe Coding",
    "AI": "A I",
    "ERP": "E R P",
}
# 前者指本地生成的双画幅接触表，后者指 V1 目录中的旧素材。
CUTS = [
    [(0, "blue-tote:0"), (.25, "blue-tote:1"), (.47, "blue-tote:2"), (.71, "keyboard")],
    [(0, "notebook"), (.43, "route"), (.81, "notebook")],
    [(0, "desk-night"), (.64, "keyboard")],
    [(0, "title")],
    [(0, "old-office:0"), (.36, "team"), (.78, "desk-night")],
    [(0, "spindles"), (.28, "mill-wide"), (.59, "old-mill:1"), (.81, "mill-lit")],
    [(0, "mill-wide"), (.35, "yarn-hands:1"), (.78, "desk-night")],
    [(0, "notebook"), (.27, "check"), (.84, "blue-tote:2")],
    [(0, "keyboard"), (.22, "desk"), (.48, "orders")],
    [(0, "old-mill:2"), (.32, "preflight"), (.66, "dispatch-roving")],
    [(0, "desk"), (.25, "plan"), (.48, "product"), (.79, "trace")],
    [(0, "domains")],
    [(0, "blue-tote:2"), (.38, "warehouse"), (.70, "blue-tote:3")],
    [(0, "receipt")],
    [(0, "documents"), (.32, "copies"), (.71, "rules")],
    [(0, "keyboard"), (.31, "tools"), (.65, "worksite"), (.87, "desk-night")],
    [(0, "record")],
    [(0, "review"), (.76, "check")],
    [(0, "route"), (.34, "notebook"), (.72, "desk-night")],
    [(0, "check"), (.28, "decisions"), (.74, "desk")],
    [(0, "orders"), (.29, "dispatch-roving"), (.57, "trace"), (.77, "orca")],
    [(0, "desk"), (.29, "yarn-hands:0"), (.62, "mill-wide"), (.83, "mill-lit")],
    [(0, "dusk"), (.25, "mill-lit"), (.57, "yarn-hands:1"), (.75, "yarn-hands:2")],
    [(0, "end-title"), (.27, "end-question")],
]
STEMS = ["纪录片旁白", "老刘原文临时代读", "环境拟音", "混音"]


def call(*args, **kwargs):
    return subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def ff(*args, **kwargs):
    return call("ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args, **kwargs)


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def width(text):
    return sum(.55 if char.isascii() else 1 for char in text)


def sentences(paragraph):
    for sentence in re.findall(r"[^。？！]+[。？！]?", paragraph):
        sentence = sentence.strip()
        if width(sentence) <= 29:
            yield sentence
            continue
        parts = re.findall(r"[^，、；：]+[，、；：]?", sentence)
        line = ""
        for part in parts:
            if line and width(line + part) > 27:
                yield line.strip()
                line = ""
            line += part
        if line.strip():
            yield line.strip()


def read_script():
    text = SOURCE.read_text()
    sections = re.findall(
        r"^\*\*(\d\d):(\d\d) — (\d\d):(\d\d) ｜(.+?)\*\*\n(.*?)(?=^---|\Z)",
        text, re.MULTILINE | re.DOTALL,
    )
    if len(sections) != 24:
        raise ValueError(f"指定台本须有 24 段，读到 {len(sections)} 段")
    result = []
    previous = 0
    for number, (sm, ss, em, es, role, body) in enumerate(sections, 1):
        start, end = int(sm) * 60 + int(ss), int(em) * 60 + int(es)
        assert start == previous and end > start
        previous = end
        quotes = re.findall(r"^> (.+)$", body, re.MULTILINE)
        assert quotes
        lines = quotes if number in NONVOICE else [line for quote in quotes for line in sentences(quote)]
        stripped = lambda value: re.sub(r"\s+", "", value)
        assert stripped("".join(lines)) == stripped("".join(quotes))
        result.append(dict(number=number, planned_start=start, planned_end=end,
                           planned=end-start, role=role, lines=lines,
                           record_labels=re.findall(r"“([^”]+)”", body)[:2] if number == 17 else []))
    return result


def pcm(path):
    with wave.open(str(path), "rb") as source:
        assert (source.getnchannels(), source.getsampwidth(), source.getframerate()) == (1, 2, RATE), path
        data = array("h")
        data.frombytes(source.readframes(source.getnframes()))
        return data


def save_pcm(path, data):
    with wave.open(str(path), "wb") as target:
        target.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        target.writeframes(data.tobytes())


def trimmed(data):
    window = RATE // 100
    useful = [index for index in range(0, len(data), window)
              if max(map(abs, data[index:index + window]), default=0) > 150]
    if not useful:
        raise RuntimeError("音频为空，请检查本机语音服务是否允许写文件。")
    lo = max(0, useful[0] - 3 * window)
    hi = min(len(data), useful[-1] + 7 * window)
    take = data[lo:hi]
    peak = max(map(abs, take))
    gain = min(2.2, 20300 / peak)
    return array("h", (round(value * gain) for value in take))


def synthesize(job):
    stem, role, text = job
    path = TAKES / (stem + ".wav")
    voice, rate = TTS[role]
    spoken = re.sub(r"TotalLINK Suite|TotalLINK|Vibe Coding|Orca|ERP|AI",
                    lambda match: PRONUNCIATION[match[0]], text)
    # 分句在逗号处切分时保留停顿由时间轴控制。
    if spoken.endswith(("，", "、", "：", "；")):
        spoken = spoken[:-1] + "。"
    with tempfile.TemporaryDirectory(dir=AUDIO) as tmp:
        caf = Path(tmp) / "take.caf"
        converted = Path(tmp) / "pcm.wav"
        for attempt in range(3):
            caf.unlink(missing_ok=True)
            call("say", "-v", voice, "-r", rate, "-o", caf, spoken)
            ff("-i", caf, "-ar", RATE, "-ac", 1, "-c:a", "pcm_s16le", converted)
            try:
                clip = trimmed(pcm(converted))
            except RuntimeError:
                if attempt == 2:
                    raise RuntimeError(f"本机合成没有返回声音：{stem}（{role}）") from None
            else:
                save_pcm(path, clip)
                break


def requested_takes(sections):
    return [(f"{part['number']:02d}-{index:02d}",
             "reader" if part["number"] in READER else "narrator", text)
            for part in sections if part["number"] not in NONVOICE
            for index, text in enumerate(part["lines"], 1)]


def pause_after(number, text, index):
    if number == 14:
        return .12 if index in (0, 2) else .52
    if number == 19 and text.endswith("流程。"):
        return .67
    if number == 3 and text.endswith("做好？"):
        return .55
    if number == 23 and text.endswith("荣幸。"):
        return .79
    if number == 11 and text.endswith("没做透。"):
        return .55
    if text.endswith(("，", "、", "：")):
        return .10
    return .30 if text.endswith(("。", "？", "！")) else .16


def seconds_frame(seconds):
    return round(seconds * FPS)


def timed_take(path, data, tempo):
    if abs(tempo - 1) < .015:
        return data
    target = AUDIO / "变速缓存" / path.name
    target.parent.mkdir(exist_ok=True)
    ff("-i", path, "-af", f"atempo={tempo:.5f}", "-c:a", "pcm_s16le", target)
    return pcm(target)


def cue(start, end, text, burn=True):
    if width(text) > 33:
        cuts = [match.end() for match in re.finditer(r"[，、；：]", text)]
        middle = min(cuts, key=lambda pos: abs(width(text[:pos]) - width(text[pos:]))) if cuts else len(text) // 2
        lines = [text[:middle].strip(), text[middle:].strip()]
    else:
        lines = [text]
    return dict(start=start, end=end, text=lines, burn=burn)


def assemble(sections, take_dir, reader_dir=None):
    shots, captions, spans, takes = [], [], [], []
    frame = 0
    for part in sections:
        number = part["number"]
        lead, tail = LEAD.get(number, .36), TAIL.get(number, .52)
        planned = part["planned"]
        section_takes = []
        if number in NONVOICE:
            duration = planned + (1.8 if number == 17 else 0)
        else:
            source = reader_dir if reader_dir and number in READER else take_dir
            paths = [source / f"{number:02d}-{index:02d}.wav" for index in range(1, len(part["lines"]) + 1)]
            data = list(map(pcm, paths))
            gaps = [pause_after(number, line, index) for index, line in enumerate(part["lines"][:-1])]
            inner = sum(len(chunk) for chunk in data) / RATE
            available = planned - lead - tail - sum(gaps)
            minimum_tempo = .82 if number in READER else .86
            tempo = min(1.13, max(minimum_tempo, inner / available))
            if number == 14:
                tempo = min(1.18, max(.97, inner / available))
            offset = frame * RATE // FPS + round(lead * RATE)
            for index, (path, chunk, line) in enumerate(zip(paths, data, part["lines"])):
                chunk = timed_take(path, chunk, tempo)
                begin = offset
                offset += len(chunk)
                gap = gaps[index] if index < len(gaps) else tail
                start = begin / RATE
                end = offset / RATE
                captions.append(cue(start, end + min(.26, gap * .85), line))
                section_takes.append(dict(file=path.name, source=str(path.parent), start=start,
                                          end=end, text=line, tempo=tempo))
                takes.append((number in READER, begin, chunk))
                offset += round(RATE * gap)
            elapsed = offset / RATE - frame / FPS
            duration = max(elapsed, planned - (.0 if number == 14 else .55))
        end_frame = frame + seconds_frame(duration)
        if number == 4:
            captions.append(dict(start=(frame + 17) / FPS, end=(end_frame - 10) / FPS,
                                 text=part["lines"], burn=False))
        elif number == 17:
            captions.append(dict(start=(frame + 6) / FPS, end=(end_frame - 2) / FPS, burn=False,
                                 text=[*part["record_labels"], *part["lines"]]))
        elif number == 24:
            captions.extend([cue((frame+10)/FPS, (frame+98)/FPS, part["lines"][0], False),
                             cue((frame+99)/FPS, (end_frame-33)/FPS, part["lines"][1], False)])
        starts = [(frame + round((end_frame - frame) * ratio), kind) for ratio, kind in CUTS[number - 1]]
        for index, (start, kind) in enumerate(starts):
            end = starts[index + 1][0] if index + 1 < len(starts) else end_frame
            detail = dict(start=start, end=end, kind=kind, section=number)
            if number == 14:
                detail["beat"] = section_takes[2]["start"] - start / FPS
            if number in NONVOICE:
                detail["inscription"] = part["record_labels"] + part["lines"]
            shots.append(detail)
        spans.append(dict(start=frame, end=end_frame, section=number, role=part["role"],
                          lines=part["lines"], takes=section_takes))
        frame = end_frame
    assert all(a["end"] <= b["start"] for a, b in zip(captions, captions[1:]))
    assert all(a["end"] == b["start"] for a, b in zip(shots, shots[1:]))
    assert all(0 <= item["start"] < item["end"] <= frame / FPS for item in captions)
    return dict(fps=FPS, frames=frame, cues=captions, shots=shots, sections=spans), takes


def bed_at(section):
    # 摇摆微弱的低频机械声，保留谈话空间。时间用局部镜头节奏。
    return {1:.84, 2:.33, 3:.14, 4:.32, 5:.11, 6:.80, 7:.68, 8:.20, 9:.20,
            10:.49, 11:.15, 12:.04, 13:.47, 14:.11, 15:.06, 16:.12, 17:0.,
            18:.08, 19:.07, 20:.16, 21:.35, 22:.67, 23:.43, 24:.25}[section]


def foley(timeline):
    sr = 12000
    count = timeline["frames"] * sr // FPS
    signal = array("h", [0]) * count
    rng = random.Random(42)
    for span in timeline["sections"]:
        section = span["section"]
        amount = bed_at(section)
        if section == 17:
            continue
        start, end = [span[key] * sr // FPS for key in ("start", "end")]
        stage = min(sr // 3, (end - start) // 2)
        phase = math.tau / sr
        previous = 0.
        for i in range(start, end):
            previous = .78 * previous + .22 * rng.uniform(-1, 1)
            fade = min(1., (i - start) / stage, (end - i) / stage)
            if section in (22, 24):
                fade *= 1 - .75 * (i-start) / (end-start)
            motor = 105 * math.sin(phase * 86 * i) + 55 * math.sin(phase * 143 * i)
            signal[i] = round(amount * fade * (motor + previous * 335))
    effects = {
        "blue-tote:0": [(0.23, .8, "wheel"), (1.29, .44, "wheel")],
        "blue-tote:1": [(.08, .41, "wheel")], "blue-tote:2": [(.32, .68, "box")],
        "keyboard": [(0.3, .29, "key"), (.53, .36, "key"), (.74, .28, "key"), (1.02, .32, "key")],
        "route": [(.34, .35, "paper")], "check": [(1.16, .32, "paper")],
        "orders": [(.22, .40, "paper"), (.83, .25, "paper"), (1.43, .25, "paper")],
        "preflight": [(.42, .27, "paper")], "plan": [(.40, .24, "paper")],
        "domains": [(8.4, .32, "paper")], "blue-tote:3": [(.22, .46, "box")],
        "yarn-hands:0": [(.24, .48, "paper")], "end-question": [(.40, .25, "paper")],
    }
    for shot in timeline["shots"]:
        events = effects.get(shot["kind"], [])
        if shot["kind"] == "receipt":
            events = [(max(0., shot["beat"] - .38), .44, "box"),
                      ((shot["end"]-shot["start"])/FPS-.64, .41, "box")]
        if shot["section"] == 16:
            if shot["kind"] in ("tools", "worksite", "desk-night"):
                length = (shot["end"]-shot["start"])/FPS
                lag = .18 if shot["kind"] == "desk-night" else .25
                events = [(when / 100, .42, "key") for when in range(26, int((length-.20)*100), round(lag*100))]
        for start, level, kind in events:
            start = round((shot["start"]/FPS + start) * sr)
            duration, tone = {"key": (.07, 430), "paper": (.36, 250), "box": (.24, 116),
                              "wheel": (.55, 85)}[kind]
            body = min(round(duration * sr), shot["end"] * sr // FPS - start)
            noise = 0.
            for offset in range(body):
                position = offset / (duration * sr)
                noise = .47 * noise + .53 * rng.uniform(-1, 1)
                env = min(1., 25 * position) * (1-position)**2
                rattle = math.sin(math.tau * tone * offset / sr) * (0.55 if kind == "paper" else 1.0)
                impact = 1900 * level * env * (.62 * rattle + noise)
                signal[start+offset] += round(impact)
    with tempfile.TemporaryDirectory(dir=AUDIO) as tmp:
        raw = Path(tmp) / "bed.pcm"
        raw.write_bytes(signal.tobytes())
        ff("-f", "s16le", "-ar", sr, "-ac", 1, "-i", raw, "-ar", RATE, AUDIO / (STEMS[2] + ".wav"))


def mix(timeline, takes):
    frames = timeline["frames"] * RATE // FPS
    narration = array("h", [0]) * frames
    reader = array("h", [0]) * frames
    for in_reader, start, data in takes:
        track = reader if in_reader else narration
        track[start:start+len(data)] = data
    save_pcm(AUDIO / (STEMS[0] + ".wav"), narration)
    save_pcm(AUDIO / (STEMS[1] + ".wav"), reader)
    foley(timeline)
    args = [item for stem in STEMS[:3] for item in ("-i", AUDIO / (stem + ".wav"))]
    # 双声道分发，温和压缩，目标约 -16 LUFS。
    dynamics = ("[0:a][1:a][2:a]amix=inputs=3:normalize=0,"
                "highpass=f=48,acompressor=threshold=0.16:ratio=2:attack=12:release=110,"
                "pan=stereo|c0=c0|c1=c0")
    stats = call("ffmpeg", "-hide_banner", "-nostdin", *args, "-filter_complex",
                 dynamics + ",loudnorm=I=-16:TP=-1.5:LRA=10:print_format=json",
                 "-f", "null", "-", capture_output=True, text=True)
    measures, _ = json.JSONDecoder().raw_decode(stats.stderr[stats.stderr.rfind("{"):])
    delta = min(-16 - float(measures["input_i"]), -1.65 - float(measures["input_tp"]))
    ff(*args, "-filter_complex", dynamics + f",volume={delta:.2f}dB",
       "-ar", RATE, "-c:a", "pcm_s24le", AUDIO / (STEMS[3] + ".wav"))


def srt_time(seconds):
    ms = round(seconds * 1000)
    return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}"


def write_srt(timeline):
    parts = [f"{index}\n{srt_time(item['start'])} --> {srt_time(item['end'])}\n" +
             "\n".join(item["text"]) for index, item in enumerate(timeline["cues"], 1)]
    (OUT / (FILM + ".srt")).write_text("\n\n".join(parts) + "\n")


def master(timeline_path):
    executable = WORK / "renderer"
    call("swiftc", "-O", "-module-cache-path", WORK / "swift-cache", HERE / "画面.swift", "-o", executable)
    path = OUT / (FILM + "·母版.mp4")
    temp = OUT / "master.partial.mp4"
    producer = subprocess.Popen([executable, timeline_path, ASSETS, V1], stdout=subprocess.PIPE)
    try:
        ff("-f", "rawvideo", "-pixel_format", "bgra", "-video_size", "1920x1080", "-framerate", FPS,
           "-thread_queue_size", 8, "-i", "pipe:0", "-i", AUDIO / (STEMS[3] + ".wav"),
           "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv,setsar=1",
           "-c:v", "libx264", "-preset", "veryfast", "-threads", 6, "-crf", 16,
           "-maxrate", "9500k", "-bufsize", "17000k", "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", temp, stdin=producer.stdout)
    finally:
        producer.stdout.close()
        status = producer.wait()
    if status:
        raise RuntimeError(f"画面渲染失败 (exit {status})")
    temp.replace(path)


def review(timeline):
    source = OUT / (FILM + "·母版.mp4")
    path = OUT / (FILM + "·审片.mp4")
    temp = OUT / "review.partial.mp4"
    passlog = WORK / "review-pass"
    # 以十进制上限留出将近 2.8 MB 的容器和码率偏差余量。
    video_rate = round(40_200_000 * 8 / (timeline["frames"] / FPS) / 1000) - 96
    common = ("-vf", "scale=1280:720:flags=lanczos", "-c:v", "libx264",
              "-preset", "fast", "-threads", 6, "-b:v", f"{video_rate}k", "-pix_fmt", "yuv420p",
              "-passlogfile", passlog)
    ff("-i", source, *common, "-pass", 1, "-an", "-f", "null", "/dev/null")
    ff("-i", source, *common, "-pass", 2, "-c:a", "aac", "-b:a", "96k",
       "-movflags", "+faststart", temp)
    if temp.stat().st_size >= 43_000_000:
        raise RuntimeError("审片版超出 43 MB")
    temp.replace(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step", choices=("takes", "timeline", "master", "review", "all"))
    cli.add_argument("--take-dir", type=Path, default=TAKES)
    cli.add_argument("--reader-dir", type=Path, help="三段原文的替换分句目录")
    options = cli.parse_args()
    for directory in (ASSETS, AUDIO, OUT, TAKES):
        directory.mkdir(parents=True, exist_ok=True)
    sections = read_script()
    timeline_path = AUDIO / "时间轴.json"
    if options.step in ("takes", "all"):
        jobs = requested_takes(sections)
        for job in jobs:
            synthesize(job)
        print(f"{len(jobs)} 条原声写入 {TAKES}", flush=True)
    if options.step in ("timeline", "all"):
        timeline, takes = assemble(sections, options.take_dir, options.reader_dir)
        dump(timeline_path, timeline)
        write_srt(timeline)
        mix(timeline, takes)
        print(f"{len(timeline['shots'])} 镜 · {len(timeline['cues'])} 字幕 · {timeline['frames']/FPS:.3f} 秒", flush=True)
    if options.step in ("master", "all"):
        master(timeline_path)
    if options.step in ("review", "all"):
        review(json.loads(timeline_path.read_text()))


if __name__ == "__main__":
    main()
