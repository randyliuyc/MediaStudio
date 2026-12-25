from pathlib import Path
import numpy as np, subprocess as sp, json, sys
video=Path(__file__).parent/'再跳一个圈.mp4'
probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',video]))
v,a=probe['streams']
assert v['codec_name']=='h264' and v['pix_fmt']=='yuv420p' and a['codec_name']=='aac'
assert v['nb_frames']=='270' and abs(float(v['duration'])-float(a['duration']))<.015
print(v['width'],v['height'],v['r_frame_rate'],v['duration'],a['duration'])
data=video.read_bytes()
assert 0<data.index(b'moov')<data.index(b'mdat')
sp.run(['ffmpeg','-v','error','-xerror','-i',video,'-f','null','-'],check=True)
print('faststart and complete decode OK')
s=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',video,'-map','0:a:0','-f','f32le','-ac','1','-ar','48000','-']),dtype='<f4')
for at in (2.8,5.1,6.56,7.03,7.52):
    t0=round((at-.06)*48000)
    pulse=np.convolve(s[t0:t0+5760]**2,np.ones(240)/240,'valid')
    peak=(t0+np.argmax(pulse)+120)/48000
    print(f'{at:.3f}s sound peak {peak:.3f}s, {round(1000*(peak-at))}ms')
    assert abs(at-peak)<.04
frames=(0,32,83,96,134,147,153,158,197,211,226,269)
vf='select='+"'"+"+".join('eq(n,%d)'%f for f in frames)+"'"+',scale=436:327,tile=3x4'
sp.run(['ffmpeg','-v','error','-y','-i',video,'-vf',vf,'-frames:v','1',sys.argv[1]],check=True)
