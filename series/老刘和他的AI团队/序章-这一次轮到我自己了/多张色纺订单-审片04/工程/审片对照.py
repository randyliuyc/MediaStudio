"""逐条定位、验片对照和本地音轨复核。"""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np

from 稿件 import NEW

ROOT = Path(__file__).resolve().parents[1]
FIRST = ROOT.parent/"多张色纺订单-完整私密样片"
REV = ROOT.parent/"多张色纺订单-读音校订版"
THIRD = ROOT.parent/"多张色纺订单-旁白补丁03"
WORK = ROOT/"work"
AUDIO, OUT, QA = (WORK / item for item in ("配音","成片","验片"))
NAME = "这一次，轮到我自己了·序章"
REVIEW = OUT / (NAME+"·审片04.mp4")
MASTER = OUT / (NAME+"·04·母版.mp4")
SOURCE = REV/"work/成片/这一次，轮到我自己了·审片.mp4"
FPS = 30
sys.path.insert(0,str(FIRST/"工程"))
from 制作 import srt_time

# 原批次数、原编号、原片时间、新片指向及逐条验证。
CASES = [
    (1,3,4,("all",1),"明亮现代工位、防护纺机、台车与色纱贯穿", "全片抽帧与新旧对照"),
    (1,1,20,("voice","02-02"),"改用新的信息技术帮助企业改善管理，前后补足提问主语","核新配音及字幕"),
    (1,2,29,("voice","03-02"),"Uncle Fu 补配怎样帮助企业提升管理并做好自己的工作","核男声、保留开头和落句"),
    (1,4,46,("voice","05-01"),"与 AI 团队一起工作，接记录初衷","识别中英及完整句"),
    (1,5,54,("shot","team"),"交任务说明、看前端草图、后端接口、运维复核","看完整流转及协作角标"),
    (1,6,138,("voice","10-01"),"以 TotalLINK 老产品的先找痛点引入色纺","核英文保留样本及字幕"),
    (1,7,142,("voice","10-02"),"原句引出色纺企业生产排产","核配音、标题与棉条切点"),
    (1,8,145,("shots",("preflight","dispatch-roving")),"同色先核配方批次工艺，四单至粗纱、三路细纱，丙丁外箱标签分","查拌棉、梳棉、并条、粗纱四个镜内阶段及各单来源"),
    (2,1,157,("voice","11-01"),"过去有许多场景应用，新技术使其有条件做得更好","核新句和相邻旧话的连续性"),
    (2,2,165,("voices",("11-02","11-03")),"TotalLINK Suite 品牌名及更完善、更丰富的套件","验证既有英语词组、中文及产品图"),
    (2,3,169,("voice","11-05"),"全新技术、全新方案，解决企业管理问题","核新句、逐单追问、定位和待验标注"),
    (2,4,247,("voice","16-00"),"加“发现这个问题之后”，接原盘点旁白","核句首和相邻停顿"),
    (2,5,260,("shots",("worksite","handoff")),"工地宽景转图纸交接和推车等候，返回开发工位","查安全着装、交接动作及断声"),
    (2,6,310,("shots",("review-wide","review-detail")),"白天会议与蓝箱订单复核，屏面对照原选择、改动与待验问题；全片改亮","对照复盘镜头、全片抽帧、示意角标"),
    (2,7,357,("voice","23-01"),"很幸运、也非常激动，接洪流中的一滴水","核男声明确与字幕一致，删去荣幸"),
    (2,8,375,("voice","23-09"),"把会详细展开提前作叙事承接，原致谢保留在片尾","核较早的交代与男声致谢，两者各有字幕"),
]


def execute(*args):
    return subprocess.check_output(args)


def frame_image(movie, when):
    from PIL import Image
    png = execute("ffmpeg","-v","error","-ss",str(when),"-i",movie,"-frames:v","1",
                  "-an","-vf","scale=640:360","-f","image2pipe","-vcodec","mjpeg","-")
    with Image.open(BytesIO(png)) as im:
        return im.copy()


def times(timeline, reference):
    kind,key = reference
    if kind == "all":
        return 0., timeline["frames"]/FPS
    if kind.startswith("voice"):
        voices = {t["file"][:-4]:t for s in timeline["sections"] for t in s["takes"]}
        keys = key if kind == "voices" else (key,key)
        return voices[keys[0]]["start"], voices[keys[1]]["end"]
    lookup = {}
    for shot in timeline["shots"]:
        lookup.setdefault(shot["kind"],shot)
    keys = key if kind == "shots" else (key,key)
    return lookup[keys[0]]["start"]/FPS, lookup[keys[1]]["end"]/FPS


def stamp(sec):
    return srt_time(sec)[3:].replace(",", ".")


def images(timeline):
    from PIL import Image, ImageDraw, ImageFont, ImageStat
    font = ImageFont.truetype("/System/Library/Fonts/STHeiti Medium.ttc",23)
    rows = ["# 审片 04 · 16 条逐项对照", "",
            "原片为老刘标注的读音校订版。时码以实际成片帧或声音入出点为准，独立 SRT 播放时可关以免重复显示烧录字幕。", "",
            "| 批次/编号 | 原片 | 04 | 修改 | 核对方法 |","| --- | --- | --- | --- | --- |"]
    points = []
    for batch,number,old,reference,change,method in CASES:
        start,end = times(timeline,reference)
        places = f"{stamp(start)}–{stamp(end)}"
        if (batch,number) == (2,8):
            a,b = times(timeline,("voice","22-05"))
            places = f"{stamp(a)}–{stamp(b)}、{places}"
        rows.append(f"| {batch:02d}/{number} | {old//60:02d}:{old%60:02d} | {places} | {change} | {method} |")
        new = (start+end)/2
        if reference[0] == "all":
            new = 4
        points.append((f"{batch:02d}/{number}",old,new))
    a,b = times(timeline,("voices",("23-04","23-08")))
    rows.extend(("", "## 片尾补充", "",
                 f"{stamp(a)}–{stamp(b)}　Serena 从车间排产讲到带队，见证 AI 进化和企业管理变革，再把问题问给自己。"
                 "前接老刘的洪流比喻，后留一拍回到男声致谢。第一集标题和外箱标签问题在男声结束后独立出现。"))
    rows.extend(("", "对照拼帧 " + " · ".join(f"[第 {n} 页](批注对照-{n:02d}.jpg)" for n in range(1,5)),
                 "", "镜内动作、转场和留白 [关键细节](关键细节.jpg)"))
    (QA/"16条批注对照.md").write_text("\n".join(rows)+"\n")
    values = []
    for i in range(0,len(points),4):
        page = Image.new("RGB",(1292,4*403),(229,239,242))
        draw = ImageDraw.Draw(page)
        for idx,(label,old,new) in enumerate(points[i:i+4]):
            y = idx*403
            ref, dest = frame_image(SOURCE,old), frame_image(REVIEW,new)
            for x,img,when,name in ((4,ref,old,"原片"),(648,dest,new,"审片 04")):
                page.paste(img,(x,y+32))
                draw.text((x+10,y+2),f"{label}　{name}　{stamp(when)}",font=font,fill=(23,53,66))
            values.append((label,round(ImageStat.Stat(ref.convert("L")).mean[0],2),
                           round(ImageStat.Stat(dest.convert("L")).mean[0],2)))
        page.save(QA/f"批注对照-{i//4+1:02d}.jpg",quality=92)
    print("对照亮度",values)
    all_shots = []
    title_font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc",16)
    for index in range(0,len(timeline["shots"]),12):
        group = timeline["shots"][index:index+12]
        page = Image.new("RGB",(1296,4*271),(232,242,244))
        draw = ImageDraw.Draw(page)
        for k, shot in enumerate(group):
            midpoint = (shot["start"]+shot["end"])/(2*FPS)
            preview = frame_image(REVIEW,midpoint)
            preview.thumbnail((426,240))
            x,y = (k%3)*432,(k//3)*271
            page.paste(preview,(x+3,y+3))
            draw.text((x+11,y+247),f"{index+k+1:02d} | {stamp(midpoint)} | {shot['kind']}",
                      font=title_font,fill=(25,45,58))
            all_shots.append({"shot":index+k+1, "at":midpoint,
                              "mean_luma":round(ImageStat.Stat(preview.convert("L")).mean[0],2)})
        page.save(QA/f"逐镜-{index//12+1:02d}.jpg",quality=87)
    (QA/"抽帧明度.json").write_text(json.dumps({"比较":values,"逐镜":all_shots},ensure_ascii=False,indent=2))
    detail_frames(timeline,font)


def detail_frames(timeline,font):
    from PIL import Image, ImageDraw
    shots = {(s["section"],s["kind"]):s for s in timeline["shots"]}
    wanted = (
        (5,"team",.12,"任务说明"),(5,"team",.32,"前端草图"),
        (5,"team",.61,"后端接口"),(5,"team",.83,"运维复核"),
        (10,"preflight",.19,"拌棉"),(10,"preflight",.43,"梳棉"),
        (10,"preflight",.65,"并条"),(10,"preflight",.89,"粗纱"),
        (10,"dispatch-roving",.69,"不同支数分三路"),(16,"handoff",.73,"工地交接"),
        (17,"record",.15,"停工记录入点"),(17,"record",.86,"停工记录末段"),
        (20,"decisions",.33,"原选择与改动"),(20,"review-detail",.55,"手部及外箱标签核对"),
        (23,"outro-team",.48,"片尾见证 · 带队"),(23,"outro-pause",.66,"片尾回到工位"),
        (24,"end-title",.48,"第一集标题"),(24,"end-question",.63,"外箱标签问题"),
    )
    page = Image.new("RGB",(1300,((len(wanted)+1)//2)*400),(229,239,242))
    draw = ImageDraw.Draw(page)
    for i,(section,kind,prop,label) in enumerate(wanted):
        s = shots[(section,kind)]
        seconds = (s["start"]+prop*(s["end"]-s["start"]))/FPS
        x,y = i%2*650,i//2*400
        page.paste(frame_image(REVIEW,seconds),(x+5,y+33))
        draw.text((x+12,y+3),f"{stamp(seconds)}　{label}",font=font,fill=(25,43,57))
    page.save(QA/"关键细节.jpg",quality=91)


def audio(timeline, model_location, source):
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    sys.path.insert(0,str(REV/"工程"))
    from mlx_audio.stt.utils import load_model
    from 离线语音 import recognition
    asr = load_model(str(model_location.resolve()))
    report = {}
    label = "审片" if source == REVIEW else "母版"
    for part in timeline["sections"]:
        for take in part["takes"]:
            key = take["file"][:-4]
            if key not in NEW:
                continue
            left,right = take["start"],take["end"]
            clip = QA/f"{label}-AAC-{key}.wav"
            subprocess.run(["ffmpeg","-v","error","-y","-ss",str(left-.07),"-i",source,
                            "-t",str(right-left+.17),"-vn","-c:a","pcm_s16le",clip],check=True)
            report[key] = {"target":take["text"],"start":left,"end":right,
                           **recognition(asr,clip,"zh",True)}
            print(key,report[key]["text"],flush=True)
    report["本次拼接的既有英语词组"] = brands(timeline,asr,source,label)
    (QA/f"{label}新句离线识别.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))


def brands(timeline,asr,source,label):
    from 离线语音 import recognition
    donor = dry(THIRD/"work/配音/纪录片旁白.wav")
    new_track = dry(AUDIO/"纪录片旁白.wav")
    verified = json.loads((REV/"work/验片/术语时码.json").read_text())
    original = {row["term"]:row for row in verified}
    take_by_id = {take["file"][:-4]:take for part in timeline["sections"] for take in part["takes"]}
    result = {}
    occurrences = (("AI","05-01"),("TotalLINK","10-01"),("TotalLINK Suite","11-02"),
                   ("AI","23-06"),("AI","23-07"))
    for term,key in occurrences:
        existing = original[term]
        a,b = (round(existing[x]*48000) for x in ("start","end"))
        clip = donor[a:b]
        take = take_by_id[key]
        first,last = (round(take[x]*48000) for x in ("start","end"))
        search = new_track[first:last]
        width = 4096
        center = len(clip)//2
        wanted = clip[center:center+width:8].astype(np.float64)
        matches = []
        for phase in range(8):
            candidate = search[phase::8].astype(np.float64)
            energy = np.sqrt(np.maximum(1,np.convolve(candidate**2,np.ones(len(wanted)),mode="valid")))
            score = np.correlate(candidate,wanted,mode="valid")/energy
            peak = int(np.argmax(score))
            matches.append((score[peak],peak*8+phase))
        _,offset = max(matches)
        window = search[offset:offset+width:8]
        assert np.corrcoef(window,wanted)[0,1] > .999, term
        start = (first+offset-center)/48000
        stop = start+(b-a)/48000
        name = f"{term}-{key}" if key.startswith("23-") else term
        destination = QA/f"{label}-词组-{name}.wav"
        subprocess.run(["ffmpeg","-v","error","-y","-ss",str(start),"-i",source,
                        "-t",str(stop-start),"-vn","-c:a","pcm_s16le",destination],check=True)
        detected = recognition(asr,destination,"en")
        result[name] = {"start":start,"end":stop,"identified":detected["text"]}
        print(name, f"{start:.3f}–{stop:.3f}", detected["text"],flush=True)
    return result


def cues(timeline):
    entries = (OUT/(NAME+"·04.srt")).read_text().strip().split("\n\n")
    assert len(entries) == len(timeline["cues"])
    last = 0
    for index,(block, expected) in enumerate(zip(entries,timeline["cues"]),1):
        assert block.splitlines() == [str(index),f"{srt_time(expected['start'])} --> {srt_time(expected['end'])}",
                                      *expected["text"]]
        assert last <= expected["start"] < expected["end"] <= timeline["frames"]/FPS
        last = expected["end"]
    new_by_key = {t["file"][:-4]:t for part in timeline["sections"] for t in part["takes"]}
    for key,text in NEW.items():
        take = new_by_key[key]
        caption = next(c for c in timeline["cues"] if c["start"] == take["start"])
        assert "".join(caption["text"]) == take["text"] == text and caption["burn"]
    old = json.loads((THIRD/"work/配音/时间轴.json").read_text())
    record_a,record_b = old["sections"][16],timeline["sections"][16]
    assert record_a["lines"] == record_b["lines"]
    def record(t):
        return next(s for s in t["shots"] if s["kind"] == "record")["inscription"]
    assert record(old) == record(timeline)
    assert record_b["end"]-record_b["start"] == record_a["end"]-record_a["start"]
    assert new_by_key["23-04"]["start"] >= new_by_key["23-02"]["end"]+.90
    assert new_by_key["23-09"]["start"] >= new_by_key["23-08"]["end"]+.90
    assert timeline["sections"][23]["start"]/FPS > new_by_key["23-09"]["end"]+.80
    print("SRT、短句逐字对应、停工留白与片尾时序一致")


def dry(path):
    with wave.open(str(path),"rb") as sound:
        assert (sound.getnchannels(),sound.getsampwidth(),sound.getframerate()) == (1,2,48000)
        return np.frombuffer(sound.readframes(sound.getnframes()),dtype="<i2")


def protected_sound(timeline):
    from 稿件 import REUSE
    prior = json.loads((THIRD/"work/配音/时间轴.json").read_text())
    preserved = {"旁白":0, "代读":0}
    for category, name, earlier, allowed in (
        ("旁白","纪录片旁白.wav",THIRD,(3,19,23)),
        ("代读","老刘原文临时代读.wav",REV,tuple(n for n in range(1,25) if n not in (3,19,23))),
    ):
        old = dry(earlier/"work/配音"/name)
        new = dry(AUDIO/name)
        for original, revised in zip(prior["sections"],timeline["sections"]):
            if revised["section"] in allowed:
                continue
            by_key = {t["file"][:-4]:t for t in original["takes"]}
            for take in revised["takes"]:
                key = take["file"][:-4]
                if key in NEW:
                    continue
                source = by_key[REUSE.get(key,key)]
                a,b = (round(source[x]*48000) for x in ("start","end"))
                first = round(take["start"]*48000)
                assert np.array_equal(old[a:b],new[first:first+b-a]), key
                preserved[category] += 1
    (QA/"沿用干声核对.json").write_text(json.dumps(preserved,ensure_ascii=False,indent=2))
    print("原干声逐样本相同", preserved)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("task",choices=("images","audio","subtitles","protected"))
    cli.add_argument("--asr",type=Path)
    cli.add_argument("--master",action="store_true")
    args = cli.parse_args()
    timeline = json.loads((AUDIO/"时间轴.json").read_text())
    if args.task == "audio":
        audio(timeline,args.asr,MASTER if args.master else REVIEW)
    else:
        {"images":images,"subtitles":cues,"protected":protected_sound}[args.task](timeline)
