"""对输出音轨做本机术语听辨代理与波形核对，收集可供人工复听的片段。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from 离线语音 import WORK, FIRST, recognition, source
from 制作 import FPS, RATE, pcm

WORDS = {
    "AI":{"ai"}, "ERP":{"erp"}, "TotalLINK":{"totallink"}, "Orca":{"orca"},
    "TotalLINK Suite":{"totallinksuite","totallinksweet"},
}
AUDIO = WORK/"配音"
QA = WORK/"验片"

def path_window(track,start,end,path):
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-nostdin","-y",
                    "-ss",f"{start:.5f}","-i",track,"-t",f"{end-start:.5f}",
                    "-vn","-ac","1","-ar",str(RATE),"-c:a","pcm_s16le",path],check=True)

def check_protected(timeline):
    old = source()
    edges = lambda cut: (cut["start"],cut["end"],cut["kind"],cut["section"])
    assert old["frames"]==timeline["frames"]
    assert [edges(s) for s in old["shots"]]==[edges(s) for s in timeline["shots"]]
    for name in ("老刘原文临时代读","环境拟音"):
        a=pcm(FIRST/"work/配音"/(name+".wav"))
        b=pcm(AUDIO/(name+".wav"))
        for before,after in zip(old["sections"],timeline["sections"]):
            if before["section"] not in (3,17,19,23):
                continue
            left,right = before["start"]*RATE//FPS,before["end"]*RATE//FPS
            put=after["start"]*RATE//FPS
            assert after["end"]-after["start"]==before["end"]-before["start"]
            assert a[left:right]==b[put:put+right-left], (before["section"],name)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asr",required=True,type=Path)
    parser.add_argument("--track",required=True,type=Path)
    parser.add_argument("--label",default="交付")
    parser.add_argument("--sample-phrases",action="store_true")
    args=parser.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
    from mlx_audio.stt.utils import load_model
    model=load_model(str(args.asr.resolve()))
    timeline=json.loads((AUDIO/"时间轴.json").read_text())
    check_protected(timeline)
    ledger=json.loads((QA/"术语时码.json").read_text())
    assert len(ledger)==sum(len(re.findall(r"TotalLINK Suite|TotalLINK|AI|ERP|Orca",t["text"]))
                             for s in timeline["sections"] if s["section"] not in (3,19,23)
                             for t in s["takes"])
    results=[]
    for index,item in enumerate(ledger,1):
        path=QA/f"{args.label}-术语-{index:02d}.wav"
        path_window(args.track,max(0,item["start"]-.020),item["end"]+.020,path)
        decoded=recognition(model,path,"english")["text"]
        key=re.sub(r"[^a-z]","",decoded.lower())
        wave=pcm(path)
        assert max(map(abs,wave))>300 and max(map(abs,wave))<32767
        results.append(dict(**item, recognition=decoded, match=key in WORDS[item["term"]],
                            peak=max(map(abs,wave)), seconds=len(wave)/RATE,
                            sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        print(item["term"],f'{item["start"]:.3f}',decoded,flush=True)
    (QA/(args.label+"-术语核查.json")).write_text(json.dumps(results,ensure_ascii=False,indent=2))
    if args.sample_phrases:
        choices = {1,2,5,6,10,11,12,14,16,18,21}
        checks=[]
        with tempfile.TemporaryDirectory(dir=QA) as directory:
            for section in timeline["sections"]:
                if section["section"] not in choices:
                    continue
                path=Path(directory)/"speech.wav"
                path_window(args.track,section["start"]/FPS,section["end"]/FPS,path)
                result=recognition(model,path,"zh")
                checks.append(dict(section=section["section"],recognition=result["text"]))
                print(f"S{section['section']:02d}",result["text"],flush=True)
        (QA/(args.label+"-普通话抽检.json")).write_text(json.dumps(checks,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
