from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
import json, subprocess, math, sys, os, shutil
sys.path.insert(0, str(Path(__file__).resolve().parent))
import audio_engine as ae
timeline=json.loads(Path('timeline.json').read_text())
code='ERP-SCH-001'
dest=Path(code)
speeches=timeline['times']
cues=timeline['cues']
for item in cues:
    words=''.join(item[2]).strip()
    if len(words)<=28:item[2]=[words]
    if words.startswith('本节课讲解'): item[2]=['本节课讲解 TotalLINK Suite 排程功能的基本逻辑。']
    if len(words)>28:print('review',item,flush=True)
compact=lambda s:''.join(s.split())
assert compact(''.join(''.join(c[2]) for c in cues))==compact(Path('lines.txt').read_text())
ae.write_srt(cues,dest/f'{code}.srt')
Path('timeline.json').write_text(json.dumps(timeline,ensure_ascii=False,indent=1))
framecount=round(timeline['total']*25)
FONTS=Path(os.environ.get('ACADEMY_FONTS_DIR','/Users/liuyongchao/Library/Application Support/MediaStudio/PrivateMedia/internal-selects/TotalLINK Suite 操作培训/字体/思源黑体CN'))
font=ImageFont.truetype(str(FONTS/'shs-m.otf'),42)
# R03 unified floating caption pill (same look as CSP R03: rgba(14,36,49,.91), radius 16, padding 14x36, bottom 34)
SUB_LINE=round(42*1.34)
SUB_PAD_X,SUB_PAD_Y,SUB_BOTTOM,SUB_RADIUS=36,14,34,16
SUB_BG=(14,36,49,232)
Image.open('frames/0.png').convert('RGB').save(dest/'封面.jpg',quality=94)
assets=Path('animation')
assets.mkdir(exist_ok=True)
shots={}
starts=[0]+[round((start-.32)*25) for start,end in speeches[1:]]
for i,frame in enumerate(starts):
    if i:
        for step in range(8):
            path=assets/f'{i}_{step}.png'
            assert path.exists()
            shots[frame+step]=str(path)
    shots[frame+8 if i else 0]=f'frames/{i}.png'
print('visuals ready',flush=True)
def manifest(name,events):
    frames=sorted(events)
    with open(name,'w') as out:
        for f,next_f in zip(frames,frames[1:]+[framecount]):
            out.write(f"file '{events[f]}'\nduration {(next_f-f)/25:.3f}\n")
        out.write(f"file '{events[frames[-1]]}'\n")
manifest('master.ffconcat',shots)
subshots=shots.copy()
for idx,(a,b,lines) in enumerate(cues):
    lo=round(a*25)
    hi=round(b*25)
    source=max(f for f in shots if f<=lo)
    assert not any(lo<f<hi for f in shots),(lo,hi,source)
    img=Image.open(shots[source]).convert('RGB')
    probe=ImageDraw.Draw(img)
    widths=[probe.textlength(line.strip(),font=font) for line in lines]
    assert max(widths) <= 1508,(lines,max(widths))
    pill_w=round(max(max(widths),120)+2*SUB_PAD_X)
    pill_h=2*SUB_PAD_Y+SUB_LINE*len(lines)
    pill_top=1080-SUB_BOTTOM-pill_h
    pill_left=round((1920-pill_w)/2)
    overlay=Image.new('RGBA',img.size,(0,0,0,0))
    ImageDraw.Draw(overlay).rounded_rectangle([pill_left,pill_top,pill_left+pill_w,1080-SUB_BOTTOM],radius=SUB_RADIUS,fill=SUB_BG)
    img=Image.alpha_composite(img.convert('RGBA'),overlay).convert('RGB')
    draw=ImageDraw.Draw(img)
    center_y=pill_top+SUB_PAD_Y+SUB_LINE*len(lines)/2
    for j,line in enumerate(lines):
        draw.text((960,round(center_y+(j-(len(lines)-1)/2)*SUB_LINE)),line.strip(),font=font,fill='white',anchor='mm')
    path=assets/f's{idx}.png'
    img.save(path,compress_level=2)
    subshots[lo]=str(path)
    if hi not in subshots:subshots[hi]=shots[source]
manifest('player.ffconcat',subshots)
def encode(manifest,filename):
    args=['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i',manifest,
          '-i',str(dest/'分轨/mix.wav'),'-vf','fps=25,scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p',
          '-t',str(timeline['total']),'-c:v','libx264','-threads','5','-preset','veryfast','-crf','16','-profile:v','high','-level','4.1',
          '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
          '-af','volume=-1.6dB','-c:a','aac','-b:a','160k','-ar','48000','-ac','2','-movflags','+faststart',str(dest/filename)]
    return subprocess.Popen(args)
jobs=[encode('master.ffconcat',code+'-master.mp4'),encode('player.ffconcat',code+'.mp4')]
assert [job.wait() for job in jobs]==[0,0]
print('encodes ready',flush=True)
