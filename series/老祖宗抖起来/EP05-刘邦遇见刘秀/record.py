"""Record one previewed EP05 performance with the existing Token Plan transport."""

from html import escape
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TAKES = HERE / "assets" / "takes"
TAKE_PLAN = {
    "bang-a": (1, 3, 5, 7, 9, 11, 13, 14),
    "xiu-a": (2, 4, 6, 8, 10, 12, 15, 17),
    "bang-b": (16, 18, 20, 22, 24, 26, 28, 30, 32),
    "xiu-b": (19, 21, 23, 25, 27, 29, 31),
}
VOICES = {
    "bang": ("刘邦", "longanlufeng", "直爽、反应快，像隔着几步当面打趣。第一句脱口而出，几处顶嘴说短些，收住拖腔。"),
    "xiu": ("刘秀", "qwen-audio-3.0-tts-plus-longhuiyanxing", "温和清楚的成年男声，口语简洁。冷幽默藏在平实的语气里，不笑场，问句像真想听他答。"),
}
PRONUNCIATIONS = {
    "雍齿": "yong1 chi3", "邯郸": "han2 dan1", "王郎": "wang2 lang2", "丰邑": "feng1 yi4",
    "朝": "chao2", "长安": "chang2 an1", "洛阳": "luo4 yang2", "反侧子": "fan3 ce4 zi3",
    "没封": "mei2 feng1", "论功": "lun4 gong1", "睡个整觉": "shui4 ge5 zheng3 jiao4",
    "一觉": "yi2 jiao4", "还在": "hai2 zai4", "还没": "hai2 mei2", "还得": "hai2 dei3",
}


def dialogue():
    return [line.split("|") for line in (HERE / "分镜对白.txt").read_text().splitlines()
            if line and not line.startswith("#")]


def ssml(words):
    pattern = "|".join(map(re.escape, PRONUNCIATIONS))
    return re.sub(pattern, lambda match: (
        f'<phoneme alphabet="py" ph="{PRONUNCIATIONS[match[0]]}">{match[0]}</phoneme>'
    ), escape(words))


def record(token_plan, selection):
    if selection[0] not in TAKE_PLAN or any(not s.isdecimal() for s in selection[1:]):
        sys.exit("没有有效的录音选择。")
    key, *pickup = selection
    actor = key.split("-")[0]
    indices = tuple(map(int, pickup)) if pickup else TAKE_PLAN[key]
    rows = dialogue()
    if any(not 0 < i <= len(rows) or rows[i-1][0] != actor for i in indices):
        sys.exit("行号与所选音色不符。")
    name, voice, direction = VOICES[actor]
    destination = TAKES / ("-".join(selection) + ".wav")
    if destination.exists():
        sys.exit("同名录音已存在。")
    words = [rows[i-1][-1].replace("/", "") for i in indices]
    for index, line in zip(indices, words, strict=True):
        token_plan.check_content(line)
        print(f"{index:02}  {line}")
    print(f"Token Plan · {token_plan.HOST} · {token_plan.SPEECH} · {name} · {voice} · {sum(map(len, words))} 字符")
    if input("确认本次消耗套餐额度，输入 PLAN > ") != "PLAN":
        sys.exit("已取消。")
    delivery = '<break time="1750ms"/>'.join(ssml(line) for line in words)
    request = {"model": token_plan.SPEECH, "input": {
        "text": f"<speak>{delivery}</speak>", "voice": voice, "enable_ssml": True,
        "format": "wav", "sample_rate": 24000, "language_hints": ["zh"],
        "instruction": "自然标准普通话，按标记停顿。" + direction,
    }}
    try:
        response = token_plan.exchange(
            token_plan.HOST, "/api/v1/services/audio/tts/SpeechSynthesizer", 4 * token_plan.MIB,
            json.dumps(request, ensure_ascii=False).encode(),
            {"Authorization": "Bearer " + token_plan.credential(), "Content-Type": "application/json"},
        )
        _, audio, detail = token_plan.result_file("speech", json.loads(response))
        with destination.open("xb") as output:
            output.write(audio)
        print(f"HTTP 200 · {destination.name}{detail}")
    except token_plan.Error as err:
        sys.exit(str(err))
    except Exception as err:
        sys.exit(f"录音响应或下载失败（{type(err).__name__}）。")


def main():
    if not sys.stdin.isatty() or not sys.stdout.isatty() or Path.cwd().resolve() != ROOT:
        sys.exit("需在 MediaStudio 根目录的交互终端运行。")
    spec = importlib.util.spec_from_file_location(
        "token_plan", ROOT / ".agents/skills/mediastudio-token-plan/scripts/interactive.py")
    token_plan = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(token_plan)
    while selection := input("本次录音 " + "/".join(TAKE_PLAN) + "，可附行号，回车结束 > ").split():
        record(token_plan, selection)


if __name__ == "__main__":
    main()
