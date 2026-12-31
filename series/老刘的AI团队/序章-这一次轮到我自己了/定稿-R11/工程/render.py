from sources import *
import av,json,sys,subprocess as sp,hashlib,csv,time
from pathlib import Path
from fractions import Fraction
import os
os.chdir(P)
draw=[(0,113),(1075,1270),(1682,1982),(2029,2483),(2792,4046),(4046,5957),(6058,7567),(7567,8324),(8470,8587),(8587,8815),(8815,9168),(9168,10249),(10249,11374),(11471,11608),(11688,11763),(11927,12122),(12122,12374),(12374,12662),(12824,12938),(13236,14083),(14083,14233)]
target=['1080p','Mac兼容1080p']
base=[next(F.glob('*·'+label+'.mp4')) for label in target]
files=[P/('序章·R11·'+label+'.mp4') for label in target]
work=D/'encoded';work.mkdir(exist_ok=True)
def frames(f,a,b):
 if b<=a:return
 with av.open(str(f)) as v:
    tr=v.streams.video[0];tr.thread_type='FRAME';tr.thread_count=3
    v.seek(round(a/(tr.time_base*30)),stream=tr)
    for fr in v.decode(tr):
        k=fr.pts*fr.time_base*30
        if k<a:continue
        if k>=b:break
        assert k==a and not fr.is_corrupt
        yield fr
        a+=1
    assert a==b
def capture(n):
 with av.open(str(base[n])) as v:
    tr=v.streams.video[0]
    keys=[int(p.pts*tr.time_base*30) for p in v.demux(video=0) if p.size and p.is_keyframe]+[15045]
    ed=[(a,b,min(next(k for k in keys if k>=b),draw[j+1][0] if j+1<len(draw) else 15045)) for j,(a,b) in enumerate(draw)]
    return ed,tr.codec_context.extradata
def graphics(a,b):
 if a in (11688,12122,8587):
    from screens import screen_frame
    for k in range(a,b):yield screen_frame(k)
 else:
    child=sp.Popen([str(D/'paint'),str(a),str(b)],stdout=sp.PIPE)
    for i in range(a,b):
        frame=child.stdout.read(1920*1080*4);assert len(frame)==1920*1080*4
        yield frame
    child.stdout.close();assert child.wait()==0
def path(t,a):return work/f'{t}-{a}.mp4'
def enc(t,a):
 args=['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgra','-s','1920x1080','-framerate','30','-i','-','-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-profile:v','main' if t else 'high','-level:v','4.1','-preset','veryfast','-bf','0','-g','60' if t else '90','-crf','13','-threads','4','-pix_fmt','yuv420p','-maxrate','34000k','-bufsize','34000k','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv','-tag:v','avc1','-video_track_timescale','30000','-movie_timescale','240000',str(path(t,a))]
 return sp.Popen(args,stdin=sp.PIPE)
def produce(indices):
 edges=[capture(t) for t in range(2)]
 for j in indices:
    a,b=draw[j];t0=time.time();procs=[enc(t,a) for t in range(2)]
    for buf in graphics(a,b):
        for p in procs:p.stdin.write(buf)
    for t,p in enumerate(procs):
        e=edges[t][0][j][2]
        for fr in frames(base[t],b,e):
            p.stdin.write(fr.reformat(format='bgra',src_colorspace='ITU709').to_ndarray().tobytes())
        p.stdin.close()
        assert p.wait()==0
        with av.open(str(path(t,a))) as src:
            tr=src.streams.video[0]
            assert tr.frames==e-a and tr.time_base==Fraction(1,30000)
            assert tr.codec_context.extradata==edges[t][1],(tr.codec_context.extradata.hex(),edges[t][1].hex())
    print('rendered',j,a,b,round(time.time()-t0,2),flush=True)
def sig(p):return hashlib.sha256(bytes(p)).digest()
def mux(t):
 edges,extra=capture(t)
 spans=dict((a,e) for a,b,e in edges)
 full=files[t]
 with av.open(str(base[t])) as src,av.open(str(D/'audio.m4a')) as ac,av.open(str(work/full.name),'w',options={'movflags':'+faststart','video_track_timescale':'30000','movie_timescale':'240000'}) as out:
    vo=out.add_stream_from_template(src.streams.video[0]);ao=out.add_stream_from_template(ac.streams.audio[0])
    out.metadata['title']='这一次，轮到我自己了 · 序章 R11'
    aud=iter(p for p in ac.demux(audio=0) if p.size)
    k=0;end=0;part=None
    for p in src.demux():
        if not p.size:continue
        if p.stream.type=='audio':
            q=next(aud);assert q.pts==p.pts and q.duration==p.duration and q.time_base==p.time_base
            q.stream=ao;out.mux(q)
        elif p.stream.type=='video':
            assert p.pts==p.dts==k*1000
            if k in spans:
                end=spans[k]
                part=av.open(str(path(t,k)));it=iter(q for q in part.demux(video=0) if q.size)
            if k<end:
                q=next(it);q.pts=q.dts=p.pts
                if k+1==end:part.close()
            else:
                q=p
                if k==end:assert q.is_keyframe
            q.stream=vo;out.mux(q);k+=1
    assert k==15045 and next(aud,None)==None
 with av.open(str(work/full.name)) as rd:
    assert rd.streams.video[0].frames==15045 and rd.streams.audio[0].duration==24072000
 print('done',t,edges,flush=True)
 (work/full.name).replace(full)
if __name__=='__main__':
 if sys.argv[1:2]!=['mux']:produce(list(map(int,sys.argv[1:])) or range(len(draw)))
 if not sys.argv[1:] or sys.argv[1]=='mux':
    for t in range(2):mux(t)
