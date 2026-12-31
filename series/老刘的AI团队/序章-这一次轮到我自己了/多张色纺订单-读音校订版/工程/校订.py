"""沿用首版剪辑与原文，替换旁白并重建烧录字幕。"""
import argparse
from array import array
from copy import deepcopy
import difflib
import json
import math
import re
from pathlib import Path

from 离线语音 import FIRST, WORK, TERMS, TERM_PATTERN, source
import 制作 as base
import 验片 as qa

AUDIO = WORK/"配音"
OUT = WORK/"成片"
QA = WORK/"验片"
FPS, RATE = base.FPS, base.RATE
NARRATION, READER, FOLEY, MIX = [AUDIO/(name+".wav") for name in base.STEMS]
FIXED_TEMPO = 1.14
ENGLISH_TAKES = {"AI":["AI"],"ERP":["ERP"],"Total Link":["Total-Link"],
                 "Total Link Suite":["brand-1"],"Orca":["Orca"]}
EXPECTED_ENGLISH = {"AI": {"ai"}, "ERP": {"erp"}, "Total-Link": {"totallink"},
                    "brand-1": {"totallinksweet","totallinksuite"}, "Orca": {"orca"}}
REPAIRS = {"21-03-0":2,"11-03-0":2,"21-03-4":2,"16-01-0":0,
           "10-01-2":2,"11-02-0":1,"05-02-2":1,"06-01-2":1}


def samples(seconds):
    return round(seconds * RATE)


def ramp(take, ms=6):
    edge = min(len(take)//3, samples(ms/1000))
    for i in range(edge):
        gain = i/edge
        take[i] = round(take[i]*gain)
        take[-i-1] = round(take[-i-1]*gain)
    return take


def envelope(audio, begin=0):
    step = RATE//100
    return [(begin+i, math.sqrt(sum(v*v for v in audio[i:i+step])/step))
            for i in range(0,len(audio)-step+1,step)]


def level(audio):
    active = [amp for _,amp in envelope(audio) if amp>180]
    rms = math.sqrt(sum(x*x for x in active)/max(1,len(active)))
    gain = min(2., (32768*10**(-21.2/20))/max(1.,rms), 20800/max(map(abs,audio)))
    return array("h",(round(x*gain) for x in audio))


def silence_trim(audio, rest=.023):
    measures = envelope(audio)
    top = max(amp for _,amp in measures)
    threshold=max(84,top*.024)
    kept = [i for i,amp in measures if amp>=threshold]
    if not kept:
        raise ValueError("合成片段无有效波形")
    return audio[max(0,kept[0]-samples(rest)):min(len(audio),kept[-1]+samples(.034))]


def compact(audio, gap=.24):
    """仅缩短超过阈值的低能区，完整保留相邻音节。"""
    rms = envelope(audio)
    floor = max(52, max(value for _,value in rms)*.016)
    min_len = samples(gap+.06)
    output = array("h")
    last = 0
    region = None
    for i,value in [*rms,(len(audio),float("inf"))]:
        if value<floor:
            if region is None:
                region=i
        elif region is not None:
            if i-region>min_len:
                retain = samples(gap)//2
                output.extend(audio[last:region+retain])
                last=i-retain
            region=None
    output.extend(audio[last:])
    return output


def term_bank():
    bank = AUDIO/"Serena试听"
    mixed = AUDIO/"术语接合"
    checks = {line["id"]:line["text"] for folder in (bank,mixed)
              for line in json.loads((folder/"识别.json").read_text())}
    result={}
    for key, acceptable in EXPECTED_ENGLISH.items():
        found = re.sub(r"[^a-z]","",checks[key].lower())
        if found not in acceptable:
            raise ValueError(f"英文音频未通过离线词级核对：{key} -> {checks[key]}")
        path = (mixed if key.startswith("brand") else bank)/(key+".wav")
        clip=silence_trim(base.pcm(path),rest=.033)
        # 英语逐字母候选的句点可能带来超长空白，收短间隔并保留三个音节。
        if key=="ERP":
            clip=compact(clip,.13)
        result[key]=level(clip)
    return result


def normalize(s):
    from pypinyin import lazy_pinyin
    parts = re.findall(r"[a-zA-Z0-9]+|[\u3400-\u9fff]",s)
    return [lazy_pinyin(x)[0] if len(x)==1 and not x.isascii() else x.lower() for x in parts]


def align_whole(part, log, wav, discarded):
    data = base.pcm(wav)
    found = []
    for sentence in log["segments"]:
        for word in sentence["words"]:
            split = normalize(word["word"])
            for i,token in enumerate(split):
                start,end = word["start"],word["end"]
                found.append((token, start+(end-start)*i/len(split),
                              start+(end-start)*(i+1)/len(split)))
    if not found:
        raise ValueError(f"S{part['section']:02d} 无离线对齐")
    original = [normalize(t["text"]) for t in part["takes"]]
    want = [token for group in original for token in group]
    recognition = [token for token,_,_ in found]
    matcher = difflib.SequenceMatcher(None,want,recognition,autojunk=False)
    indexed = {i+offset:j+offset for i,j,count in matcher.get_matching_blocks() for offset in range(count)}
    starts, ends, statuses = [],[],[]
    pos = 0
    ratio=matcher.ratio()
    for take, tokens in zip(part["takes"],original):
        valid = [indexed[i] for i in range(pos,pos+len(tokens)) if i in indexed]
        if not valid:
            midpoint = len(found)*pos/max(1,len(want))
            valid = [min(len(found)-1,int(midpoint))]
        starts.append(found[valid[0]][1])
        ends.append(found[valid[-1]][2])
        statuses.append(round(len(valid)/max(1,len(tokens)),3))
        pos+=len(tokens)
    breaks = [0]
    for left,right in zip(ends,starts[1:]):
        approx = (left+right)/2
        span = .135 if right-left<.21 else min(.21,(right-left)/2)
        lo,hi = max(breaks[-1]+samples(.1),samples(approx-span)),min(len(data),samples(approx+span))
        choices = envelope(data[lo:hi],lo) if hi>lo else []
        if not choices:
            raise ValueError(f"S{part['section']:02d} 语段识别时间错位")
        cut,_ = min(choices,key=lambda pair: pair[1]+110*abs(pair[0]/RATE-approx))
        breaks.append(cut)
    breaks.append(len(data))
    aligned=[]
    for i,(take,begin,end) in enumerate(zip(part["takes"],breaks,breaks[1:])):
        named = take["file"][:-4]
        origin = "Serena 整段"
        if named in discarded:
            split = base.pcm(AUDIO/"复配分句"/(named+".wav"))
            origin = "Serena 独立复配"
        elif TERM_PATTERN.search(take["text"]):
            aligned.append(None)
            continue
        else:
            split = data[begin:end]
        trimmed = compact(silence_trim(split), .19)
        aligned.append((trimmed,[],dict(source=origin, from_sample=begin, to_sample=end,
                                        alignment=statuses[i], section_alignment=round(ratio,3))))
    return aligned


def word_segments(text, stem, english_bank):
    merged=array("h")
    markers=[]
    for i,chunk in enumerate(TERM_PATTERN.split(text)):
        if i%2:
            term = chunk.replace("TotalLINK","Total Link")
            clips = ENGLISH_TAKES.get(term, [TERMS[chunk]])
            onset = len(merged)
            for j,key in enumerate(clips):
                if j:
                    merged.extend([0]*samples(.027))
                merged.extend(ramp(english_bank[key][:],7))
            markers.append((chunk,onset,len(merged)))
        elif chunk.strip(" ，。？！、；"):
            key=f"{stem}-{i}"
            if key in REPAIRS:
                input_path=AUDIO/"接合复配"/f"{key}-{REPAIRS[key]}.wav"
            else:
                input_path=AUDIO/"术语接合"/f"{key}.wav"
            data=level(compact(silence_trim(base.pcm(input_path)),.15))
            merged.extend(ramp(data,7))
    return merged,markers,dict(source="Serena 中英同预设接合")


def fit(take, speed, name):
    if abs(speed-1)<.018:
        return take
    root=AUDIO/"对齐中间件"
    root.mkdir(exist_ok=True)
    a,b=root/(name+"-input.wav"),root/(name+"-fit.wav")
    base.save_pcm(a,take)
    base.ff("-i",a,"-af",f"atempo={speed:.5f}","-c:a","pcm_s16le",b)
    out=base.pcm(b)
    # 滤镜可能少记末尾窗，保留原末字和温和归零。
    return out


def choose_speed(items, seconds, lead, gaps, tail):
    voices = sum(len(p[0])/RATE for p in items)
    target = seconds-lead-sum(gaps)-tail
    return min(FIXED_TEMPO,max(1.,voices/target)) if target>0 else FIXED_TEMPO


def pace(text, number):
    if number==14:
        return .18 if text.endswith("货。") else .36
    return .13 if text.endswith(("、","，")) else .29


def assemble(fallback):
    opening=source()
    full=deepcopy(opening)
    full["sections"],full["shots"],full["cues"] = [],[],[]
    voices=[]
    ledger=[]
    raw_checks = {part["id"]:part for part in json.loads((AUDIO/"整段候选/识别.json").read_text())}
    english = term_bank()
    motion=0
    for original in opening["sections"]:
        n=original["section"]
        old_begin,old_end=original["start"],original["end"]
        begin=old_begin+motion
        span=old_end-old_begin
        part=deepcopy(original)
        part["start"]=begin
        shots=[deepcopy(s) for s in opening["shots"] if s["section"]==n]
        old_cues=[deepcopy(c) for c in opening["cues"] if old_begin/FPS <= c["start"] < old_end/FPS]
        if n in base.READER | base.NONVOICE:
            for take in part["takes"]:
                take["start"]+=motion/FPS
                take["end"]+=motion/FPS
            for cue in old_cues:
                cue["start"]+=motion/FPS
                cue["end"]+=motion/FPS
            full["cues"].extend(old_cues)
            new_length=span
        else:
            whole=f"{n:02d}"
            items = align_whole(original,raw_checks[whole],AUDIO/"整段候选"/(whole+".wav"),fallback)
            for i,take in enumerate(original["takes"]):
                if items[i] is None:
                    items[i]=word_segments(take["text"],take["file"][:-4],english)
            lead=2.10 if n==1 else .36
            tail=.33
            gaps=[pace(x["text"],n) for x in original["takes"][:-1]]
            if n in (7,12):
                gaps=[max(.10,x-.045) for x in gaps]
            speed=choose_speed(items,span/FPS,lead,gaps,tail)
            offset=begin*RATE//FPS+samples(lead)
            faster=speed>=1.018
            if not faster:
                speed=1.
            for i,(take,replacement) in enumerate(zip(part["takes"],items)):
                clip,terms,meta=replacement
                warped = ramp(fit(level(clip),speed,take["file"][:-4]))
                voices.append((offset,warped))
                take.update(start=offset/RATE,end=(offset+len(warped))/RATE,tempo=speed,**meta)
                for word,lo,hi in terms:
                    ledger.append(dict(term=word,take=take["file"],start=(offset+lo*len(warped)/len(clip))/RATE,
                                       end=(offset+hi*len(warped)/len(clip))/RATE))
                gap=gaps[i] if i<len(gaps) else tail
                full["cues"].append(base.cue(take["start"],take["end"]+min(.19,gap*.75),take["text"]))
                offset+=len(warped)+samples(gap)
            final_hold=.10 if n in (1,2) else tail
            minimum_end=offset-samples(tail-final_hold)
            new_length=max(span,math.ceil((minimum_end/RATE-begin/FPS)*FPS))
            full["cues"][-1]["end"]=min(full["cues"][-1]["end"],(begin+new_length)/FPS)
            if n==14:
                shots[0]["beat"] = part["takes"][2]["start"]-begin/FPS
        if new_length!=span:
            part["duration_delta_frames"]=new_length-span
        for shot in shots:
            shot["start"] = begin+round((shot["start"]-old_begin)*new_length/span)
            shot["end"] = begin+round((shot["end"]-old_begin)*new_length/span)
        part["end"]=begin+new_length
        full["shots"].extend(shots)
        full["sections"].append(part)
        motion+=new_length-span
    full["frames"]=opening["frames"]+motion
    assert [(c["text"],c["burn"]) for c in full["cues"]] == [(c["text"],c["burn"]) for c in opening["cues"]]
    assert all(a["end"]<=b["start"] for a,b in zip(full["cues"],full["cues"][1:]))
    chars = [s["section"] for s in full["sections"] if s.get("duration_delta_frames")]
    print(f"画面 {full['frames']/FPS:.3f}s，延长段 {chars}，英语术语替换 {len(ledger)} 处",flush=True)
    return full,voices,ledger


def sound(timeline, voices):
    reference=source()
    length=timeline["frames"]*RATE//FPS
    track=array("h",[0])*length
    actor=array("h",[0])*length
    foley=array("h",[0])*length
    for i,wav in voices:
        track[i:i+len(wav)]=wav
    old_actor=base.pcm(FIRST/"work/配音/老刘原文临时代读.wav")
    old_foley=base.pcm(FIRST/"work/配音/环境拟音.wav")
    inherited=0
    for old,new in zip(reference["sections"],timeline["sections"]):
        left,right=old["start"]*RATE//FPS,old["end"]*RATE//FPS
        put=new["start"]*RATE//FPS
        width=right-left
        if old["section"] in base.READER:
            actor[put:put+width]=old_actor[left:right]
            inherited+=width
        if old["section"]!=14:
            foley[put:put+width]=old_foley[left:right]
    base.foley(timeline)
    reflow=base.pcm(FOLEY)
    operation=timeline["sections"][13]
    left,right=[operation[key]*RATE//FPS for key in ("start","end")]
    foley[left:right]=reflow[left:right]
    base.save_pcm(NARRATION,track)
    base.save_pcm(READER,actor)
    base.save_pcm(FOLEY,foley)
    stdin=[arg for path in (NARRATION,READER,FOLEY) for arg in ("-i",path)]
    dynamics=("[0:a][1:a][2:a]amix=inputs=3:normalize=0,highpass=f=48,"
              "acompressor=threshold=0.16:ratio=2:attack=12:release=110,pan=stereo|c0=c0|c1=c0")
    measure=base.call("ffmpeg","-hide_banner","-nostdin",*stdin,"-filter_complex",
                      dynamics+",loudnorm=I=-16:TP=-1.5:LRA=10:print_format=json",
                      "-f","null","-",capture_output=True,text=True)
    measured,_=json.JSONDecoder().raw_decode(measure.stderr[measure.stderr.rfind("{"):])
    gain=min(-16-float(measured["input_i"]),-1.65-float(measured["input_tp"]))
    base.ff(*stdin,"-filter_complex",dynamics+f",volume={gain:.2f}dB","-ar",RATE,"-c:a","pcm_s24le",MIX)
    print(f"保留首版男声干轨 {inherited/RATE:.3f}s（含该三段原留白）",flush=True)


def configure():
    for directory in (OUT,QA,AUDIO):
        directory.mkdir(parents=True,exist_ok=True)
    base.WORK,base.OUT,base.AUDIO=WORK,OUT,AUDIO
    base.ASSETS=FIRST/"work/素材"
    qa.AUDIO,qa.OUT,qa.QA=AUDIO,OUT,QA


def review_audio_headroom():
    """审片视频复用已压制的图像，从无损混音重编码 AAC，留出真峰余量。"""
    review=OUT/(base.FILM+"·审片.mp4")
    target=OUT/"review-headroom.partial.mp4"
    base.ff("-i",review,"-i",MIX,"-map","0:v:0","-map","1:a:0","-c:v","copy",
            "-af","volume=-0.85dB","-c:a","aac","-b:a","96k","-movflags","+faststart",target)
    if target.stat().st_size>=43_000_000:
        raise ValueError("审片版超出 43 MB")
    target.replace(review)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=("draft","timeline","master","review","verify"))
    parser.add_argument("--fallback-list",type=Path)
    args=parser.parse_args()
    configure()
    spec=AUDIO/"时间轴.json"
    if args.step in ("draft","timeline"):
        fallback=set(args.fallback_list.read_text().split()) if args.fallback_list else {
            "02-01","02-02","02-03"}
        timeline,track,terms=assemble(fallback)
        base.dump(spec,timeline)
        base.dump(QA/"术语时码.json",terms)
        base.write_srt(timeline)
        if args.step=="timeline":
            sound(timeline,track)
    elif args.step=="master":
        base.master(spec)
    elif args.step=="review":
        base.review(json.loads(spec.read_text()))
        review_audio_headroom()
    else:
        qa.main()

if __name__=="__main__":
    main()
