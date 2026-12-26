"""局部替换已有声源。保留补丁区外的 PCM，复用两份成片的 H.264 碼流。"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import wave

import numpy as np

VERSION=Path(__file__).resolve().parents[1]
REV=VERSION.parent/"多张色纺订单-读音校订版"
PRIVATE=VERSION/"work"
AUDIO=PRIVATE/"配音"
QA=PRIVATE/"验片"
OUT=PRIVATE/"成片"
SOURCE_AUDIO=REV/"work/配音"
SOURCE_OUT=REV/"work/成片"
RATE=48000
TITLE="这一次，轮到我自己了"
FILTER="highpass=f=48,acompressor=threshold=0.16:ratio=2:attack=12:release=110"
EDITS=(
    ("第 5 条旁白",18.363,22.066,"带前文-1.wav",2.427,5.178,.90,1.0,18.363),
    ("团队做软件",47.296,47.800,None,303.441,303.829,.96,.80,47.296),
    ("管理软件",339.937,340.437,None,303.441,303.829,.96,.74,339.937),
)

def ff(*arguments,input=None):
    return subprocess.run(["ffmpeg","-hide_banner","-v","error","-nostdin","-y",*map(str,arguments)],
                          input=input,check=True,stdout=subprocess.PIPE).stdout


def samples(seconds):
    return round(seconds*RATE)


def read_mono(path):
    with wave.open(str(path),"rb") as track:
        assert (track.getnchannels(),track.getsampwidth(),track.getframerate())==(1,2,RATE)
        return np.frombuffer(track.readframes(track.getnframes()),dtype="<i2").copy()


def write_mono(path,data):
    with wave.open(str(path),"wb") as track:
        track.setparams((1,2,RATE,0,"NONE","not compressed"))
        track.writeframes(data.astype("<i2").tobytes())


def f32_filter(data,filters):
    raw=ff("-f","f32le","-ar",RATE,"-ac",1,"-i","pipe:0","-af",filters,
           "-ac",1,"-f","f32le","pipe:1",input=data.astype("<f4").tobytes())
    return np.frombuffer(raw,dtype="<f4")


def raised(length):
    return np.sin(np.linspace(0,np.pi/2,length,dtype=np.float64))**2


def db_gain(old,new):
    """以相同处理链复算原轨的局部声级，恢复原混音已使用的统一增益。"""
    a,b=samples(108),samples(113)
    transient=samples(2)
    dry=f32_filter(old[a-transient:b],FILTER)[transient:].astype(np.float64)
    wet=new[a:b,0].astype(np.float64)/(2**31)
    factor=np.dot(dry,wet)/np.dot(dry,dry)
    assert factor>0
    gain=round(20*np.log10(factor),2)
    reference=dry*10**(gain/20)
    error=np.sqrt(np.mean((reference-wet)**2))
    assert error<.00012,error
    return gain,error


def prepare(original):
    revised=original.copy()
    ledger=[]
    for label,start,end,file,cut_in,cut_out,tempo,volume,at in EDITS:
        asset=read_mono(AUDIO/file) if file else original
        source=asset[samples(cut_in):samples(cut_out)]
        replacement=f32_filter(source/32768,f"atempo={tempo:.3f}")*32768*volume
        left,right,offset=map(samples,(start,end,at))
        patch=np.zeros(right-left,dtype=np.float64)
        assert offset+len(replacement)<=right
        patch[offset-left:offset-left+len(replacement)]=replacement
        # 两侧以短窗接到旧轨，避免相邻音节边界出现点击。
        n=min(samples(.016),len(patch)//2)
        curve=raised(n)
        patch[:n]=original[left:left+n]*(1-curve)+patch[:n]*curve
        patch[-n:]=patch[-n:]*curve[::-1]+original[right-n:right]*(1-curve[::-1])
        assert np.max(np.abs(patch))<32767
        revised[left:right]=np.rint(patch).astype("<i2")
        evidence={ "name":label,"start":start,"end":end,"first_sample":left,"past_last_sample":right,
                   "source":file or "校订版 Serena 干声", "source_window":[cut_in,cut_out],
                   "tempo":tempo,"placed_start":at,"placed_end":(offset+len(replacement))/RATE}
        ledger.append(evidence)
    return revised,ledger


def read_mix(path):
    audio=ff("-i",path,"-vn","-c:a","pcm_s32le","-f","s32le","pipe:1")
    return np.frombuffer(audio,dtype="<i4").reshape(-1,2)


def patch_mix(old_mix,old_dry,new_dry,actor,ambience,ledger):
    other=(actor.astype(np.float32)+ambience.astype(np.float32))/32768
    old=old_dry.astype(np.float32)/32768+other
    new=new_dry.astype(np.float32)/32768+other
    gain,cal_error=db_gain(old,old_mix)
    output=old_mix.copy()
    tail=samples(.055)
    warm=samples(1.6)
    for patch in ledger:
        left,right=patch["first_sample"],patch["past_last_sample"]
        begin=max(0,left-warm)
        # 保持输入原有时间轴，只在对应窗内加入经过同一动态链的净变化。
        before=f32_filter(old[begin:right+tail],FILTER)[left-begin:right-begin]
        after=f32_filter(new[begin:right+tail],FILTER)[left-begin:right-begin]
        correction=(after-before).astype(np.float64)*10**(gain/20)*(2**31)
        curve=raised(samples(.008))
        correction[:len(curve)]*=curve
        correction[-len(curve):]*=curve[::-1]
        # 24 位有符号量化，保持未修改样本逐位一致。
        correction=np.rint(correction/256).astype(np.int64)*256
        value=old_mix[left:right,:].astype(np.int64)+correction[:,None]
        assert np.max(np.abs(value))<2**31
        output[left:right,:]=value.astype("<i4")
    return output,gain,cal_error


def unchanged(original,revised,ledger):
    last=0
    for item in [*ledger,{"first_sample":len(original),"past_last_sample":len(original)}]:
        right=item["first_sample"]
        assert np.array_equal(original[last:right],revised[last:right]),(last,right)
        last=item["past_last_sample"]
    return len(original)-sum(p["past_last_sample"]-p["first_sample"] for p in ledger)


def build():
    original=read_mono(SOURCE_AUDIO/"纪录片旁白.wav")
    voice,ledger=prepare(original)
    stable=unchanged(original,voice,ledger)
    write_mono(AUDIO/"纪录片旁白.wav",voice)
    mix=read_mix(SOURCE_AUDIO/"混音.wav")
    foley=read_mono(SOURCE_AUDIO/"环境拟音.wav")
    reader=read_mono(SOURCE_AUDIO/"老刘原文临时代读.wav")
    for item in ledger:
        a,b=item["first_sample"],item["past_last_sample"]
        assert not np.any(reader[a:b])
    adjusted,gain,cal_error=patch_mix(mix,original,voice,reader,foley,ledger)
    output=AUDIO/"混音.wav"
    ff("-f","s32le","-ar",RATE,"-ac",2,"-i","pipe:0","-c:a","pcm_s24le",output,input=adjusted.tobytes())
    reopened=read_mix(output)
    stable_stereo=unchanged(mix,reopened,ledger)
    assert stable_stereo==stable and np.array_equal(adjusted,reopened)

    files={}
    for kind,rate,extra in (("母版","192k",[]),("审片","96k",["-af","volume=-0.85dB"])):
        ref=SOURCE_OUT/f"{TITLE}·{kind}.mp4"
        final=OUT/f"{TITLE}·序章·{kind}03.mp4"
        temp=OUT/f"{kind}.partial.mp4"
        ff("-i",ref,"-i",output,"-map","0:v:0","-map","1:a:0","-c:v","copy",*extra,
           "-c:a","aac","-b:a",rate,"-movflags","+faststart",temp)
        if kind=="审片" and temp.stat().st_size>=43_000_000:
            raise ValueError("审片版必须低于 43 MB")
        temp.replace(final)
        files[kind]=str(final)
    srt=SOURCE_OUT/f"{TITLE}.srt"
    shutil.copyfile(srt,OUT/f"{TITLE}·序章·03.srt")
    shutil.copyfile(SOURCE_AUDIO/"时间轴.json",AUDIO/"时间轴.json")
    evidence=dict(edits=ledger,common_samples_each_channel=stable, total_samples=len(original),
                  old_gain_db=gain,calibration_error=cal_error,movies=files,
                  source_subtitle_sha256=hashlib.sha256(srt.read_bytes()).hexdigest())
    (QA/"补丁边界与声轨核对.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2))
    print(json.dumps(evidence,ensure_ascii=False,indent=2))


def main():
    for path in (AUDIO,QA,OUT):
        path.mkdir(parents=True,exist_ok=True)
    build()


if __name__=="__main__":
    main()
