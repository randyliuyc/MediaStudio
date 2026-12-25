"""Record one selected performance through the project's Token Plan entry point."""
from html import escape
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TAKES = HERE / "assets" / "takes"
VOICES = {
    "sima": ("司马光", "longshuohuimei", "年长主持人，口齿清楚。像在现场打断并追问，紧凑、自然、冷幽默，问句有力度，句内不停太久。"),
    "qin": ("秦始皇", "longlanjunrui", "低沉威严，吐字干脆。问句像审问，偶有难以置信的停顿，冷幽默。"),
    "li": ("李斯", "longhuiyanxing", "成熟文官，语气认真，第一句隔帘急奏，后来稳重但心虚，笑点干脆。"),
    "zhao": ("赵高", "longmeixiaolan", "清亮、从容、利落。开口单字短促干脆，后面的接话略带笑意。"),
}
PRONUNCIATIONS = {
    "出巡": "chu1 xun2", "平原津": "ping2 yuan2 jin1", "沙丘": "sha1 qiu1",
    "丙寅": "bing3 yin2", "扶苏": "fu2 su1", "咸阳": "xian2 yang2",
    "胡亥": "hu2 hai4", "井陉": "jing3 xing2", "九原": "jiu3 yuan2",
    "李斯": "li3 si1", "赵高": "zhao4 gao1", "发丧": "fa1 sang1",
    "会丧": "hui4 sang1", "鲍鱼": "bao4 yu2", "先传": "xian1 chuan2",
    "病重": "bing4 zhong4", "传饭": "chuan2 fan4", "卷": "juan4",
    "驾崩": "jia4 beng1", "奏事": "zou4 shi4", "宦官": "huan4 guan1",
    "应声": "ying4 sheng1", "应允": "ying4 yun3", "装的": "zhuang1 de5",
}
HOST_SESSIONS = ("hook", "clue", "turn", "close")
SESSIONS = HOST_SESSIONS + ("qin", "li", "zhao")


def dialogue():
    return [line.split("|") for line in (HERE / "分镜对白.txt").read_text().splitlines()
            if line and not line.startswith("#")]


def chosen(session):
    takes = []
    for index, (chapter, mode, shot, actor, caption) in enumerate(dialogue(), 1):
        tag = chapter if actor == "sima" else actor
        if tag == "test":
            tag = "close"
        if tag == session:
            takes.append((index, caption.replace("/", "")))
    return takes


def ssml(text):
    pattern = "|".join(map(re.escape, PRONUNCIATIONS))
    return re.sub(pattern, lambda match: (
        f'<phoneme alphabet="py" ph="{PRONUNCIATIONS[match[0]]}">{match[0]}</phoneme>'
    ), escape(text))


def record_take(mod, tokens):
    if tokens[0] not in SESSIONS or any(not i.isdecimal() for i in tokens[1:]):
        print("没有有效的录音选择。")
        return
    session, *ids = tokens
    indices = {int(i) for i in ids}
    candidates = chosen(session)
    takes = [(i, text) for i, text in candidates if not indices or i in indices]
    if not takes or (indices and indices != {i for i, _ in takes}):
        print("行号与所选录音不符。")
        return
    key = session if session in VOICES else "sima"
    name, suffix, direction = VOICES[key]
    voice_id = f"{mod.SPEECH}-{suffix}"
    tag = session + ("-" + "-".join(map(str, sorted(indices))) if indices else "")
    destination = TAKES / f"{tag}.wav"
    if destination.exists():
        print("同名录音已存在。")
        return
    for i, words in takes:
        mod.check_content(words)
        print(f"{i:02}  {words}")
    count = sum(len(words) for _, words in takes)
    print(f"Token Plan · {mod.HOST} · {mod.SPEECH} · {name} · {voice_id} · {count} 字符")
    if input("确认本次消耗套餐额度，输入 PLAN > ") != "PLAN":
        print("已取消。")
        return
    delivery = '<break time="2250ms"/>'.join(ssml(words) for _, words in takes)
    payload = {"model": mod.SPEECH, "input": {
        "text": f"<speak>{delivery}</speak>", "voice": voice_id,
        "enable_ssml": True, "format": "wav", "sample_rate": 24000, "language_hints": ["zh"],
        "instruction": "用自然标准普通话讲故事，按句间标记停顿。" + direction,
    }}
    try:
        response = mod.exchange(
            mod.HOST, "/api/v1/services/audio/tts/SpeechSynthesizer", 4 * mod.MIB,
            json.dumps(payload, ensure_ascii=False).encode(),
            {"Authorization": "Bearer " + mod.credential(), "Content-Type": "application/json"},
        )
        _, data, detail = mod.result_file("speech", json.loads(response))
        temporary = destination.with_suffix(".tmp")
        temporary.write_bytes(data)
        temporary.replace(destination)
        print(f"已保存 {destination.name}{detail}", flush=True)
    except mod.Error as exc:
        sys.exit(str(exc))
    except Exception as exc:
        sys.exit(f"录音响应或下载失败（{type(exc).__name__}）。")


def main():
    if not sys.stdin.isatty() or not sys.stdout.isatty() or Path.cwd() != ROOT:
        sys.exit("需在 MediaStudio 根目录的交互终端运行。")
    spec = importlib.util.spec_from_file_location(
        "token_plan", ROOT / ".agents/skills/mediastudio-token-plan/scripts/interactive.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    while tokens := input("选择本次录音 " + "/".join(SESSIONS) + "，可附补录行号，回车结束 > ").split():
        record_take(mod, tokens)


if __name__ == "__main__":
    main()

