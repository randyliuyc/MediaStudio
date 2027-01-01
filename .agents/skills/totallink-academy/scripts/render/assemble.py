from pathlib import Path
import os
import numpy as np, soundfile as sf, json, sys, re, subprocess, math
from scipy import signal
sys.path.insert(0, str(Path(__file__).resolve().parent))
import audio_engine as ae
code='ERP-SCH-001'
dest=Path(code)
stems=dest/'分轨'
lines=Path('lines.txt').read_text().strip().split('\n\n')
text=[l for ch in lines for l in ch.splitlines()]
narration=Path(os.environ.get('ACADEMY_NARRATION','/Users/liuyongchao/Library/Application Support/MediaStudio/PrivateMedia/培训教材音色-Veritas仓库拣货-20261230-v01/试听/复用-20261231-173528-FquECO2K/自定义-AI合成.wav'))
audio,sr=sf.read(narration)
if audio.ndim>1:audio=audio.mean(axis=1)
active=np.flatnonzero(abs(audio)>2e-5)
cuts=np.where(np.diff(active)>sr*1.15)[0]
assert len(cuts)==len(text)-1,len(cuts)
parts=np.split(active,cuts+1)
segments,chapters,subtitles=[],[],[]
t=0.85
rate=ae.SR
for i,indices in enumerate(parts):
    segment=audio[max(0,indices[0]-960):indices[-1]+960]
    if Path(f'fix/{i+1}.wav').exists():
        segment,_=sf.read(f'fix/{i+1}.wav')
    segment=signal.resample_poly(segment,rate,sr)
    segment=signal.sosfiltfilt(signal.butter(2,80,fs=rate,btype='highpass',output='sos'),segment)
    segment=segment*(.145/np.sqrt(np.mean(segment**2)))
    segment=np.tanh(segment*1.12)*.86
    segment[:300]*=np.linspace(0,1,300)
    segment[-300:]*=np.linspace(1,0,300)
    segments.append(segment.astype('float32'))
times=[]
for ch,paragraph in enumerate(lines):
    chapters.append(round(t-.3,3))
    for j,phrase in enumerate(paragraph.splitlines()):
        i=len(times)
        seg=segments[i]
        end=t+len(seg)/rate
        times.append([round(t,3),round(end,3)])
        cues=ae.split_into_sub_cues(phrase,seg,t)
        for a,b,words in cues:
            subtitles.append([round(a,3),round(b,3),words])
        gap=1.5 if j+1==len(paragraph.splitlines()) else .56
        if i in [11,17,24,30,34,41,48,53,62,69,74,80,82]: gap=1.9
        t=end+gap
total=math.ceil((end+2.48)*25)/25
chapters[0]=0
timeline=dict(chapters=chapters,times=times,total=total,cues=subtitles)
Path('timeline.json').write_text(json.dumps(timeline,ensure_ascii=False,indent=1))
print(total,chapters,len(subtitles),flush=True)
ae.write_srt(subtitles,dest/f'{code}.srt')
samples=round(total*rate)
vo=np.zeros(samples,np.float32)
sfx=np.zeros_like(vo)
env=np.ones(round(total*100)+1)
for i,(t,e) in enumerate(times):
    start=round(t*rate)
    seg=segments[i]
    vo[start:start+len(seg)]=seg
    env[max(0,int(t*100)-21):int(e*100)+33]=.6
    if i in [0,6,10,12,18,21,25,30,31,33,36,39,42,49,55,63,68,70,75,81]:
        sound=ae.synth_sfx_event('success' if i in (30,33,68) else 'chime' if i==0 else 'warn' if i==55 else 'pop')
        start=max(0,start-8900)
        sfx[start:start+len(sound)]=sound*.4
window=np.hanning(40)
env=np.convolve(env,window/window.sum(),mode='same')
bg=ae.synth_underscore(total,bpm=88,seed=2961)[:samples].astype('float32')
bg*=.046/np.sqrt(np.mean(bg**2))
for a in range(0,samples,rate):
    b=min(samples,a+rate)
    bg[a:b]*=np.interp(np.arange(a,b),np.arange(len(env))*480,env)[:,None]
mix=vo[:,None]+bg+sfx[:,None]
mix=np.clip(mix,-.79,.79)
for name,data in [('vo',vo),('bgm',bg),('sfx',sfx),('mix',mix)]:
    sf.write(stems/(name+'.wav'),data,rate,subtype='PCM_24')
print('mix ready',flush=True)
