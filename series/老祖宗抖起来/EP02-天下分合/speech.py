"""Render approved EP02 dialogue through the project's existing speech transport."""
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SPEECH_DIR = HERE / "assets" / "speech"
LOCAL_DIR = HERE / "work" / "system-speech"
VOICES = {
    "刘邦": ("longanlufeng", "Reed", 184),
    "秦始皇": ("qwen-audio-3.0-tts-plus-longlanjunrui", "Rocko", 155),
    "司马光": ("qwen-audio-3.0-tts-plus-longshuohuimei", "Grandpa", 168),
    "杨坚": ("qwen-audio-3.0-tts-plus-longyuzhihe", "Eddy", 160),
}

def lines():
    return [line.split("|") for line in (HERE / "dialogue.txt").read_text().splitlines()
            if line and not line.startswith("#")]

def qwen():
    path = ROOT / ".agents/skills/mediastudio-token-plan/scripts/interactive.py"
    spec = importlib.util.spec_from_file_location("token_plan", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    key = mod.credential()
    endpoint = "/api/v1/services/audio/tts/SpeechSynthesizer"
    headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}

    requested = {int(arg) for arg in sys.argv[3:]} if sys.argv[2:3] == ["retake"] else set()

    def generate(item):
        index, (actor, _, _, delivery, words) = item
        destination = SPEECH_DIR / f"{index:02}.wav"
        if destination.exists() and index not in requested:
            return True
        mod.check_content(words)
        mod.check_content(delivery)
        payload = {"model": mod.SPEECH, "input": {
            "text": words, "voice": VOICES[actor][0],
            "format": "wav", "sample_rate": 24000,
            "instruction": "用自然的标准普通话说圆桌对话，像当面聊天。" + delivery,
        }}
        if index == 1:
            payload["input"]["rate"] = 1.12
        try:
            body = json.dumps(payload, ensure_ascii=False).encode()
            reply = json.loads(mod.exchange(mod.HOST, endpoint, 4 * mod.MIB, body, headers))
            _, audio, detail = mod.result_file("speech", reply)
            temporary = destination.with_suffix(".tmp")
            temporary.write_bytes(audio)
            temporary.replace(destination)
            print(f"{index:02} {actor} {detail}", flush=True)
            return True
        except mod.Error as exc:
            print(f"{index:02} {actor} {exc}", flush=True)
        except OSError as exc:
            print(f"{index:02} {actor} {type(exc).__name__} errno={exc.errno}", flush=True)
        except Exception as exc:
            print(f"{index:02} {actor} {type(exc).__name__}", flush=True)
        return False

    SPEECH_DIR.mkdir(exist_ok=True)
    items = list(enumerate(lines(), 1))
    if len(sys.argv) == 3 and sys.argv[2] == "sample":
        items = [items[index - 1] for index in (1, 2, 3, 10)]
    if requested:
        items = [item for item in items if item[0] in requested]
    with ThreadPoolExecutor(max_workers=2) as pool:
        return all(list(pool.map(generate, items)))

def system():
    LOCAL_DIR.mkdir(exist_ok=True)
    for index, (actor, _, _, _, words) in enumerate(lines(), 1):
        _, voice, rate = VOICES[actor]
        name = voice + " (中文（中国大陆）)"
        target = LOCAL_DIR / f"{index:02}.aiff"
        if not target.exists():
            subprocess.run(["say", "-v", name, "-r", str(rate), "-o", str(target), words], check=True)
    return True

if __name__ == "__main__":
    sys.exit(not {"qwen": qwen, "system": system}[sys.argv[1]]())
