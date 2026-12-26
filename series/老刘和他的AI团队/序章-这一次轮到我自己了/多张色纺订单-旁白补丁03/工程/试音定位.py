"""本机生成极短补配候选，检查目标字词与供体的波形位置。"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
REV=ROOT.parent/"多张色纺订单-读音校订版"
WORK=ROOT/"work"
AUDIO=WORK/"配音"
QA=WORK/"验片"
UPSTREAM=REV/"work/配音"
sys.path.insert(0,str(REV/"工程"))
from 离线语音 import engine, recognition
from 制作 import RATE

TARGET="有了新技术能不能换个做法。"
STYLE="平实的普通话纪录片说话。请像和同事讨论手头工作一样说话，语速匀速适中，情绪克制。技术、能不能、做法照普通话自然的字调说，句尾收住。"


def synthesize(model,name,text,seed):
    import mlx.core as mx
    import numpy as np
    mx.random.seed(seed)
    results=list(model.generate(text=text, voice="serena", lang_code="chinese", instruct=STYLE,
                                temperature=.48,top_k=26,top_p=.90,repetition_penalty=1.06,max_tokens=245))
    raw=np.concatenate([np.asarray(r.audio).reshape(-1) for r in results]).astype("<f4")
    path=AUDIO/(name+".wav")
    subprocess.run(["ffmpeg","-v","error","-nostdin","-y","-f","f32le","-ar",str(results[0].sample_rate),
                    "-ac","1","-i","pipe:0","-ar",str(RATE),"-c:a","pcm_s16le",path],
                   input=raw.tobytes(),check=True)
    return path


def excerpt(track,start,end,path):
    subprocess.run(["ffmpeg","-v","error","-nostdin","-y","-ss",str(start),"-i",track,
                    "-t",str(end-start),"-vn","-ac","1","-ar",str(RATE),"-c:a","pcm_s16le",path],
                   check=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model",type=Path,required=True)
    parser.add_argument("--asr",type=Path,required=True)
    args=parser.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
    from mlx_audio.stt.utils import load_model
    AUDIO.mkdir(parents=True,exist_ok=True)
    QA.mkdir(parents=True,exist_ok=True)
    asr=load_model(str(args.asr.resolve()))
    tts=engine(args.model.resolve())
    candidates=[(f"整句-{i}",TARGET,seed) for i,seed in enumerate((971,974,979,985,993,996),1)]
    candidates.extend([(f"带前文-{i}","手上这件事，有了新技术能不能换个做法。",seed)
                       for i,seed in enumerate((1007,1033,1037),1)])
    alignment={}
    for name,text,seed in candidates:
        wav=synthesize(tts,name,text,seed)
        result=recognition(asr,wav,"zh",True)
        alignment[name]=result
        print(name,result["text"],flush=True)
    timeline=json.loads((UPSTREAM/"时间轴.json").read_text())
    selected={"02-02","05-01","08-02","09-01","11-03","20-01","22-01"}
    for scene in timeline["sections"]:
        for take in scene["takes"]:
            name=Path(take["file"]).stem
            if name not in selected:
                continue
            local=AUDIO/(f"原轨-{name}.wav")
            excerpt(UPSTREAM/"纪录片旁白.wav",take["start"],take["end"]+.13,local)
            language="en" if name=="11-03" else "zh"
            result=recognition(asr,local,language,True)
            alignment[name]={"offset":take["start"],**result}
            print(name,result["text"],flush=True)
    (QA/"本地候选与字词对齐.json").write_text(json.dumps(alignment,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
