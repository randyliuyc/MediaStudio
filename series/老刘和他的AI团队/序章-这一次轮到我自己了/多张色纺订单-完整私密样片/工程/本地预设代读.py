"""用项目已校验的 Qwen3-TTS 预设离线生成三段临时代读。"""
import argparse
import hashlib
import os
from pathlib import Path
import tempfile

from 制作 import AUDIO, RATE, ff, pcm, read_script, requested_takes, save_pcm, trimmed

HASHES = {
    "model.safetensors": "45a5b5ccd3cc473b9d3890ea922937036b56b948e8bd8c678e725329abdd1d00",
    "speech_tokenizer/model.safetensors": "836b7b357f5ea43e889936a3709af68dfe3751881acefe4ecf0dbd30ba571258",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=AUDIO/"预设代读")
    args = parser.parse_args()
    model_path = args.model.resolve(strict=True)
    for relpath, expected in HASHES.items():
        with (model_path / relpath).open("rb") as checkpoint:
            if hashlib.file_digest(checkpoint, "sha256").hexdigest() != expected:
                raise ValueError(f"离线模型权重校验失败：{relpath}")
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    import mlx.core as mx
    import numpy as np
    from mlx_audio.tts.utils import load_model

    style = "普通话，像纪录片中自然的叙述，语气克制，声音低而稳。语速适中，句尾收住。"
    args.output.mkdir(parents=True, exist_ok=True)
    model = load_model(str(model_path))
    for i,(stem,role,text) in enumerate(requested_takes(read_script())):
        if role != "reader":
            continue
        mx.random.seed(815 + i)
        results = list(model.generate(text=text, voice="uncle_fu", instruct=style, lang_code="chinese",
                                      temperature=.55, top_k=28, top_p=.91, max_tokens=230,
                                      repetition_penalty=1.08))
        samples = np.concatenate([np.asarray(item.audio).reshape(-1) for item in results]).astype("<f4")
        with tempfile.TemporaryDirectory(dir=args.output) as tmp:
            path = Path(tmp) / "pcm.wav"
            ff("-f", "f32le", "-ar", results[0].sample_rate, "-ac", 1, "-i", "pipe:0",
               "-ar", RATE, "-c:a", "pcm_s16le", path, input=samples.tobytes())
            take = trimmed(pcm(path))
            save_pcm(args.output / (stem + ".wav"), take)
        print(f"{stem} {len(take)/RATE:.2f}s", flush=True)


if __name__ == "__main__":
    main()
