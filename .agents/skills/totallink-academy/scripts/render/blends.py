from pathlib import Path
from PIL import Image
assets=Path("animation")
assets.mkdir(exist_ok=True)
for i in range(1,84):
    img=Image.open(f'frames/{i}.png').convert('RGB')
    if i:
        previous=Image.open(f'frames/{i-1}.png').convert('RGB')
        # Keep stationary text crisp while new values and focus highlights appear.
        for step in range(8):
            t=(step+1)/9
            weight=t*t*(3-2*t)
            current=Image.blend(previous,img,weight)
            path=assets/f'{i}_{step}.png'
            current.save(path,compress_level=2)
