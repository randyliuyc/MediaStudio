from render import *

from scipy.ndimage import binary_erosion
from PIL import Image
def lum(x):
 x=x/255;return np.where(x>.04045,((x+.055)/1.055)**2.4,x/12.92)@np.array([.2126,.7152,.0722])
rows=[]
def measure(i,k,im,name,rect,bg,fg,minimum=4.5):
 x,y,r,h=np.round(1.5*np.array(rect)).astype(int)
 sample=im[y:y+h,x:x+r].astype(float)
 def choose(code):
    ref=np.array([(code>>16)&255,(code>>8)&255,code&255])
    mask=np.linalg.norm(sample-ref,axis=2)<45
    safe=binary_erosion(mask,iterations=1)
    assert safe.any(),(i,k,name,hex(code),mask.sum())
    pix=sample[safe]
    med=np.median(pix,axis=0)
    j=np.sum((pix-med)**2,axis=1).argmin()
    y0,x0=np.argwhere(safe)[j]
    return pix[j],f'{x+x0} {y+y0}'
 u,pos=choose(bg);v,pos2=choose(fg)
 a,b=sorted([lum(u),lum(v)])
 ratio=round(float((b+.05)/(a+.05)),2)
 rows.append([target[i],k,name,pos,' '.join(map(str,u.astype(int))),pos2,' '.join(map(str,v.astype(int))),ratio,minimum])
 assert ratio>=minimum,rows[-1]
def main():
 for i,p in enumerate(files):
    for k in [2150,4941,6719,7542,13988]:
        fr=next(frames(p,k,k+1));im=fr.reformat(format='rgb24',src_colorspace='ITU709').to_ndarray()
        def pick(*args):measure(i,k,im,*args)
        if k in [2150,13988]:
            for j,col in enumerate([0x28633c,0x8a4727,0x225f7a,0x723f75]):
                pick('订单 '+'ABCD'[j],(100+292*j,249 if j==3 and k==13988 else 260,50,48),col,0xffffff)
        if k==4941:
            pick('箱签 D',(1008,461,53,55),0x723f75,0xffffff)
            pick('原单 D',(290,197,142,48),0xfffdf4,0x723f75)
            pick('回查线',(838,413,102,88),0xf9f7f0,0x723f75,3)
        if k==6719:
            pick('AI 原生',(262,437,183,49),0xf9f7f0,0x116352)
            pick('可拆卸',(847,437,173,51),0xf9f7f0,0x905025)
        if k==7542:
            pick('原单号',(201,289,250,55),0xfffdf4,0x116352)
            pick('返回的单号',(829,289,250,55),0xfffdf4,0x225f7a)
 with open('复审/成片取色.csv','w',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['版本','帧','对象','背景坐标','底色 RGB','文字坐标','前景 RGB','对比度','下限']);w.writerows(rows)
 for v in [3,4.5]:print(v,min(row[-2] for row in rows if row[-1]==v))
if __name__=='__main__':main()
