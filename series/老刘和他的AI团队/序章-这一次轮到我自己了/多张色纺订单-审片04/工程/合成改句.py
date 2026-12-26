"""用本机固定 Serena / Uncle Fu 预设短句补配，并保存离线转录。"""
import argparse
import json
import os
from pathlib import Path
import re
import sys

from 稿件 import NEW, OUTRO_NARRATOR, TERMS

ROOT = Path(__file__).resolve().parents[1]
REV = ROOT.parent / "多张色纺订单-读音校订版"
sys.path.insert(0, str(REV / "工程"))
from 离线语音 import engine, plain, recognition, synth
import 离线语音

TERM = re.compile("(" + "|".join(map(re.escape, TERMS)) + ")")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--asr", required=True, type=Path)
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--alternate", type=int, default=0)
    parser.add_argument("--opening", action="store_true", help="复建最后入选的完整开场句")
    args = parser.parse_args()
    if args.alternate >= 3:
        离线语音.STYLE = (
            "自然普通话口语纪录片，朴实自然，不唱读，不拖腔，平声和上声区分清楚。"
            "注意纺织行业读法：前纺、色纺、排产、粗纱、细纱是行业词，照普通话字音。"
            "琢磨读 zuó mo。只念正文，轻顿后连贯说完。"
        )
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    from mlx_audio.stt.utils import load_model
    tts, asr = engine(args.model.resolve()), load_model(str(args.asr.resolve()))
    out = ROOT / "work/配音/试音"
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "离线识别.json"
    log = json.loads(log_path.read_text()) if log_path.exists() else {}
    if args.opening:
        stem = "02-01-整4"
        content = NEW["02-01"]
        离线语音.STYLE = "普通话说话。自然叙述，温和克制，不拔高，不拖腔，连续说完。注意琢磨的字音，读 zuó mo。"
        wav = out / (stem+".wav")
        synth(tts,content,wav,3556,"serena","chinese",True)
        log[stem] = {"input":content,"voice":"serena",**recognition(asr,wav,"zh",True)}
        log_path.write_text(json.dumps(log,ensure_ascii=False,indent=2))
        return
    for index, (key, line) in enumerate(NEW.items()):
        if args.only and key not in args.only:
            continue
        speaker = "uncle_fu" if key[:2] in ("03", "23") and key not in OUTRO_NARRATOR else "serena"
        units = TERM.split(line)
        variants = [(key, plain(line))]
        if len(units) > 1 and (not args.alternate or args.alternate >= 3):
            variants.extend((f"{key}-分{part}", unit.strip(" ，。") + "。") for part, unit in enumerate(units)
                            if part % 2 == 0 and unit.strip(" ，。"))
        for offset, (stem, content) in enumerate(variants):
            stem += f"-另{args.alternate}" if args.alternate else ""
            path = out / (stem + ".wav")
            old_ending_order = 1 if key == "23-01" else 0
            synth(tts, content, path, 1630 + (index-old_ending_order)*13 + offset + 977*args.alternate,
                  speaker, "chinese", True)
            result = recognition(asr, path, "zh", True)
            log[stem] = {"input": content, "voice": speaker, **result}
            log_path.write_text(json.dumps(log, ensure_ascii=False, indent=2))
            print(stem, result["text"], flush=True)


if __name__ == "__main__":
    main()
