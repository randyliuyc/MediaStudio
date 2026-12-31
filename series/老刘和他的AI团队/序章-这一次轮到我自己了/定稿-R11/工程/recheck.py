from render import *
import re
from peek import grid
from PIL import Image,ImageDraw
from scipy.ndimage import label
Q=P/'复审'
def loud(f,a,b):
 args=['ffmpeg','-hide_banner','-nostdin','-nostats']
 if a>0:args+=['-ss',str(a)]
 args+=['-i',str(f),'-t',str(b-a),'-map','0:a:0','-af','ebur128=peak=true','-f','null','-']
 t=sp.run(args,stderr=sp.PIPE,text=True,check=True).stderr.split('Summary:')[-1]
 return [float(re.search(p,t)[1]) for p in (r'I:\s*([-\d.]+) LUFS',r'Peak:\s*([-\d.]+) dBFS')]
with (Q/'音量复核.csv').open('w',encoding='utf-8-sig') as fd:
 w=csv.writer(fd);w.writerow(['开始','结束','R10 LUFS','R10 dBTP','R11 LUFS','R11 dBTP','Mac LUFS','Mac dBTP'])
 for a,b in [(382.344,386.719),(386.904,388.525),(391.833,394.333),(394.567,397.367),(404.147,407.812),(183.587,190.237),(27,59),(0,501.5)]:
    row=[a,b]+sum([loud(f,a,b) for f in (base[0],*files)],[])
    print(row,flush=True);assert row[4:6]==row[6:];w.writerow(row)
def curve(x):return min(1,max(0,x))**2*(3-2*min(1,max(0,x)))
with (Q/'输送线逐帧核验.csv').open('w',encoding='utf-8-sig') as fd:
 w=csv.writer(fd);w.writerow(['版','帧','箱体中心基准','箱体实测左缘','预期左缘','接触线实测','预期接触线','偏差 px'])
 for f in files:
    for a,b in [(8815,9168),(13526,13702)]:
        xs=[];dev=[]
        for k,fr in enumerate(frames(f,a,b),a):
            t=k/30
            if k<10000:x=390+500*(curve((t-294.36)/2.87)-curve((t-297.96)/2.14));s=.83;y=452
            else:x=207+346*curve((t-451.87)/1.73);s=.81;y=485
            u,v=round((x-122*s)*1.5),round((y-11)*1.5)-1
            im=fr.reformat(format='rgb24',src_colorspace='ITU709').to_ndarray()
            def blue(q):return (q[...,2].astype(int)-q[...,0]>39)&(q[...,0]<95)
            ii=np.flatnonzero(blue(im[v-90:v-45,u-12:u+15]).mean(axis=0)>.60)
            jj=np.flatnonzero(blue(im[v-14:v+9,u+25:u+200]).mean(axis=1)>.60)
            rx,rl=(261,700) if k<10000 else (88,543)
            assert x-122*s > rx+11 and x+86*s < rx+rl+11
            assert len(ii) and len(jj),(k,u,v)
            us=int(ii.min())+u-12;vs=int(jj.max())+v-14
            xs.append(us);dev.append(max(abs(us-u),abs(vs-v)))
            w.writerow([f.stem,k,round(x,3),us,u,vs,v,dev[-1]])
        print(f.name,a,len(dev),'maximum pixel deviation',max(dev),'x travel',min(xs),max(xs),flush=True)
        assert max(dev)<5
ranges=[0, 113, 212, 316, 376, 499, 589, 658, 772, 946, 1075, 1270, 1372, 1447, 1469, 1597, 1622, 1682, 1982, 2029, 2038, 2082, 2199, 2347, 2483, 2598, 2698, 2792, 2958, 3138, 3183, 3208, 3304, 3429, 3537, 3590, 3622, 3677, 3787, 3878, 4046, 4214, 4380, 4518, 4614, 4710, 4815, 4980, 5191, 5280, 5341, 5501, 5714, 5957, 6058, 6310, 6327, 6562, 6778, 7180, 7393, 7567, 7821, 8324, 8470, 8587, 8785, 8815, 8979, 9040, 9168, 9416, 9419, 9659, 9660, 9753, 9932, 10249, 10415, 10419, 10564, 10647, 10735, 10737, 10748, 11038, 11191, 11374, 11471, 11608, 11688, 11763, 11837, 11927, 12122, 12248, 12374, 12662, 12824, 12938, 13053, 13236, 13368, 13469, 13526, 13600, 13702, 13884, 13897, 14083, 14233, 14341, 14451, 14556, 14673, 14805, 14812, 15045]
with (Q/'逐镜提示与边界.csv').open('w',encoding='utf-8-sig') as fd:
 w=csv.writer(fd);w.writerow(['检查段','首帧','中帧','末帧','来源信息呈现','缩览'])
 ns=[]
 for i,(a,b) in enumerate(zip(ranges,ranges[1:])):
    msg=next((reason for x,y,reason in [(0,113,'左侧短注，辨别合成人物'),(1075,1270,'左侧区分人物情境与脱敏实测'),(12824,12938,'左侧区分人物情境与脱敏实测'),(1447,1597,'片头身份和头像来源分列'),(14083,14233,"第三段亲录区分人声和情境"),(14805,15045,'尾卡身份注释'),(11471,11608,'左侧说明工地比喻'),(11927,12122,'下方说明决定改写和情境'),(6562,6778,'产品原标一次，名称单列，标明设计思路')] if x<=a<y),'无独立右上角标，沿用同类上下文或页内标题')
    w.writerow([i+1,a,(a+b)//2,b-1,msg,'边界%02d.jpg'%(i//12+1)])
    ns.extend([a,(a+b)//2,b-1])
 for i in range(0,len(ns),36):grid(files[1],ns[i:i+36],'边界%02d.jpg'%(i//36+1),300,6)
print('核查段',len(ranges)-1)
