"""离线渲染独立简体预览。复用原画面逻辑和已定版的龙三叔 AAC，不覆盖交付件。"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import quote, unquote
from PIL import ImageDraw, PngImagePlugin

EP = Path(__file__).resolve().parents[1]
SERIES = '古物里的智慧'
TITLE = '瓷瓶里的鱼为什么会游？'
NAME = f'{SERIES}-第一集-{TITLE[:-1]}-龙三叔版-简体预览'
MEDIA = f'《{SERIES}》第一集《{TITLE}》｜龙三叔版·简体预览'
CREDIT = '国立故宫博物院，台北'
ARTIST = '党若洪'
OBJECT = '霁青描金游鱼转心瓶'
BASE = EP.parents[2] / 'build'
BASE.mkdir(exist_ok=True)
WORK = Path(tempfile.mkdtemp(prefix='ep001-sc-', dir=BASE))
print(WORK, flush=True)
os.chdir(WORK)
Path('npm.png').symlink_to(EP/'原始素材/npm.png')
Path('cue.json').symlink_to(EP/'文案/cue.json')
import film

# 原画面中的字体索引必须解析为简体字形，防止系统字体更新后误选其他地区。
draw = film.txt
bounds = {}
seen = []
def simplified(im, x, y, s, z, col=film.ivory, f=7, anchor='mm', sw=0):
    if s == '古物是怎么做出来的':
        s = SERIES if z == 43 else SERIES + '  ·  第一集'
    if s == '瓷瓶里的鱼会游？':
        s, z = TITLE, 84
    s = (s.replace('霽青描金游魚轉心瓶', OBJECT)
          .replace('國立故宮博物院，臺北', CREDIT).replace('黨若洪', ARTIST))
    # 照片推近时金纹会经过标题下方。仅给叠字加细深色描边。
    if y in (106, 1467, 1520):
        sw = 1
    elif y in (234, 250):
        sw = 2
    font = film.ft(z, f)
    family, style = font.getname()
    assert family in ('PingFang SC', 'Songti SC'), (family, style)
    key = (s, family, style, z, x, y)
    if key not in bounds:
        rect = ImageDraw.Draw(im).textbbox((x, y), s, font=font, anchor=anchor, stroke_width=sw)
        assert 48 <= rect[0] < rect[2] <= 1032 and 48 <= rect[1] < rect[3] <= 1872, (s,rect)
        bounds[key] = rect
    seen.append((y, s))
    draw(im, x, y, s, z, col, f, anchor, sw)
film.txt = simplified

info = PngImagePlugin.PngInfo()
info.add_itxt('Title', MEDIA)
info.add_itxt('Description', f'清乾隆《{OBJECT}》｜{CREDIT}，摄影：{ARTIST}。原图 CC BY 4.0，裁切、色彩转换、渐变及标注。')
film.cover().save(NAME+'-封面.png', pnginfo=info)
assert (128,SERIES) in seen and (326,TITLE) in seen
source = (EP/'成片/发布配文.txt').read_text()
links = [row.split()[-1] for row in source.splitlines() if 'https://' in row]
assert len(links)==4
url = quote(links[1],safe=':/')
assert unquote(url)==links[1]
copy = f"""《{SERIES}》第一集｜{TITLE}

盯住瓶身上的小窗。鱼头先探出来，鱼尾最后才消失。轻轻转动瓶颈，画着金鱼和水草的内胆就跟着转，外瓶却一动不动。

清乾隆《{OBJECT}》
馆藏与图像：{CREDIT}（www.npm.gov.tw）
摄影：{ARTIST}（据原图署名，姓名与馆名以简体呈现）
原图许可：CC BY 4.0
馆藏照片经色彩空间转换、缩放裁切、推拉、局部边缘延展，叠加渐变、文字与指示线。结构动画为讲解示意。旁白由 AI 合成，音色为龙三叔。

藏品与说明 {links[0]}
图片转载页 {url}
馆方授权说明 {links[2]}
许可 {links[3]}
"""
Path(NAME+'-发布配文.txt').write_text(copy)
srt = (EP/'文案/字幕.srt').read_text()
def millis(s):
    h,m,t = s.split(':')
    return (int(h)*3600+int(m)*60)*1000 + int(t.replace(',',''))
captions = []
for block in srt.strip().split('\n\n'):
    _, period, text = block.splitlines()
    start, end = map(millis,period.split(' --> '))
    captions.append((start,end,text))
assert len(captions)==18

original = EP/'成片/瓷瓶里的鱼为什么会游-龙三叔版.mp4'
command = ['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','25',
           '-i','-','-i',str(original),'-map','0:v:0','-map','1:a:0','-map_metadata','-1',
           '-metadata','title='+MEDIA,'-metadata:s:a:0','language=zho',
           '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
           '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
           '-c:v','libx264','-crf','16','-preset','veryfast','-threads','5',
           '-c:a','copy','-movflags','+faststart',NAME+'.mp4']
with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
    for k in range(1125):
        seen.clear()
        frame = film.frame(k/25)
        assert (106,SERIES+'  ·  第一集') in seen
        assert [s for y,s in seen if y==1607]==[s for a,b,s in captions if a<=k*40<b]
        if k<118:
            assert (250,TITLE) in seen
        if k>=993:
            assert any(CREDIT in s and ARTIST in s for y,s in seen)
            assert any(OBJECT in s for y,s in seen)
        proc.stdin.write(frame.tobytes())
        if k%200==0:
            print(k,flush=True)
    proc.stdin.close()
    if proc.wait():
        raise SystemExit('视频渲染失败')
rows = [dict(text=s,font=family+' '+style,size=z,box=rect)
        for (s,family,style,z,x,y),rect in bounds.items()]
Path('文字边界.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
print('1125 帧系列名和字幕逐帧核对通过。',len(rows),'组文字均有至少 48 像素边距。')
