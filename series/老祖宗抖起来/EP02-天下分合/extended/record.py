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
    "sima": ("司马光", "longshuohuimei", "年长主持人，轻松、口齿清晰。报纪年像在对账。结尾直接问听众，稍放慢。"),
    "qin": ("秦始皇", "longlanjunrui", "低沉、清楚、克制。捍卫自己的做法，最后切实发问。"),
    "liu": ("刘邦", "longanlufeng", "爽快直接，一点市井幽默。说到老妇一家，笑意退去。"),
    "yang": ("杨坚", "longyuzhihe", "平实稳健，说起平陈有自信。反问带压力，自认过失时放低声音。"),
    "cao": ("曹操", "longhuiyanxing", "成熟男声，压低嗓音，反诘锋利，带笑但不轻浮；认输时干脆。"),
    "sun": ("孙权", "longmeixiaolan", "干净利落、年轻些，接话轻快，反诘带刺，说到家人时声音落下去。"),
    "li": ("李世民", "longheweican", "清醒、略带棱角，像在当面追问另一个做过皇帝的人。承认自己扣住半拍。"),
    "du": ("杜甫", "longlingzhixing", "年长微哑，像在桌前讲昨晚的事，缓一点，语气克制。最后追问稳稳落地。"),
    "zhao": ("赵匡胤", "longjinmeicheng", "有将领的干脆，也有当面讲账的朴实；说到养兵和粮饷稍慢，结尾坦然。"),
}
PRONUNCIATIONS = {
    "孙仲谋": "sun1 zhong4 mou2", "刘琮": "liu2 cong2", "说能打": "shuo1 neng2 da3",
    "程普": "cheng2 pu3", "曹丕": "cao2 pi1", "孙皓": "sun1 hao4",
    "高句丽": "gao1 gou1 li2", "杨广": "yang2 guang3", "房玄龄": "fang2 xuan2 ling2",
    "魏征": "wei4 zheng1", "石壕吏": "shi2 hao2 li4", "邺城": "ye4 cheng2",
    "河阳": "he2 yang2", "赵普": "zhao4 pu3", "石守信": "shi2 shou3 xin4",
    "王审琦": "wang2 shen3 qi2", "戍边": "shu4 bian1", "这一行": "zhe4 yi4 hang2",
    "一桩接一桩": "yi4 zhuang1 jie1 yi4 zhuang1",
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
    text = '<break time="1600ms"/>'.join(ssml(words) for _, words in lines)
    payload = {"model": mod.SPEECH, "input": {
        "text": f"<speak>{text}</speak>", "voice": voice_id(suffix), "enable_ssml": True,
        "format": "wav", "sample_rate": 24000, "language_hints": ["zh"],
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
