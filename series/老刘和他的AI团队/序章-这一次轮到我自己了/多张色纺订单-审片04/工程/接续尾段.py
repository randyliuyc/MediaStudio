"""在上一轮母版的闭合 GOP 处接入新尾段，检查前段视频逐包未变。"""
import json
from pathlib import Path
import subprocess

from 制作04 import AUDIO, ASSETS, FPS, NAME, OUT, QA, WORK, base, ff
from 组合画面 import assemble_swift

STAGING = WORK/"片尾接续"
MASTER = OUT/(NAME+"·04·母版.mp4")
MIX = AUDIO/(base.STEMS[3]+".wav")


def packets(path):
    result = subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_packets",
                                      "-show_entries","packet=pts,dts,duration,flags,size,data_hash",
                                      "-show_data_hash","sha256","-of","json",path])
    return json.loads(result)["packets"]


def prefix(path, onset):
    original = packets(path)
    flags = (int(row["pts"]) for row in original if row["flags"].startswith("K"))
    point = max(p for p in flags if p <= onset*512)
    at = point//512
    assert point == at*512
    target = STAGING/"prefix-master.mp4"
    ff("-i",path,"-map","0:v","-frames:v",at,"-c:v","copy",target)
    checked = packets(target)
    assert len(checked) == at and checked == original[:at]
    return target, at, checked


def render_master(num_frames, begin):
    renderer = STAGING/"renderer"
    source = STAGING/"画面.swift"
    assemble_swift(source)
    base.call("swiftc","-O","-module-cache-path",WORK/"swift-cache",source,"-o",renderer)
    target = STAGING/f"tail-master-{begin}.mp4"
    with subprocess.Popen([renderer,AUDIO/"时间轴.json",ASSETS,ASSETS,*map(str,range(begin,num_frames))],
                          stdout=subprocess.PIPE) as producer:
        ff("-f","rawvideo","-pixel_format","bgra","-video_size","1920x1080","-framerate",FPS,
           "-thread_queue_size",8,"-i","pipe:0","-an","-vf","scale=out_color_matrix=bt709:out_range=tv,setsar=1",
           "-c:v","libx264","-preset","veryfast","-threads",6,"-crf",16,"-maxrate","9500k","-bufsize","17000k",
           "-profile:v","high","-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709",
           "-color_trc","bt709",target,stdin=producer.stdout)
        producer.stdout.close()
        assert producer.wait() == 0
    return target


def quote(path):
    return "'" + str(path).replace("'","'\\''") + "'"


def join(first, first_frames, tail, original, num_frames):
    filelist = STAGING/"master.txt"
    filelist.write_text(f"file {quote(first)}\nduration {first_frames/FPS:.9f}\nfile {quote(tail)}\n")
    pending = STAGING/"new-master.mp4"
    ff("-f","concat","-auto_convert",0,"-safe",0,"-i",filelist,"-i",MIX,
       "-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",pending)
    video = packets(pending)
    assert len(video) == num_frames
    for row,before in zip(video,original):
        assert all(row[key] == before[key] for key in ("pts","dts","duration","flags","data_hash"))
    assert sorted(int(row["pts"]) for row in video) == list(range(0,num_frames*512,512))
    base.call("ffmpeg","-v","error","-xerror","-nostdin","-i",pending,"-map","0:v","-map","0:a",
              "-f","null","-")
    return pending


def main():
    STAGING.mkdir(exist_ok=True)
    timeline = json.loads((AUDIO/"时间轴.json").read_text())
    onset = timeline["sections"][21]["start"]
    master, at, master_packets = prefix(MASTER,onset)
    frames = timeline["frames"]
    tail = render_master(frames,at)
    final_master = join(master,at,tail,master_packets,frames)
    final_master.replace(MASTER)
    # 审片从接续后的母版整体压制，保持单一 avc1 参数集以兼容 Mac 播放。
    (QA/"片尾接续核对.json").write_text(json.dumps({
        "母版前段逐包相同帧数":at,"母版接续时间":at/FPS,"最终帧数":frames,
        "第22段开始":onset/FPS,"审片制作":"由已接续母版整体压制",
    },ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
