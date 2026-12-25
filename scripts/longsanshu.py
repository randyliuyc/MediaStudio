"""默认只看稿。显式 --send 授权发送一次北京百炼试音请求。"""
import argparse
import base64
import getpass
import json
from pathlib import Path
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import warnings
import wave

from bailian_local import Error, check_wav, settings, validate_key

ROOT = Path(__file__).resolve().parents[1]
KEY = "DASHSCOPE_API_KEY"
SPACE = "DASHSCOPE_WORKSPACE_ID"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise Error("服务重定向，已拒绝转发。")


def credentials():
    key, space = settings(ROOT, KEY, SPACE)
    validate_key(key, plan=False)
    if (space.lower() == "token-plan" or space.lower().startswith("sk-")
            or not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", space)):
        raise Error("请填写北京业务空间 ID，变量名 DASHSCOPE_WORKSPACE_ID。")
    return key, space


def payload():
    data = json.loads((ROOT / "config/longsanshu.json").read_text(encoding="utf-8"))
    text = (ROOT / "voices/龙三叔试听.txt").read_text(encoding="utf-8").strip()
    params = data["input"]
    if not text or data["model"] != "qwen-audio-3.1-tts-flash" or params["voice"] != "longsanshu_v3.1":
        raise Error("请检查试听文稿、模型及音色。")
    if params["format"] != "wav" or params["sample_rate"] != 24000:
        raise Error("试听入口需要 WAV 24000 Hz。")
    params["text"] = text
    return data


def fetch(request, limit):
    opener = urllib.request.build_opener(NoRedirect())
    with opener.open(request, timeout=60) as response:
        content = response.read(limit + 1)
    if len(content) > limit:
        raise Error("响应过大，已停止。")
    return content


def synthesize(data):
    if data.get("model") != "qwen-audio-3.1-tts-flash" or data["input"].get("voice") != "longsanshu_v3.1":
        raise Error("普通百炼仅用于龙三叔 v3.1。")
    key, space = credentials()
    endpoint = f"https://{space}.cn-beijing.maas.aliyuncs.com/api/v1/services/audio/tts/SpeechSynthesizer"
    req = urllib.request.Request(endpoint, data=json.dumps(data, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + key,
                                          "X-DashScope-SSE": "enable"})
    # 单次 POST。优先直接拼接返回的音频块，不依赖临时下载链接。
    response = fetch(req, 24 * 1024 * 1024)
    if response.lstrip().startswith(b"{"):
        events = [response]
    else:
        events = (line[5:].strip() for line in response.splitlines() if line.startswith(b"data:"))
    chunks = []
    for event in events:
        result = json.loads(event)
        output = result.get("output") or {}
        if result.get("code"):
            raise Error("百炼返回错误，请核查本次调用记录。")
        audio = output.get("audio") or {}
        if output.get("type") == "sentence-synthesis" and audio.get("data"):
            chunks.append(audio["data"])
        if output.get("finish_reason") == "stop":
            if chunks:
                try:
                    return check_wav(b"".join(base64.b64decode(s, validate=True) for s in chunks))
                except (Error, ValueError, EOFError, wave.Error):
                    pass  # 仅用本次结果的链接取完整 WAV，不再请求合成。
            return download(audio.get("url"))
    raise Error("未收到完成事件，请先查调用记录，勿重复提交。")


def download(url):
    if not isinstance(url, str) or not url.strip():
        raise Error("缺少音频链接，请检查本次调用记录。")
    parts = urllib.parse.urlsplit(url)
    if not re.fullmatch(r"[a-zA-Z0-9-]+\.oss-cn-beijing\.aliyuncs\.com(?::443)?", parts.netloc):
        raise Error("音频地址不在北京 OSS 范围内，已拒绝下载。请勿重复合成。")
    if parts.scheme not in ("https", "http"):
        raise Error("音频地址协议异常，已拒绝下载。")
    url = parts._replace(scheme="https").geturl()
    # 独立请求，不向下载地址转发 API Key。
    audio = fetch(urllib.request.Request(url), 16 * 1024 * 1024)
    return check_wav(audio)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--send", action="store_true", help="授权发送试听稿和指令，可能计费")
    mode.add_argument("--recover", action="store_true", help="仅下载已有结果，交互输入本次音频链接，不发起合成")
    args = parser.parse_args(argv)
    try:
        data = payload()
        if not args.send and not args.recover:
            print("离线预览，未发送。普通百炼（按量）· 北京 · 龙三叔 · WAV 24 kHz")
            print(data["input"]["instruction"])
            print(data["input"]["text"])
            return 0
        if args.recover:
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                url = getpass.getpass("在本机粘贴本次 output.audio.url（不回显）并回车：")
            audio, duration = download(url.strip())
        else:
            audio, duration = synthesize(data)
        base = ROOT / "build"
        base.mkdir(exist_ok=True)
        dest = Path(tempfile.mkdtemp(prefix="longsanshu-", dir=base)) / "试听.wav"
        with dest.open("xb") as f:
            f.write(audio)
        print(f"普通百炼（按量）· 龙三叔 v3.1 · 已保存 {duration:.2f} 秒音频 {dest}")
        return 0
    except Error as exc:
        print(str(exc), file=sys.stderr)
    except urllib.error.HTTPError as exc:
        exc.close()
        print(f"HTTP {exc.code}，请核对地域、权限、配额或下载状态。", file=sys.stderr)
    except (TimeoutError, urllib.error.URLError):
        print("网络超时或连接失败，请先核对调用记录，避免重复计费。", file=sys.stderr)
    except Exception:
        # 不打印异常原文，避免泄露凭据、服务响应或签名链接。
        print("无法读取配置、处理响应或保存 WAV，请检查文件与调用记录。", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
