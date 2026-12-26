"""离线 Qwen3-TTS 试听、旁白生成与本机 Whisper 转录。"""
import argparse
import json
import os
from pathlib import Path
import re
import sys

VERSION = Path(__file__).resolve().parents[1]
FIRST = VERSION.parent/"多张色纺订单-完整私密样片"
WORK = VERSION/"work"
sys.path.insert(0,str(FIRST/"工程"))
from 本地预设代读 import HASHES
from 制作 import ff, RATE, READER, NONVOICE

STYLE = "普通话纪录片旁白，自然、克制、平静，清楚连贯，语速平稳。遇到英文字母逐个用英语读，遇到英文名称按英语发音，不把中文念成英语。"
ENGLISH = "Natural, restrained documentary narration. Pronounce each letter of initialisms separately. Pronounce Suite exactly like the English word sweet. Speak only the script."
TERMS = {
    "TotalLINK Suite":"Total-Link-Suite", "TotalLINK":"Total-Link",
    "Vibe Coding":"Vibe-Coding", "AI":"AI", "ERP":"ERP", "Orca":"Orca",
}
TERM_PATTERN = re.compile("("+"|".join(map(re.escape,TERMS))+")")

def source():
    return json.loads((FIRST/"work/配音/时间轴.json").read_text())

def plain(text):
    for spelling, spoken in (("TotalLINK Suite","Total Link Suite"), ("TotalLINK","Total Link"),
                              ("AI","A I"), ("ERP","E R P")):
        text = text.replace(spelling,spoken)
    return text

def engine(model_path):
    import hashlib
    for path, expected in HASHES.items():
        with (model_path/path).open("rb") as binary:
            if hashlib.file_digest(binary,"sha256").hexdigest() != expected:
                raise ValueError(f"权重校验失败：{path}")
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    from mlx_audio.tts.utils import load_model
    return load_model(str(model_path))

def synth(model, text, path, seed, voice, language, whole=False):
    import mlx.core as mx
    import numpy as np
    mx.random.seed(seed)
    results = list(model.generate(text=text, voice=voice,
                                  instruct=ENGLISH if language == "english" else STYLE,
                                  lang_code=language, temperature=.52, top_k=28, top_p=.91,
                                  max_tokens=620 if whole else 245, repetition_penalty=1.06))
    wave = np.concatenate([np.asarray(x.audio).reshape(-1) for x in results]).astype("<f4")
    ff("-f","f32le","-ar",results[0].sample_rate,"-ac",1,"-i","pipe:0",
       "-ar",RATE,"-c:a","pcm_s16le",path,input=wave.tobytes())

def recognition(model, path, language, words=False):
    import numpy as np
    from subprocess import check_output
    wav = check_output(["ffmpeg","-v","error","-i",str(path),"-ar","16000","-ac","1","-f","f32le","-"])
    result = model.generate(np.frombuffer(wav,dtype=np.float32).copy(), language=language, temperature=0,
                            condition_on_previous_text=False, return_timestamps=True, word_timestamps=words)
    return {"text":result.text, "segments":result.segments}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task",choices=("pilot","sections","phrases","terms","repairs","recognize"))
    parser.add_argument("--model",type=Path)
    parser.add_argument("--asr",type=Path,required=True)
    parser.add_argument("--dir",type=Path,required=True)
    parser.add_argument("--voice",default="serena")
    parser.add_argument("--only",nargs="*",default=[])
    args=parser.parse_args()
    args.dir.mkdir(parents=True,exist_ok=True)
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    from mlx_audio.stt.utils import load_model as load_asr
    asr=load_asr(str(args.asr.resolve()))
    model=engine(args.model.resolve()) if args.task != "recognize" else None
    jobs = []
    parts = [s for s in source()["sections"] if s["section"] not in READER | NONVOICE]
    if args.task=="pilot":
        mixed = [("mix-"+t["file"][:-4], t["text"],"chinese")
                 for part in parts for t in part["takes"]
                 if t["file"] in ("05-01.wav","10-01.wav","11-03.wav","12-02.wav","21-03.wav")]
        english = [("AI","A. I.","english"),("ERP","E. R. P.","english"),
                   ("Total-Link","Total Link.","english"),("Suite","Sweet.","english"),
                   ("Total-Link-Suite","Total Link Sweet.","english"),
                   ("Orca","Orca.","english"),("Vibe-Coding","Vibe Coding.","english")]
        jobs = [(name, plain(text) if lang=="chinese" else text,lang,n) for n,(name,text,lang) in enumerate(mixed+english,47)]
    elif args.task=="sections":
        jobs = [(f"{part['section']:02d}", plain("".join(t["text"] for t in part["takes"])),
                 "chinese", 410+part["section"]) for part in parts]
    elif args.task=="phrases":
        jobs = [(t["file"][:-4],plain(t["text"]),"chinese", 470+ix)
                for ix,t in enumerate(t for part in parts for t in part["takes"])]
    elif args.task=="terms":
        for part in parts:
            for take in part["takes"]:
                chunks=TERM_PATTERN.split(take["text"])
                if len(chunks)==1:
                    continue
                for i,chunk in enumerate(chunks):
                    words=chunk.strip(" ，。？！、；")
                    if i%2==0 and words:
                        jobs.append((f"{take['file'][:-4]}-{i}", words+"。","chinese",620+len(jobs)))
        for i,spoken in enumerate(("Total Link, Sweet.", "Total Link Suite.", "Total Link sweet.",
                                   "Vibe Coding.", "Vibe. Coding.", "Vibe coding.")):
            jobs.append((f"{'brand' if i < 3 else 'vibe'}-{i}",spoken,"english",711+i))
    elif args.task=="repairs":
        repairs = {"21-03-0":"想用", "11-03-0":"叫", "21-03-4":"派活", "16-01-0":"老刘让",
                   "10-01-2":"时习惯先找准一个痛点", "11-02-0":"老刘想为中小制造企业设计一套",
                   "05-02-2":"合作、踩过什么坑，一路记下来",
                   "06-01-2":"进化的那条曲线越来越陡了"}
        jobs=[(f"{name}-{i}", text+"。","chinese", 836+i)
              for name,text in repairs.items() for i in range(3)]
    else:
        jobs=[(path.stem,"","chinese",0) for path in sorted(args.dir.glob("*.wav"))]
    log = []
    for name, spoken, language, seed in jobs:
        if args.only and name not in args.only:
            continue
        path = args.dir/(name+".wav")
        if model:
            synth(model,spoken,path,seed,args.voice,language,args.task=="sections")
        result = recognition(asr,path,language,words=args.task=="sections")
        if args.task == "pilot" and language=="chinese":
            result["english_crosscheck"] = recognition(asr,path,"en")["text"]
        log.append({"id":name,"input":spoken, **result})
        (args.dir/"识别.json").write_text(json.dumps(log,ensure_ascii=False,indent=2))
        print(name, result["text"], result.get("english_crosscheck",""),flush=True)

if __name__=="__main__":
    main()
