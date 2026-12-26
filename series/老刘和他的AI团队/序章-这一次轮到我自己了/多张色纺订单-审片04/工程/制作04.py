"""从 03 干声和新短句重新编排 24 段，制作母版和审片。"""
import argparse
from array import array
import json
import math
from pathlib import Path
import re
import subprocess
import sys

import numpy as np

from 稿件 import NEW, OPTIONS, ORDER, OUTRO_NARRATOR, REUSE, SCENES, TERMS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIRST = ROOT.parent / "多张色纺订单-完整私密样片"
THIRD = ROOT.parent / "多张色纺订单-旁白补丁03"
REV = ROOT.parent / "多张色纺订单-读音校订版"
WORK = ROOT / "work"
AUDIO, QA, OUT = (WORK / name for name in ("配音", "验片", "成片"))
ASSETS = WORK / "图像"
PILOTS = AUDIO / "试音"
PLAN = ROOT.parents[1] / "系列策划"
sys.path.insert(0, str(FIRST / "工程"))
import 制作 as base
from 制作 import FPS, RATE, cue, dump, ff, pcm, save_pcm
from 验片 import check_render

FPM = RATE // FPS
ACTOR = {3, 19, 23}
ORIGINAL = THIRD / "work/配音"
NAME = "这一次，轮到我自己了·序章"
REVISED = PLAN / "序章-这一次轮到我自己了-审片04成片分镜.md"
TERM_RE = re.compile("(" + "|".join(map(re.escape, TERMS)) + ")")
SHOT_PLANS = {
    2: (("notebook", "start"), ("why", "02-02"), ("desk", "02-03")),
    3: (("desk-night", "start"), ("denim-detail", "03-02"), ("yarn-hands:2", "03-03")),
    5: (("old-office:0", "start"), ("team", "05-02")),
    10: (("mill-wide", "start"), ("fibers", "10-02"), ("preflight", "10-03"), ("dispatch-roving", "10-04")),
    11: (("roving", "start"), ("product", "11-02"), ("plan", "11-05"), ("trace", "11-04")),
    16: (("keyboard", "start"), ("tools", "16-02"), ("worksite", "16-03"), ("handoff", "16-04"),
         ("desk-night", "16-05")),
    20: (("review-wide", "start"), ("decisions", "20-02"), ("review-detail", "20-05")),
    22: (("desk", "start"), ("yarn-hands:0", "22-02"), ("mill-lit", "22-05")),
    23: (("mill-wide", "start"), ("yarn-hands:1", "23-02"),
         ("outro-orders", "23-04"), ("outro-plan", "23-05"),
         ("outro-team", "23-06"), ("outro-desk", "23-07"),
         ("outro-pause", "23-08"), ("yarn-hands:2", "23-09")),
}


def count(time):
    return round(time * RATE)


def wav(path):
    return np.asarray(pcm(path), dtype=np.int16)


def taper(data, edge=.008):
    values = data.astype(np.float64)
    n = min(count(edge), len(values) // 2)
    weight = np.sin(np.linspace(0, math.pi/2, n))**2
    values[:n] *= weight
    values[-n:] *= weight[::-1]
    return values


def trim(data):
    blocks = len(data) // 480
    samples = data[:blocks*480].reshape(-1, 480).astype(np.float64)
    power = np.sqrt(np.mean(samples**2, axis=1))
    active = np.flatnonzero(power >= max(40, power.max()*.009))
    assert len(active)
    return data[max(0, active[0]*480-count(.045)):min(len(data), (active[-1]+1)*480+count(.065))]


def retime(values, pace):
    if pace == 1:
        return values
    proc = subprocess.run(["ffmpeg", "-v", "error", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "-",
                           "-af", f"atempo={pace}", "-f", "s16le", "-"],
                          input=values.astype("<i2").tobytes(), stdout=subprocess.PIPE, check=True)
    return np.frombuffer(proc.stdout, dtype="<i2")


def new_line(key, text, old_dry, bank):
    variant = OPTIONS.get(key, key)
    split = TERM_RE.split(text)
    if len(split) == 1:
        signal = trim(wav(PILOTS / (variant + ".wav")))
    else:
        units = []
        for i, word in enumerate(split):
            if i % 2:
                start, end = bank[word]
                unit = old_dry[count(start):count(end)]
            elif word.strip(" ，。"):
                stem = OPTIONS.get(f"{key}-分{i}", f"{key}-分{i}")
                voice = wav(PILOTS / (stem + ".wav"))
                if key == "23-06" and i == 2:
                    # 整句小样的 AI 已由既有术语声源替换，保留后面的“的进化”。
                    voice = voice[count(1.796):]
                unit = trim(voice)
            else:
                continue
            if units:
                units.append(np.zeros(count(.040), dtype=np.int16))
            units.append(np.rint(taper(unit)).astype(np.int16))
        signal = np.concatenate(units)
    words = base.width(text)
    pace = min(1., max(.88, (len(signal)/RATE)*5.4/max(5., words)))
    if key == "02-01":
        pace = .96
    signal = retime(signal, pace)
    final = taper(signal)
    threshold = max(75, .015*np.max(np.abs(final)))
    body = final[np.abs(final) >= threshold]
    level = np.sqrt(np.mean(body**2))
    typical = 2780 if key[:2] in ("03", "23") and key not in OUTRO_NARRATOR else 3200
    gain = min(1.42, 28600/max(1, np.max(np.abs(final))), max(.67, typical / level))
    if len(split) > 1:
        gain = 1.
    final = np.rint(final * gain).astype(np.int16)
    metadata = {"take": variant, "tempo": pace, "gain": gain, "take_samples": len(final)}
    if key in ("02-01","23-06"):
        # 补配候选替换后，保留已经核过的下一句入点和画面切点。
        window = {"02-01":330622,"23-06":279936}[key]
        assert len(final) <= window
        final = np.pad(final, (0,window-len(final)))
    return final, metadata


def relocate(obj, delta):
    return {**obj, **{key: obj[key]+delta for key in ("start", "end")}}


def caption(time, end, text):
    return cue(time, end+.11, text)


def motion(part, source, old_shots):
    no = part["section"]
    if no not in SHOT_PLANS:
        shift = part["start"] - source["start"]
        return [relocate(s, shift) for s in old_shots]
    moments = {r["file"][:-4]: max(part["start"], round(r["start"]*FPS)-2) for r in part["takes"]}
    moments["start"] = part["start"]
    if no == 5:
        lead = part["takes"][0]
        moments["05-02"] = round((lead["start"]+.67*(lead["end"]-lead["start"]))*FPS)
    phases = SHOT_PLANS[no]
    planned = [(moments[location], name) for name, location in phases]
    return [dict(start=start, end=end, kind=name, section=no)
            for (start, name), end in zip(planned, [point for point, _ in planned[1:]]+[part["end"]])]


def assemble():
    original = json.loads((ORIGINAL / "时间轴.json").read_text())
    old_voice = wav(ORIGINAL / "纪录片旁白.wav")
    old_actor = wav(REV / "work/配音/老刘原文临时代读.wav")
    verified = json.loads((REV / "work/验片/术语时码.json").read_text())
    bank = {row["term"]:(row["start"], row["end"]) for row in verified}
    frame = 0
    sections, shots, captions, placements, audit = [], [], [], [], {}
    for section in original["sections"]:
        n = section["section"]
        entries = {Path(x["file"]).stem:x for x in section["takes"]}
        keys = ORDER.get(n, entries)
        offset = frame-section["start"]
        old_shots = [s for s in original["shots"] if s["section"] == n]
        source_track = old_actor if n in ACTOR else old_voice
        if not any(key in NEW for key in keys):
            end = section["end"] + offset
            a,b = section["start"]*FPM, section["end"]*FPM
            placements.append((n in ACTOR, frame*FPM, source_track[a:b]))
            takes = [relocate(t, offset/FPS) for t in entries.values()]
            captions.extend(relocate(c, offset/FPS) for c in original["cues"]
                            if section["start"]/FPS <= c["start"] < section["end"]/FPS)
            part = dict(**section)
            part.update(start=frame, end=end, takes=takes)
        else:
            lead = next(iter(entries.values()))["start"] - section["start"]/FPS
            cursor = frame*FPM + count(lead)
            takes = []
            for key in keys:
                prior = entries.get(REUSE.get(key,key))
                actor_voice = n in ACTOR and key not in OUTRO_NARRATOR
                if key in NEW:
                    text = NEW[key]
                    data, detail = new_line(key, text, old_voice, bank)
                    source = ("Uncle Fu" if actor_voice else "Serena") + " 本机补配"
                else:
                    text = prior["text"]
                    a,b = count(prior["start"]), count(prior["end"])
                    data, detail = source_track[a:b], {"source_window": [prior["start"], prior["end"]]}
                    source = "03 同一干声"
                start, finish = cursor / RATE, (cursor+len(data))/RATE
                placements.append((actor_voice, cursor, data))
                takes.append(dict(file=key+".wav", text=text, source=source, start=start, end=finish,
                                  speaker="老刘讲述 · 临时代读" if actor_voice else "纪录片旁白"))
                captions.append(caption(start, finish, text))
                audit[key] = {**takes[-1], **detail}
                hold = (.54 if actor_voice else .27) if not text.endswith("，") else .17
                hold = {"23-02":1.00, "23-08":.97}.get(key,hold)
                cursor += len(data) + count(hold)
            tail = .76 if n == 23 else .37
            end = math.ceil((cursor+count(tail))/FPM)
            part = dict(section=n, role=section["role"], start=frame, end=end, takes=takes,
                        lines=[t["text"] for t in takes])
            if n == 23:
                part["role"] = "老刘讲述原文 · 结尾 / 纪录片旁白"
        shots.extend(motion(part, section, old_shots))
        sections.append(part)
        frame = end
    assert len(sections) == 24
    assert all(a["end"] == b["start"] and a["end"] > a["start"] for a,b in zip(shots,shots[1:]))
    assert all(a["end"] <= b["start"]+1e-8 for a,b in zip(captions,captions[1:]))
    timeline = dict(fps=FPS,frames=frame,sections=sections,shots=shots,cues=captions)
    dump(AUDIO/"时间轴.json", timeline)
    dump(QA/"配音来源及时码.json", audit)
    actor, voice = (np.zeros(frame*FPM, dtype=np.int16) for _ in range(2))
    for actor_voice, offset, data in placements:
        target = actor if actor_voice else voice
        target[offset:offset+len(data)] = data
    for signal, name in ((voice, base.STEMS[0]), (actor, base.STEMS[1])):
        save_pcm(AUDIO/(name+".wav"),array("h", signal.tobytes()))
    base.foley(timeline)
    mix()
    base.write_srt(timeline)
    storyboard(timeline)
    print(f"{frame/FPS:.3f}s，{len(shots)} 镜，{len(captions)} 条字幕")
    return timeline


def mix():
    inputs = [arg for name in base.STEMS[:3] for arg in ("-i", AUDIO/(name+".wav"))]
    chain = ("[0:a][1:a][2:a]amix=inputs=3:normalize=0,highpass=f=48,"
             "acompressor=threshold=0.16:ratio=2:attack=12:release=110,pan=stereo|c0=c0|c1=c0")
    report = base.call("ffmpeg", "-hide_banner", "-nostdin", *inputs, "-filter_complex",
                       chain+",loudnorm=I=-16:TP=-1.5:LRA=10:print_format=json",
                       "-f", "null", "-", capture_output=True, text=True)
    measured, _ = json.JSONDecoder().raw_decode(report.stderr[report.stderr.rfind("{"):])
    gain = min(-16-float(measured["input_i"]), -1.65-float(measured["input_tp"]))
    ff(*inputs,"-filter_complex",chain+f",volume={gain:.2f}dB","-ar",RATE,"-c:a","pcm_s24le",
       AUDIO/(base.STEMS[3]+".wav"))


def stamp(sec):
    return base.srt_time(sec)[3:].replace(",", ".")


def storyboard(timeline):
    rows = ["# 《这一次，轮到我自己了》序章 · 审片 04 成片分镜", "",
            "24 段。老刘的第一人称采用 Uncle Fu 临时代读，纪录片旁白和解说为 Serena。AI 画面、示意及待验证处在片中标注。", ""]
    for part in timeline["sections"]:
        n = part["section"]
        rows.extend((f"**{stamp(part['start']/FPS)} — {stamp(part['end']/FPS)} ｜{part['role']}**",
                     "", f"*{SCENES[n]}*", ""))
        if n == 23:
            role = None
            for take in part["takes"]:
                if take["speaker"] != role:
                    role = take["speaker"]
                    rows.extend((f"**{stamp(take['start'])} ｜{role}**",""))
                rows.extend(("> "+take["text"],""))
        else:
            rows.extend(line for text in part["lines"] for line in ("> "+text, ""))
        rows.extend(("---", ""))
    REVISED.write_text("\n".join(rows))


def review(timeline):
    rate = round(40_200_000*8/(timeline["frames"]/FPS)/1000)-96
    original = OUT/(base.FILM+"·母版.mp4")
    mix_path = AUDIO/(base.STEMS[3]+".wav")
    target = OUT/(NAME+"·审片04.mp4")
    temp = OUT/"review.partial.mp4"
    common = ("-vf","scale=1280:720:flags=lanczos","-c:v","libx264","-preset","fast","-threads",6,
              "-b:v",f"{rate}k","-pix_fmt","yuv420p","-passlogfile",WORK/"review-pass")
    ff("-i",original,*common,"-pass",1,"-an","-f","null","/dev/null")
    ff("-i",original,"-i",mix_path,"-map","0:v","-map","1:a",*common,"-pass",2,
       "-af","volume=-0.85dB","-c:a","aac","-b:a","96k","-movflags","+faststart",temp)
    assert temp.stat().st_size < 43_000_000
    temp.replace(target)


def remux_audio():
    """画面已核过时，重新封装两版同一画面与最终混音。"""
    mix_path = AUDIO/(base.STEMS[3]+".wav")
    for path, bitrate, filters in (
        (OUT/(base.FILM+"·母版.mp4"),"192k",()),
        (OUT/(NAME+"·审片04.mp4"),"96k",("-af","volume=-0.85dB")),
    ):
        staged = path.with_suffix(".remux.mp4")
        codec_tag = base.call("ffprobe","-v","error","-select_streams","v:0","-show_entries",
                              "stream=codec_tag_string","-of","csv=p=0",path,capture_output=True,text=True).stdout.strip()
        ff("-i",path,"-i",mix_path,"-map","0:v","-map","1:a","-c:v","copy","-tag:v",codec_tag,
           *filters,"-c:a","aac","-b:a",bitrate,"-movflags","+faststart",staged)
        if filters:
            assert staged.stat().st_size < 43_000_000
        staged.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=("timeline","master","review","remux","verify"))
    task = parser.parse_args().step
    base.WORK,base.OUT,base.AUDIO,base.ASSETS,base.V1 = WORK,OUT,AUDIO,ASSETS,ASSETS
    base.HERE,base.FILM = WORK,NAME+"·04"
    if task == "timeline":
        assemble()
    elif task == "master":
        from 组合画面 import assemble_swift
        assemble_swift(WORK/"画面.swift")
        base.master(AUDIO/"时间轴.json")
    elif task == "remux":
        remux_audio()
    else:
        timeline = json.loads((AUDIO/"时间轴.json").read_text())
        if task == "review":
            review(timeline)
        else:
            info = {
                "母版":check_render(OUT/(base.FILM+"·母版.mp4"),(1920,1080),timeline),
                "审片":check_render(OUT/(NAME+"·审片04.mp4"),(1280,720),timeline),
                "镜头":len(timeline["shots"]), "字幕":len(timeline["cues"]),
            }
            assert info["审片"]["bytes"] < 43_000_000
            dump(QA/"技术核对.json",info)
            print(json.dumps(info,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
