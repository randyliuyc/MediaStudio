from render import *
from mix import spans,ir,approved
def ms(s):
 h,m,t,z=map(int,re.split("[:,]",s));return z+(t+60*m+3600*h)*1000
import itertools
from fontTools.ttLib import TTFont
import re
Q=P/'复审'
def hashfile(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def credits():
 for row in (F/'复审/交付.sha256').read_text().splitlines():
    key,n=row.split("  ",1)
    if Path(n).suffix in {'.srt','.mp4','.html'}:assert hashfile(F/n)==key
 rec=json.loads((ASSETS/'头像来源.json').read_text())
 seq=json.loads((ASSETS/'标题与关注提示.json').read_text())['九人合照']
 assert len(seq)==9
 for name in seq:
    assert hashfile(ASSETS/'头像'/(name+'.png'))==rec[name]['SHA256']
 logo=ASSETS/'totallink-logo.png'
 assert hashfile(logo)=='0b5c567c8a35ea9dcd8034f3aa79ded013857a76c3922adb9b1f93f6d67d8227'
 print("R10 双版与原字幕哈希、原标及九头像验证通过",seq)
 char=set(re.findall(r'[\u4e00-\u9fff，。？、【】《》·！]', ''.join(f.read_text() for f in [D/'scene.cpp',D/'plates.hpp',D/'fulltext.hpp',D/'yarn.hpp',D/'tech.hpp'])))
 assert len(list((ASSETS/'字体').glob('*.otf')))==4
 for path in (ASSETS/'字体').glob('*.otf'):
    font=TTFont(path);missing=char-set(map(chr,font.getBestCmap()))
    print(path.name,len(char),''.join(sorted(missing)) or '无缺字');assert not missing
 a=next(F.glob('*.srt')).read_text().strip().split('\n\n')
 b=(P/'序章·R11.srt').read_text().strip().split('\n\n')
 edits={n for n,(x,y) in enumerate(zip(a,b,strict=True),1) if x!=y}
 assert len(a)==116 and edits=={46}
 print('字幕逐条比对',sorted(edits))
 with (Q/'逐帧对应.csv').open('w',encoding='utf-8-sig') as out:
    cw=csv.writer(out);cw.writerow(['R10','R11','分秒帧30fps','画面','R11字幕编号'])
    sub=np.zeros(15045,int)
    for i,part in enumerate(b):
        rows=part.splitlines();a1,b1=[(ms(u)*30+999)//1000 for u in rows[1].split(' --> ')]
        sub[a1:b1]=i+1
    for k in range(15045):
        cw.writerow([k,k,f'{k//1800:02d}:{k//30%60:02d}:{k%30:02d}',next(('复绘' for x,y in draw if x<=k<y),'沿用'),sub[k] or ''])
def packets(f,media):
 with av.open(str(f)) as c:
    s=getattr(c.streams,media)[0]
    for p in c.demux(s):
        if p.size:yield p.pts,p.dts,p.duration,sig(p)
def checks(i):
 src=base[i];dst=files[i];ed=capture(i)[0]
 count=0;vchanged=0
 for n,(a,b) in enumerate(zip(packets(src,'video'),packets(dst,'video'),strict=True)):
    assert a[:3]==b[:3]==(1000*n,1000*n,1000),(i,n,a[:3],b[:3])
    if any(x<=n<z for x,y,z in ed):vchanged+=1
    else:assert a==b,n
    count+=1
 print(dst.name,'视频总帧',count,'重编码帧数',vchanged,'原样',count-vchanged)
 assert count==15045
 eq=diff=0
 for a,b,d in zip(packets(src,'audio'),packets(dst,'audio'),packets(D/'audio.m4a','audio'),strict=True):
    assert a[:3]==b[:3] and b==d
    if a==b:eq+=1
    else:
        assert any(x-.10<=b[0]/R<=y+.10 for x,y in spans)
        diff+=1
 print('AAC 原包',eq,'局部变更',diff)
 assert eq+diff==23509
 decoded=sp.check_output(['ffmpeg','-v','error','-xerror','-i',str(dst),'-vn','-f','f32le','-'])
 y=np.frombuffer(decoded,np.float32).reshape(-1,2)[:N]
 assert np.isfinite(y).all() and len(y)==N
 for s,e in [(25,62),(181,192),(386.5,404.6),(422,438)]:
    x=y[round(s*R):round(e*R)]
    levels=10*np.log10(1e-15+(x[:len(x)//4800*4800].reshape(-1,9600)**2).mean(1))
    print(s,e,'最小100ms RMS dBFS',round(float(levels.min()),2))
    assert levels.min()>-72
def main():
 credits()
 x=read(F/'复建/R10.wav');y=read(D/'R11.wav')
 last=0
 for s,e in spans:
    a,b=ir(s),ir(e);assert np.array_equal(x[last:a],y[last:a]);last=b
 assert np.array_equal(x[last:],y[last:])
 z=y[27*R:59*R].copy()
 z[ir(27.1):ir(30.03)]-=read(D/'衔接底声.wav')
 assert abs(z-read(approved/'02·混合.wav')).max()<2.5e-7
 assert abs(z-read(approved/'02·音乐.wav')-read(approved/'无乐底轨.wav')).max()<2e-7
 print('三处变更窗外 PCM 逐样本相同。去衔接环境声后与 02 试配 32 秒最大误差 <2.5e-7，减乐核无乐底轨通过')
 for j in range(2):checks(j)
if __name__=='__main__':main()
