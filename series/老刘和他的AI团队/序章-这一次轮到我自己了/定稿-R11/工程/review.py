from render import *
from peek import grid
from PIL import Image,ImageDraw,ImageFont
import shutil
Q=P/'复审'
A=P/'复听'
chapters=[[0,'他为什么叫停？','先看老刘正在做什么。可以在同一时刻切换 R10 和 R11。'],[25,'人物主题的前奏','留意音乐怎样让出第一段亲录。'],[35.84,'实测截图与屏幕边缘','说明移到左边，屏内保留实际隔离测试截图。'],[42,'题句与抬眼','听“轮到我自己了”落下，木吉他再进来。'],[73.5,'谁来分工','检查暖白底、字幕和任务的动线。'],[117.65,'C、D 只差箱签','看纸筒开口、箱侧双箭头，再沿标签回查。'],[182.6,'调取两张订单','核对卡片、提示、旁白和字幕。'],[191.2,'将来谁来使用','车间在后，信息在前。'],[252.25,'今天的开发','核对浅底和办公室的颜色。'],[293.7,'同一只蓝箱收退货','看箱底与辊道的接触，直到箱子回到供应商。'],[385.1,'那天晚上的决定','前后两句原速对听，看改写后的第二句，听完四响。'],[397.57,'我要全面整改！','据当晚记录改写，保留四响和读字时间。'],[451,'验收再走一遍','看 P-01 入库，再核收货状态。'],[489.2,'回到老刘和下一集','听片尾余韵，读空椅上的提问和预告。']]
samples=[('01-前奏与片名',24.6,62.5),('02-调出订单',178,193.9),('03-收货和退货',290,306.95),('04-决定与四响',382.34,408.08),('05-本人反思',421.38,439.17)]
picks=[(1140,'角标和屏幕'),(2250,'浅色讲解底'),(3645,'筒芯和箱侧标志'),(5640,'调取订单'),(5820,'车间背景'),(7680,'开发现场'),(8880,'收货'),(9000,'退货'),(10155,'开发要求'),(12000,'老刘的决定'),(12249,'夜间工作台'),(13680,'验收轨道')]
def tests():
 for name,a,b in samples:
    dst=A/(name+'.wav')
    sp.run(['ffmpeg','-nostdin','-v','error','-xerror','-y','-ss',str(a),'-i',str(files[1]),'-t',f'{b-a:.3f}','-map','0:a','-acodec','pcm_s24le',str(dst)],check=True)
    assert abs(sf.info(dst).duration-(b-a))<.000025
 for file in (base[0],*files):
    grid(file,[n for n,_ in picks],file.stem+'.jpg',390,3)
 thumb=Image.new('RGB',(1200,len(picks)*370+80),'#f7f7ef')
 d=ImageDraw.Draw(thumb)
 def font(size):
    return ImageFont.truetype(str(ASSETS/'字体/SourceHanSansCN-Bold.otf'),size)
 d.text((28,18),'R10   /   原版',font=font(28),fill='#203d35')
 d.text((614,18),'R11   /   修订审片',font=font(28),fill='#16594d')
 for j,(k,label) in enumerate(picks):
    h=75+j*370
    d.text((28,h),f'{k//1800:02}:{k//30%60:02}.{k%30:02}     {label}',font=font(22),fill='#24564e')
    both=Image.new('RGB',(3840,1080))
    for i,path in enumerate([base[0],files[0]]):
        fr=next(frames(path,k,k+1));im=fr.reformat(format='rgb24',src_colorspace='ITU709').to_image()
        both.paste(im,(1920*i,0));thumb.paste(im.resize((568,320),Image.Resampling.LANCZOS),(28+i*586,h+36))
        if i and j==0:next(frames(path,1585,1586)).reformat(format='rgb24',src_colorspace='ITU709').to_image().save(Q/'封面.jpg',quality=95)
    both.save(Q/f'{j+1:02}-{label}-R10左-R11右.jpg',quality=96,subsampling=0)
 thumb.save(Q/'同帧对照.jpg',quality=95)
 grid(files[1],[k for pair in draw for k in (max(0,pair[0]-1),pair[0],sum(pair)//2,pair[1]-1,min(pair[1],15044))],'入出点.jpg',320,5)

if __name__=='__main__':tests()
