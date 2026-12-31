from sources import *
import subprocess as sp,av,json
from scipy.signal import resample_poly,butter,sosfiltfilt
approved=ASSETS/'主题'
r5=stem
def ir(s):return round(s*R)
def env(a,b):return (.5-.5*np.cos(np.linspace(0,np.pi,b-a)))[:,None]
spans=[(25.7,61.9),(183.405,190.405),(391.70,397.53)]
def mix():
 m=read(F/'复建/R10.wav')
 a,b=ir(27),ir(59)
 assert np.array_equal(m[a:b],read(approved/'原版·混合.wav'))
 assert np.array_equal(read(approved/'原版·音乐.wav'),read(stem/'音乐.wav',a,b))
 t,u=ir(25.7),ir(61.9)
 m[t:a]-=read(stem/'音乐.wav',t,a)*env(t,a)
 m[a:b]=read(approved/'02·混合.wav')
 m[b:u]-=read(stem/'音乐.wav',b,u)*(1-env(b,u))
 assert abs(m[a:b]-read(approved/'02·音乐.wav')-read(approved/'无乐底轨.wav')).max()<2e-7
 a,b=ir(54.10),ir(57.03)
 tone=read(stem/'环境.wav',a,b)
 tone*=10**((-55.5-db(tone))/20)
 tone[:ir(1.25)]*=env(0,ir(1.25));tone[-ir(.78):]*=env(0,ir(.78))[::-1]
 sf.write(D/'衔接底声.wav',tone,R,subtype='PCM_24')
 m[a:b]+=tone
 a,b=map(ir,spans[1])
 bg=read(r5/'46·局部无旧词底声.wav')
 voice=read(r5/'46·对时旁白A.wav')
 old=read(stem/'R07底轨.wav',a,b)
 z=old-bg;z[8160:8160+len(voice)]-=voice
 print('verified old A residual dB',db(z));assert db(z)<-90
 m[a:b]+=bg-old
 y,s=sf.read(stem/'46-1750.wav')
 y=resample_poly(y[int(.34*s):],2,1)
 y=sosfiltfilt(butter(2,63,btype='highpass',fs=R,output='sos'),y)
 y=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-f','f64le','-ac','1','-ar','48000','-i','-','-af','atempo=1.052','-f','f32le','-'],input=y.tobytes()),dtype=np.float32).copy()
 y[:480]*=env(0,480).ravel();y[-960:]*=env(0,960).ravel()[::-1];y*=10**((-21.75-db(y))/20)
 x=ir(183.59)
 m[x:x+len(y)]+=y[:,None];assert x+len(y)<ir(190.25)
 print('order',x/R,(x+len(y))/R,db(y),abs(y).max())
 sf.write(D/'A/46-cut.wav',y,R,subtype='PCM_24')
 a,b=map(ir,spans[2])
 p=stem/'停工新增旁白A·对时.wav'
 v=read(p,a-135*1600,b-135*1600)
 assert db(v-read(stem/'R07底轨.wav',a,b))<-56
 gd=np.interp(np.arange(a,b)/R,[391.70,391.81,394.34,394.53,397.38,397.53],[0,5.2,5.2,4.2,4.2,0])
 m[a:b]+=v*(10**(gd[:,None]/20)-1)
 assert abs(m).max()<.995;print('peak',abs(m).max())
 sf.write(D/'R11.wav',m,R,subtype='PCM_24')
 sp.run(['ffmpeg','-nostdin','-y','-loglevel','error','-i',str(D/'R11.wav'),'-c:a','aac','-b:a','320k','-movie_timescale','240000',str(D/'r.m4a')],check=True)
 with av.open(str(next(F.glob('*·1080p.mp4')))) as o,av.open(str(D/'r.m4a')) as r,av.open(str(D/'audio.m4a'),'w',options={'movie_timescale':'240000'}) as mux:
    out=mux.add_stream_from_template(o.streams.audio[0]);changed=cnt=0
    for p,q in zip(o.demux(audio=0),r.demux(audio=0),strict=True):
        if not p.size:continue
        assert (p.pts,p.dts,p.duration,p.time_base)==(q.pts,q.dts,q.duration,q.time_base)
        switch=any(a-.10<=p.pts/R<=b+.10 for a,b in spans)
        outpkt=q if switch else p;outpkt.stream=out;mux.mux(outpkt);cnt+=1;changed+=int(switch)
    print(cnt,changed,flush=True)
if __name__=='__main__':mix()
