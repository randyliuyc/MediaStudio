"""只重录最终剪辑选用的四个组合。由 scripts/build.py uncle 调用。"""
import hashlib
import json
import os
from pathlib import Path
import sys

os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
model = Path(sys.argv[1]).resolve()
hashes = Path(__file__).resolve().parents[2] / "授权记录/model-hashes.log"
for entry in hashes.read_text().splitlines():
    name, expected, _ = entry.split()
    path = model / Path(name).relative_to("model")
    if not path.is_file():
        raise SystemExit("缺少本地模型，请按 README 获取固定版本。")
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise SystemExit("权重校验失败，已停止。")

from mlx_audio.tts.utils import load_model
import mlx.core as mx
import numpy as np
from scipy.io.wavfile import write

synth = load_model(str(model))
cues = json.loads(Path("../cue.json").read_text())
style = "用平静自然的低音，正常偏快语速读出下面这段话，温和、松弛，声音低而稳，情绪平淡一些。"
groups = [(9, 219, range(4)), (16, 211, range(4, 12)),
          (17, 219, range(10, 18)), (12, 152, [16, 17, 0])]
for group, seed, indices in groups:
    text = "".join(cues[i][2] for i in indices)
    text = text.replace("瓶颈", "瓶井").replace("镂空", "漏空").replace("那个心。", "那个“心”。")
    text = text.replace("。怎么", "，怎么").replace("。外瓶", "，外瓶")
    mx.random.seed(seed + group)
    chunks = []
    for result in synth.generate(text=text, voice="uncle_fu", instruct=style, lang_code="chinese",
                                 temperature=.68, top_k=40, top_p=.92, max_tokens=380,
                                 repetition_penalty=1.05):
        chunks.append(np.asarray(result.audio).reshape(-1))
    write(f"G{group}-{seed}.wav", result.sample_rate, np.concatenate(chunks).astype("float32"))
    mx.clear_cache()
