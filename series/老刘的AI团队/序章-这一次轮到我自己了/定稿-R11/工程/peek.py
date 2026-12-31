from sources import *
import av,sys
from PIL import Image,ImageDraw
def grid(path,ns,name,width=384,cols=4):
 h=width*9//16
 out=Image.new('RGB',(cols*width,((len(ns)+cols-1)//cols)*(h+20)),(8,29,33)); dr=ImageDraw.Draw(out)
 with av.open(str(path)) as v:
    vs=v.streams.video[0];vs.thread_type='FRAME';vs.thread_count=4
    cur=-600
    for j,k in enumerate(ns):
        if k<cur or k>cur+110:
            v.seek(round(k/30/vs.time_base),stream=vs); it=v.decode(vs);cur=-1
        while cur<k:
            fr=next(it);cur=round(fr.pts*fr.time_base*30)
        assert cur==k,(k,cur)
        x,y=j%cols*width,j//cols*(h+20)
        out.paste(fr.reformat(width,h,format='rgb24',src_colorspace='ITU709').to_image(),(x,y))
        dr.text((x+5,y+h+2),f'{k}   {k//1800:02d}:{k//30%60:02d}.{k%30:02d}',fill='#ffffff')
 out.save(str(P/'复审'/name),quality=94)
if __name__=='__main__':
 ns=[11,160,1530,1620,1960,2000,2057,2160,4760,4930,6360,6670,7180,7460,11688-22,11749,13421,13615,13950,14910]
 grid(next(F.glob('*·1080p.mp4')),ns,'基线.jpg')
