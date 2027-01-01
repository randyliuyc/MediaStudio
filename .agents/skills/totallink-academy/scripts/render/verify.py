import json, subprocess, hashlib, re
from pathlib import Path
import os
from PIL import Image, ImageFont, ImageOps
FONTS=Path(os.environ.get('ACADEMY_FONTS_DIR','/Users/liuyongchao/Library/Application Support/MediaStudio/PrivateMedia/internal-selects/TotalLINK Suite 操作培训/字体/思源黑体CN'))
import numpy as np
from concurrent.futures import ThreadPoolExecutor
code='ERP-SCH-001'
meta=json.loads(Path('timeline.json').read_text())
root=Path(code)
def run(*args):
    return subprocess.check_output(args)
def verify(file):
    fdata=json.loads(run('ffprobe','-v','error','-show_streams','-of','json',file))
    video,audio=fdata['streams']
    assert (video['codec_name'],video['width'],video['height'],video['pix_fmt'],video['avg_frame_rate'],video['color_space'])==('h264',1920,1080,'yuv420p','25/1','bt709')
    assert abs(float(video['duration'])-meta['total'])<.06
    assert audio['sample_rate']=='48000' and audio['channels']==2
    encoded=file.read_bytes()
    assert encoded.index(b'moov')<encoded.index(b'mdat')
    run('ffmpeg','-v','error','-xerror','-err_detect','explode','-i',file,'-f','null','-')
    sound=run('ffmpeg','-v','error','-i',file,'-map','0:a','-c:a','pcm_s16le','-f','hash','-hash','sha256','-')
    return dict(frames=int(video['nb_frames']),seconds=video['duration'],audio=sound.decode().strip(),file=hashlib.sha256(encoded).hexdigest())
player=root/(code+'.mp4')
master=root/(code+'-master.mp4')
def levels():
    r=subprocess.run(['ffmpeg','-nostats','-hide_banner','-i',player,'-af','silencedetect=noise=-55dB:d=0.40,ebur128=peak=true','-f','null','-'],capture_output=True,text=True,check=True)
    summary=r.stderr.split('Summary:')[-1]
    print(summary[-530:])
    print([l for l in r.stderr.splitlines() if 'silence_' in l][:5])
    return dict(lufs=float(re.search('I:\\s+(-?[0-9.]+) LUFS',summary)[1]),peak=float(re.search('Peak:\\s+(-?[0-9.]+)',summary)[1]),gaps=r.stderr.count('silence_start'))
def lum(c):
    c=np.array(c)/255
    c=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
    return .05+np.dot(c,[.2126,.7152,.0722])
def sample():
    cues=meta['cues']
    ids=[round((a+b)*12.5) for a,b,_ in cues]
    sel='select='+ '+'.join(f'eq(n\\,{i})' for i in ids)
    proc=subprocess.Popen(['ffmpeg','-v','error','-i',player,'-vf',sel+',scale=960:540','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE)
    Path('decoded').mkdir(exist_ok=True)
    contrast=[]
    diffs=[]
    half=ImageFont.truetype(str(FONTS/'shs-m.otf'),21)
    for i,(a,b,lines) in enumerate(cues):
        frame=proc.stdout.read(960*540*3)
        img=Image.frombytes('RGB',(960,540),frame)
        pixels=np.asarray(img)
        # R03 floating caption pill geometry at half scale (960x540): padding 7x18, line 28, radius 8, bottom 17
        widths=[half.getlength(line.strip()) for line in lines]
        pw=round(max(max(widths),60)+36)
        ph=14+28*len(lines)
        top=540-17-ph
        left=round((960-pw)/2)
        bg=lum(pixels[top+6,left+6,:])
        inner=pixels[top+7:540-17-7,left+18:left+pw-18,:]
        fg=lum(inner.reshape(-1,3)[np.argmax(inner.sum(axis=2))])
        contrast.append(fg/bg)
        idx=max(j for j,(start,end) in enumerate(meta['times']) if start<(a+b)/2)
        original=Image.open(f'frames/{idx}.png').convert('RGB').resize((960,540))
        diffs.append(abs(pixels[:450].astype(float)-np.asarray(original)[:450]).mean())
        img.save(f'decoded/{idx}.png')
    assert proc.wait()==0
    print('min subtitle contrast',min(contrast),'max difference',max(diffs))
    assert min(contrast)>4.5 and max(diffs)<6
    return dict(contrast=min(contrast),count=len(ids),maxDifference=max(diffs))
with ThreadPoolExecutor(4) as pool:
    checks=[pool.submit(verify,player),pool.submit(verify,master),pool.submit(levels),pool.submit(sample)]
    first,second,sound,subs=[f.result() for f in checks]
assert first['audio']==second['audio']
print(first,second,sound,subs)
Path('verified.json').write_text(json.dumps(dict(player=first,master=second,sound=sound,captions=subs),indent=2))
