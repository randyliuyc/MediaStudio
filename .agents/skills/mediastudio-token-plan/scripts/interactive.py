"""仅供 MediaStudio 的 Codex Skill 交互使用。"""
import hashlib
import http.client
import json
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))
from bailian_local import Error, check_wav, settings, validate_key

HOST = "token-plan.cn-beijing.maas.aliyuncs.com"
TEXT = "qwen3.8-flash"
IMAGE = "qwen-image-3.0-pro"
SPEECH = "qwen-audio-3.0-tts-plus"
VOICES = {
    "龙辉焱杏": SPEECH + "-longhuiyanxing",
    "龙岚珺蕊": SPEECH + "-longlanjunrui",
    "龙安鲁风": "longanlufeng",
    "龙安灵心": "longanlingxin",
}
MIB = 1024 * 1024


def credential():
    key, = settings(ROOT, "TOKEN_PLAN_API_KEY")
    validate_key(key, plan=True)
    return key


def check_content(text):
    if not isinstance(text, str) or not text.strip() or re.search(
            r"sk-[\w.-]{8,}|https?://|maas\.aliyuncs\.com|DASHSCOPE_|TOKEN_PLAN_API_KEY|[\x00-\x08\x0b-\x1f]",
            text, re.I):
        raise Error("内容为空或含链接、配置字段、凭据特征或控制字符，已停止。")


def prepare(mode, text, voice=None):
    check_content(text)
    if len(text) > (160 if mode == "speech" else 1500):
        raise Error("请缩短单条内容。")
    if mode == "speech" and voice in VOICES:
        return "/api/v1/services/audio/tts/SpeechSynthesizer", {
            "model": SPEECH, "input": {"text": text, "voice": VOICES[voice],
                                       "format": "wav", "sample_rate": 24000}}
    if mode == "image" and voice is None:
        return "/api/v1/services/aigc/multimodal-generation/generation", {
            "model": IMAGE, "input": {"messages": [
                {"role": "user", "content": [{"text": text}]}]},
            "parameters": {"size": "1024*1024", "n": 1}}
    if mode == "text" and voice is None:
        return "/compatible-mode/v1/chat/completions", {
            "model": TEXT, "messages": [{"role": "user", "content": text}],
            "enable_thinking": False, "max_tokens": 2048, "stream": False}
    raise Error("仅支持 text、image 或 speech 配合清单中的套餐音色。")


def exchange(host, path, limit, body=None, headers=None):
    # 独立 TLS 连接，不读取代理、netrc，不跟随重定向。
    conn = http.client.HTTPSConnection(host, timeout=90)
    try:
        conn.request("POST" if body else "GET", path, body, headers or {})
        with conn.getresponse() as response:
            stage = "生成" if body else "下载"
            if response.status != 200:
                raise Error(f"套餐{stage} HTTP {response.status}，请核对订阅、额度和调用记录。")
            data = response.read(limit + 1)
            if len(data) > limit or response.length:
                raise Error(f"套餐{stage}响应过大或不完整。")
            return data
    finally:
        conn.close()


def download(url):
    parts = urlsplit(url)
    if (parts.scheme not in ("https", "http") or not parts.path.startswith("/")
            or parts.fragment or not re.fullmatch(
                r"[a-z0-9-]+\.oss-cn-[a-z0-9-]+\.aliyuncs\.com(?::443)?", parts.netloc)):
        raise Error("已拒绝非阿里云 OSS 结果地址。")
    return exchange(parts.hostname, parts.path + ("?" + parts.query if parts.query else ""), 24 * MIB)


def result_file(mode, result):
    if mode == "text":
        choice, = result["choices"]
        if choice["finish_reason"] != "stop":
            raise Error("文本未完整生成。")
        content = choice["message"]["content"]
        check_content(content)
        return "创作.txt", content.encode(), ""
    if mode == "speech":
        audio = result["output"]["audio"]
        data, duration = check_wav(download(audio["url"]))
        count = result.get("usage", {}).get("characters")
        extra = f" · usage.characters={count}" if type(count) is int else ""
        return "试听.wav", data, f" · {duration:.2f} 秒{extra}"
    choice, = result["output"]["choices"]
    image, = [item["image"] for item in choice["message"]["content"] if "image" in item]
    data = download(image)
    if data.startswith(b"\x89PNG\r\n\x1a\n") and data.endswith(b"IEND\xaeB\x60\x82"):
        return "生图.png", data, ""
    if data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9"):
        return "生图.jpg", data, ""
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP" and int.from_bytes(data[4:8], "little") == len(data)-8:
        return "生图.webp", data, ""
    raise Error("图片格式不支持或数据不完整。")


def interact():
    if Path.cwd().resolve() != ROOT or not sys.stdin.isatty() or not sys.stdout.isatty():
        raise Error("仅限在 MediaStudio 根目录由 Codex Skill 用交互终端发起。")
    mode = input("套餐单次任务 text / image / speech > ").strip()
    voice = input("音色（" + "、".join(VOICES) + "）> ").strip() if mode == "speech" else None
    text = input("单行内容 > ").strip()
    path, payload = prepare(mode, text, voice)
    key = credential()
    base = ROOT / "build"
    if base.is_symlink():
        raise Error("build 不可为符号链接。")
    base.mkdir(exist_ok=True)
    label = f"Token Plan · {HOST} · {payload['model']}"
    if voice:
        label += f" · {voice} {VOICES[voice]}"
    print(label, f"· {len(text)} 字符 · 一次，消耗套餐额度")
    if input("已获本轮用户明确授权才输入 PLAN > ") != "PLAN":
        print("已取消，未发送。")
        return
    response = exchange(HOST, path, 4 * MIB, json.dumps(payload, ensure_ascii=False).encode(),
                        {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    result = json.loads(response)
    if result.get("code") or result.get("error"):
        raise Error("套餐服务拒绝请求，请核对订阅、额度或模型权限。")
    name, data, detail = result_file(mode, result)
    dest = Path(tempfile.mkdtemp(prefix="token-plan-", dir=base)) / name
    with dest.open("xb") as out:
        out.write(data)
    print(f"{label} · HTTP 200{detail} · SHA256 {hashlib.sha256(data).hexdigest()}")
    print(dest)


def main():
    try:
        interact()
        return 0
    except Error as exc:
        print(str(exc), file=sys.stderr)
    except (EOFError, KeyboardInterrupt):
        print("交互中断。", file=sys.stderr)
    except (OSError, http.client.HTTPException):
        print("网络或文件异常。", file=sys.stderr)
    except Exception:
        print("无法验证服务响应或文件格式。", file=sys.stderr)
    print("已停止，未重试、未转按量。若已提交，请先查套餐用量。", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
