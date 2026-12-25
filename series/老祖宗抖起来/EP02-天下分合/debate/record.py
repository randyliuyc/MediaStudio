"""Record one selected take at a time through the original Token Plan transport."""
from html import escape
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
EPISODE = HERE.parent
ROOT = EPISODE.parents[2]
TAKES = HERE / "assets" / "takes"
VOICES = {
    "qin": ("秦始皇", "longlanjunrui", "低沉有锋芒，第一句脱口而出，短促利落；往后每句都像接话，不拖腔。"),
    "liu": ("刘邦", "longanlufeng", "爽快，第一句立刻反呛，短促、有笑意。其余语速明快，口语里带点停连。"),
    "sima": ("司马光", "longshuohuimei", "轻松明白的主持人，语速利落，提问自然，最后直接请观众选择。"),
    "yang": ("杨坚", "longyuzhihe", "平稳但不拖拍，先认真回答孙权，再把最后的反问说尖一点。"),
    "sun": ("孙权", "longmeixiaolan", "反应快，挑眉反问，句末自然落音。赤壁一句谈自己的选择。"),
}
PRONUNCIATIONS = {
    "孙权": "sun1 quan2", "杨坚": "yang2 jian1", "曹操": "cao2 cao1",
    "周瑜": "zhou1 yu2", "刘备": "liu2 bei4", "投降": "tou2 xiang2",
    "赤壁": "chi4 bi4", "西晋": "xi1 jin4", "征役": "zheng1 yi4",
}
def dialogue():
    rows = (HERE / "dialogue.txt").read_text().splitlines()
    return [line.split("|", 4) for line in rows if line and not line.startswith("#")]

def voice_id(suffix):
    return suffix if suffix == "longanlufeng" else "qwen-audio-3.0-tts-plus-" + suffix

def ssml(text):
    pattern = "|".join(map(re.escape, PRONUNCIATIONS))
    return re.sub(pattern, lambda match: (
        f'<phoneme alphabet="py" ph="{PRONUNCIATIONS[match[0]]}">{match[0]}</phoneme>'
    ), escape(text))

def chosen_takes(key, ids=None):
    actor = VOICES[key][0]
    return [(i, row[-1].replace("/", "")) for i, row in enumerate(dialogue(), 1)
            if row[0] == actor and (i in ids if ids else row[3] == "0")]

def take(mod, key, ids):
    actor, suffix, delivery = VOICES[key]
    lines = chosen_takes(key, ids)
    if not lines or (ids and [i for i, _ in lines] != sorted(ids)):
        print("所选行号与角色不符。")
        return True
    take_id = key if not ids else f"{key}-{'-'.join(map(str, sorted(ids)))}"
    destination = TAKES / f"{take_id}.wav"
    if destination.exists():
        print(f"已有录音 {destination.name}，已跳过。")
        return True
    for i, words in lines:
        mod.check_content(words)
        print(f"{i:02}  {words}")
    count = sum(len(words) for _, words in lines)
    print(f"Token Plan · {mod.HOST} · {mod.SPEECH} · {actor} · {voice_id(suffix)} · {count} 字符 · 一次，消耗套餐额度")
    if input("确认本次已授权录音，输入 PLAN > ") != "PLAN":
        print("已取消本次录音。")
        return True
    text = '<break time="1850ms"/>'.join(ssml(words) for _, words in lines)
    payload = {"model": mod.SPEECH, "input": {
        "text": f"<speak>{text}</speak>", "voice": voice_id(suffix), "enable_ssml": True,
        "format": "wav", "sample_rate": 24000, "language_hints": ["zh"], "rate": 1.08,
        "instruction": "用自然标准普通话说圆桌对白。句子之间按标记停顿。" + delivery,
    }}
    try:
        reply = json.loads(mod.exchange(
            mod.HOST, "/api/v1/services/audio/tts/SpeechSynthesizer", 4 * mod.MIB,
            json.dumps(payload, ensure_ascii=False).encode(),
            {"Authorization": "Bearer " + mod.credential(), "Content-Type": "application/json"},
        ))
        _, data, detail = mod.result_file("speech", reply)
        temporary = destination.with_suffix(".tmp")
        temporary.write_bytes(data)
        temporary.replace(destination)
        print(f"已保存 {destination.name}{detail}", flush=True)
        return True
    except mod.Error as err:
        print(str(err), file=sys.stderr)
    except Exception as err:
        print(f"录音响应或下载失败（{type(err).__name__}）。", file=sys.stderr)
    print("本次请求已停止。")
    return False

def main():
    if not sys.stdin.isatty() or not sys.stdout.isatty() or Path.cwd() != ROOT:
        sys.exit("需在 MediaStudio 根目录的交互终端运行。")
    path = ROOT / ".agents/skills/mediastudio-token-plan/scripts/interactive.py"
    spec = importlib.util.spec_from_file_location("token_plan", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    TAKES.mkdir(exist_ok=True)
    print("选择角色后逐次确认。可选加行号补录。回车结束。")
    while True:
        items = input("角色 " + "/".join(VOICES) + " > ").split()
        if not items:
            return
        if items[0] not in VOICES or any(not item.isdecimal() for item in items[1:]):
            print("请输入角色键，再按需输入行号。")
            continue
        if not take(mod, items[0], [int(item) for item in items[1:]]):
            sys.exit(1)

if __name__ == "__main__":
    main()
