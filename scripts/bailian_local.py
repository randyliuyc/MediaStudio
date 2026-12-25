"""百炼通道共用的本地配置读取和 WAV 校验，无网络调用。"""
import io
import os
import re
import stat
import wave


class Error(Exception):
    """只使用预先定义的安全消息。"""


def settings(root, *names):
    path = root / ".env"
    if path.is_symlink():
        raise Error(".env 不能是符号链接。")
    if not path.exists():
        return [""] * len(names)
    values = {}
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(path, flags), encoding="utf-8") as config:
        meta = os.fstat(config.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_uid != os.getuid() or meta.st_mode & 0o077:
            raise Error("请使用本人拥有的普通文件并执行 chmod 600 .env。")
        for line in config:
            name, _, value = line.partition("=")
            name = name.strip()
            if name in names:
                if name in values:
                    raise Error(".env 配置项重复。")
                values[name] = value.strip()
    return [values.get(name, "") for name in names]


def validate_key(key, *, plan):
    pattern = r"sk-sp-[A-Za-z0-9_.-]{16,}" if plan else r"sk-(?![sS][pP]-)[A-Za-z0-9_.-]{16,}"
    if not re.fullmatch(pattern, key):
        name = "TOKEN_PLAN_API_KEY" if plan else "DASHSCOPE_API_KEY"
        raise Error(f"请在项目 .env 配置对应通道的 {name}。")


def check_wav(audio):
    # 百炼流式 WAV 可能预填固定的 RIFF 长度，结束时没有回写。
    # 仅在收到完成事件或完整下载后修正该占位格式，保留 AIGC 块及所有 PCM。
    if (audio[:4] == b"RIFF" and audio[8:12] == b"WAVE"
            and int.from_bytes(audio[4:8], "little") == 0x7FFFFFBF):
        offset = 12
        while offset + 8 <= len(audio):
            size = int.from_bytes(audio[offset+4:offset+8], "little")
            if audio[offset:offset+4] == b"data":
                remaining = len(audio) - offset - 8
                if size + offset == 0x7FFFFFBF and 0 < remaining < size and remaining % 2 == 0:
                    buf = bytearray(audio)
                    buf[4:8] = (len(buf) - 8).to_bytes(4, "little")
                    buf[offset+4:offset+8] = remaining.to_bytes(4, "little")
                    audio = bytes(buf)
                break
            offset += 8 + size + size % 2
    with wave.open(io.BytesIO(audio), "rb") as f:
        frames = f.getnframes()
        if f.getframerate() != 24000 or not frames or len(f.readframes(frames)) != frames * f.getsampwidth() * f.getnchannels():
            raise Error("音频无效、截断或采样率不符。")
    return audio, frames / 24000
