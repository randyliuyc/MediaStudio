"""Preview and confirm one EP04 performance within the original Token Plan workflow."""
from html import escape
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ASSETS = HERE / "assets"
TAKES = ASSETS / "takes"
VOICES = {
    "sima": ("司马光", "longshuohuimei", "老练主持，字音清楚，开场被打断，接着放松。插话短促，把转场说得像在接话。"),
    "qian": ("乾隆", "longlanjunrui", "温厚低沉的男声，嘴角带笑，说得笃定。认真时收住笑意，把话说给桌边几个人听。"),
    "wang": ("王羲之", "longhuiyanxing", "清严的成年男声，话少，冷幽默。稳着说，句尾留气，反问不必抬太高。"),
    "su": ("苏轼", "longmeixiaolan", "爽朗轻快，像在逗同桌的朋友。重读红船，听见要念诗赶紧打断。"),
}
TAKE_PLAN = {
    "sima-a": (1, 3, 6, 10),
    "sima-b": (15, 20, 26, 28),
    "qian-a": (2, 8, 11, 14, 16, 18),
    "qian-b": (21, 22, 23, 25, 27),
    "wang": (4, 5, 7, 9, 24),
    "su": (12, 13, 17, 19),
}
PRONUNCIATIONS = {
    "乾隆": "qian2 long2", "王羲之": "wang2 xi1 zhi1", "苏轼": "su1 shi4",
    "时晴帖": "shi2 qing2 tie4", "摹本": "mo2 ben3", "短笺": "duan3 jian1",
    "神乎技矣": "shen2 hu1 ji4 yi3", "御览": "yu4 lan3", "本幅": "ben3 fu2",
    "秋壑": "qiu1 he4", "贾似道": "jia3 si4 dao4", "东坡": "dong1 po1",
    "林逋": "lin2 bu1", "诗卷": "shi1 juan4", "手卷": "shou3 juan4",
    "卷后": "juan4 hou4", "这卷": "zhe4 juan4", "朝": "chao2",
    "转身": "zhuan3 shen1", "转晴": "zhuan3 qing2", "一场雪": "yi4 chang2 xue3",
    "缝啊": "feng4 a5", "挨着": "ai1 zhe5"
}


def dialogue():
    return [line.split("|") for line in (HERE / "分镜对白.txt").read_text().splitlines()
            if line and not line.startswith("#")]


def ssml(text):
    pattern = "|".join(map(re.escape, PRONUNCIATIONS))
    result = []
    end = 0
    for match in re.finditer(pattern, text):
        word = match[0]
        result.append(escape(text[end:match.start()]))
        result.append(f'<phoneme alphabet="py" ph="{PRONUNCIATIONS[word]}">{escape(word)}</phoneme>')
        end = match.end()
    return "".join(result) + escape(text[end:])


def record():
    if not sys.stdin.isatty() or not sys.stdout.isatty() or Path.cwd().resolve() != ROOT:
        sys.exit("需在 MediaStudio 根目录的交互终端运行。")
    spec = importlib.util.spec_from_file_location(
        "token_plan", ROOT / ".agents/skills/mediastudio-token-plan/scripts/interactive.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    key, *selected = input("本次录音 " + "/".join(TAKE_PLAN) + "，可附行号 > ").split()
    if key not in TAKE_PLAN or any(not item.isdecimal() for item in selected):
        sys.exit("没有有效的录音选择。")
    indices = tuple(map(int, selected)) if selected else TAKE_PLAN[key]
    rows = dialogue()
    actor = key.split("-")[0]
    if not indices or any(not 0 < i <= len(rows) or rows[i-1][0] != actor for i in indices):
        sys.exit("行号与所选音色不符。")
    name, voice, direction = VOICES[actor]
    tag = "-".join([key, *selected])
    destination = TAKES / f"{tag}.wav"
    if destination.exists():
        sys.exit("同名录音已存在。")
    words = [rows[i-1][-1].replace("/", "") for i in indices]
    for index, line in zip(indices, words, strict=True):
        mod.check_content(line)
        print(f"{index:02}  {line}")
    voice_id = f"{mod.SPEECH}-{voice}"
    print(f"Token Plan · {mod.HOST} · {mod.SPEECH} · {name} · {voice_id} · {sum(map(len, words))} 字符")
    if input("确认本次消耗套餐额度，输入 PLAN > ") != "PLAN":
        sys.exit("已取消。")
    delivery = '<break time="1700ms"/>'.join(ssml(line) for line in words)
    request = {"model": mod.SPEECH, "input": {
        "text": f"<speak>{delivery}</speak>", "voice": voice_id, "enable_ssml": True,
        "format": "wav", "sample_rate": 24000, "language_hints": ["zh"],
        "instruction": "自然标准普通话，按标记停顿。" + direction,
    }}
    try:
        response = mod.exchange(
            mod.HOST, "/api/v1/services/audio/tts/SpeechSynthesizer", 4 * mod.MIB,
            json.dumps(request, ensure_ascii=False).encode(),
            {"Authorization": "Bearer " + mod.credential(), "Content-Type": "application/json"},
        )
        _, audio, detail = mod.result_file("speech", json.loads(response))
        with destination.open("xb") as output:
            output.write(audio)
        print(f"HTTP 200 · {destination.name}{detail}")
    except mod.Error as err:
        sys.exit(str(err))
    except Exception as err:
        sys.exit(f"录音响应或下载失败（{type(err).__name__}）。")


if __name__ == "__main__":
    record()
