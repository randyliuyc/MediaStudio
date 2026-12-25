from pathlib import Path
import json
import sys

import mlx.core as mx
import numpy as np
from mlx_audio.tts.utils import load_model
from scipy.io.wavfile import write

ROOT = Path(__file__).resolve().parent
WORK = ROOT / 'work'
WORK.mkdir(exist_ok=True)
MODEL = '/private/tmp/porcelain-fish-06232/male/model'
STYLE = {
    'serena': '标准普通话。平静、柔和，像在面对一位听众轻声讲解。正常说话的语速，停顿自然，数字清楚，句尾自然收住。',
    'vivian': '标准普通话。用沉稳、亲切的日常说话语气说明。语气轻松平实，不抬高音调，问句自然，数字读清，语句连贯。',
}
AUDITION = '两袋都写着每一百克。左边是二百三十九毫克，右边是三百五十四毫克。吃右边这袋五十克，钠就是一半，一百七十七毫克。'
BLOCKS = [(0, 2), (2, 4), (4, 6), (6, 7)]


def run():
    selector, *voices = sys.argv[1:]
    script = json.loads((ROOT / 'script.json').read_text())
    model = load_model(MODEL)
    for voice in voices:
        style = STYLE[voice]
        passages = [AUDITION] if selector == 'audition' else [
            ''.join(text for scene in script[begin:end] for text in scene) for begin, end in BLOCKS]
        for index, passage in enumerate(passages):
            dest = WORK / f'{selector}-{voice}-{index + 1}.wav'
            if dest.exists():
                continue
            mx.random.seed(1358 + index)
            spoken = passage.replace('‘', '').replace('’', '')
            chunks = list(model.generate(text=spoken, voice=voice, instruct=style, lang_code='chinese',
                                         temperature=.61, top_k=35, top_p=.88, max_tokens=660,
                                         repetition_penalty=1.06))
            data = np.concatenate([np.asarray(chunk.audio).reshape(-1) for chunk in chunks])
            assert len(data) > 0 and np.isfinite(data).all()
            write(dest, chunks[-1].sample_rate, data.astype('float32'))
            print(f'{dest.name} {len(data) / chunks[-1].sample_rate:.2f} 秒', flush=True)
            mx.clear_cache()


if __name__ == '__main__':
    run()
