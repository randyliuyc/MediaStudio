from pathlib import Path
import sys, os
os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",HF_HOME=str(Path("work").resolve()))
from mlx_audio.tts.utils import load_model
import mlx.core as mx
import numpy as np
from scipy.io.wavfile import write
lines=[
"原来，离开了我的你，是这个样子的。",
"你上幼儿园的时候，恰好，弟弟出生了。",
"你在幼儿园的日子，我只能听家人和老师说一点儿，再自己想象。",
"直到那天，我终于走进了你的小世界。",
"你有了自己的朋友，做起游戏来，特别认真。",
"也会安安静静地坐着，听老师讲话。",
"在家里，那个说个不停的小话痨，怎么到了这儿，这么安静？",
"看你只吃了两口饭，我又忍不住拿起了勺子。",
"回家的路上，我甚至有些懊恼。你怎么就不像我呢？",
"走着走着，我突然觉得，是我错了。",
"你是你呀。你有自己的性格，也有自己的节奏。",
"宝贝，你慢慢长大。妈妈也慢慢学着，做你的妈妈。我们一起成长。"
]
m=load_model('/private/tmp/porcelain-fish-06232/male/model')
for arg in sys.argv[1:]:
 v,seed,idx=arg.split('-')
 for i in map(lambda x:int(x,16),idx):
  name=f'voice/{v}{seed}_{i}.wav'
  if Path(name).exists():continue
  mx.random.seed(int(seed)+i)
  note="轻轻带着笑意，有一点惊喜。" if i<6 else "有一点心疼，轻声自问。" if i<9 else "温柔释然，带着微笑。"
  style="年轻的妈妈，温暖柔和的中低音，标准普通话，像临睡前轻声和女儿说心里话，语速适中，松弛自然，亲切细腻。"+note
  if seed=="64":style="用温柔自然的普通话轻声说话，温暖的年轻妈妈，语调平实松弛，亲切，语速正常，连贯流畅。"+note
  if seed=="42":style="轻柔自然的普通话女声，语速适中，温暖平静，娓娓道来，带一点点气声，像在轻声读日记。"
  if seed=="31":style="年轻妈妈，温柔的普通话，平静亲切，声音轻柔自然，语气流畅，正常语速讲述。"
  for r in m.generate(text=lines[i],voice={'s':'serena','v':'vivian'}[v],instruct=style,lang_code='chinese',temperature=.64,top_k=40,top_p=.92,max_tokens=220,repetition_penalty=1.05):
   a=np.asarray(r.audio).reshape(-1)
   write(name,r.sample_rate,a.astype('float32'))
   print(name,len(a)/r.sample_rate,lines[i],flush=True)
  mx.clear_cache()
