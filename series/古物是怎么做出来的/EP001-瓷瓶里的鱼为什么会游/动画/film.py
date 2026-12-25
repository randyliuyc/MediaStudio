from body import *
sans=glob.glob('/System/Library/AssetsV2/*Font*/*/AssetData/PingFang.ttc')[0]
song='/System/Library/Fonts/Supplemental/Songti.ttc'
@lru_cache(None)
def ft(z,f):return ImageFont.truetype(song if f<3 else sans,z,index=f)
def txt(im,x,y,s,z,col=ivory,f=7,anchor='mm',sw=0):
 d=ImageDraw.Draw(im)
 d.text((x,y),s,font=ft(z,f),anchor=anchor,fill=col,stroke_width=sw,stroke_fill='#061323')
img=Image.open('npm.png')
img=ImageCms.profileToProfile(img,'/System/Library/ColorSync/Profiles/AdobeRGB1998.icc',ImageCms.createProfile('sRGB'),outputMode='RGB')
photo=np.asarray(img)
cue=json.load(open('cue.json'))
@lru_cache(None)
def fade(up,down):
 y=np.arange(H)
 a=np.maximum(np.clip((up-y)/up,0,1)**1.18,np.clip((y-down)/(H-135-down),0,1)**.9)
 return Image.fromarray(np.repeat(np.uint8(a*255)[:,None],W,axis=1))
def shade(fr,top=610,bot=1360):fr.paste((4,15,29),mask=fade(top,bot))
def real(s,cy,yy=912,cx=1054):
 return Image.fromarray(cv2.warpAffine(photo,np.array([[s,0,540-s*cx],[0,s,yy-s*cy]]),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE))
def mast(fr,k):
 d=ImageDraw.Draw(fr)
 txt(fr,76,106,'古物是怎么做出来的',37,gold,1,'lm')
 d.line((76,158,1004,158),fill='#9f8c65',width=2)
 txt(fr,1004,106,k,34,ivory,7,'rm')
 d.polygon([(533,158),(540,151),(547,158),(540,165)],gold)
def title(fr,s):
 txt(fr,540,250,s,67,ivory,0)
def sub(fr,t):
 for j,(a,b,s) in enumerate(cue):
  if a-.06<=t<min(b+.23,cue[j+1][0]-.06 if j<17 else 45):
   s=s.rstrip('。，')
   txt(fr,540,1607,s,60,ivory,11,'mm',2)
   break
def tag(fr,x,y,s):
 d=ImageDraw.Draw(fr)
 d.rounded_rectangle((x-69,y-35,x+69,y+35),radius=6,fill='#112338',outline=gold,width=2)
 txt(fr,x,y-2,s,39,ivory,7)
def callout(fr,x,y,target,s):
 d=ImageDraw.Draw(fr)
 d.line((x-106,y+44,x+106,y+44,target[0],target[1]),fill=ivory,width=4)
 d.ellipse((target[0]-9,target[1]-9,target[0]+9,target[1]+9),gold,blue,width=2)
 txt(fr,x,y,s,42,ivory,11,'mm',2)
def credit(fr):
 txt(fr,540,1467,'馆藏与图像  ·  國立故宮博物院，臺北    /    摄影  ·  黨若洪',34,ivory,7)
 txt(fr,540,1520,'CC BY 4.0  @  www.npm.gov.tw     ·     裁切、推拉、标注',31,gold,7)
def frame(t):
 if t<4.72:
  a=-.08+.89*ease((t-1.61)/2.90)
  fr=macro(a);shade(fr,430,1345);mast(fr,'结构示意')
  title(fr,'瓷瓶里的鱼为什么会游？')
 elif t<10.4:
  u=ease((t-7.14)/3.1)
  s=.623+.035*ease((t-4.72)/2.42)+.435*u
  fr=real(s,1590+419*u,921+22*u);shade(fr,523,1270);mast(fr,'馆藏照片')
  title(fr,'清乾隆  ·  霁青描金游鱼转心瓶' if t<7.22 else '瓶身上的四处镂空')
  if t>9.1:callout(fr,349,492,(269,784),'镂空')
 elif t<23.72:
  cut=ease((t-11.16)/1.40)-ease((t-21.15)/1.24)
  a=-.24+1.39*ease((t-17.52)/5.66)
  fr=full(a,cut);mast(fr,'结构示意')
  title(fr,'一只瓶里套着另一只瓶' if t<17.55 else '瓶颈和内胆一起转')
  if 12.52<=t<21.18:
   fr.paste(guide,mask=guide.getchannel('A'))
   tag(fr,239,406,'瓶颈');tag(fr,152,780,'外瓶');tag(fr,909,947,'内胆')
  if 17.55<=t<21.2:fr.paste(arrow,mask=arrow.getchannel('A'))
  if 22.37<=t:callout(fr,284,601,(325,839),'外瓶不动')
 elif t<31.12:
  a=-.827+.067*ease((t-23.72)/2.5)+1.57*ease((t-25.93)/4.57)
  fr=macro(a);shade(fr,430,1345);mast(fr,'结构示意');title(fr,'窗不动，鱼纹随内胆转')
 elif t<39.72:
  u=ease((t-31.12)/2.2)
  r=0
  s=.955+.174*u-.55*r
  fr=real(s,2013-419*r,926);shade(fr,675,1245);mast(fr,'馆藏照片')
  title(fr,'再看这两扇窗')
  if 31.42<t<33.16:callout(fr,360,510,(293,763),'镂空边缘')
  if 33.2<=t<35.36:callout(fr,296,558,(265,985),'头朝下')
  if 35.4<=t<37.53:callout(fr,724,522,(831,855),'头朝上')
 else:
  fr=real(.57,1594,867);shade(fr,500,1170)
  mast(fr,'馆藏照片');txt(fr,540,234,'清乾隆  ·  霽青描金游魚轉心瓶',63,ivory,1)
  credit(fr)
 sub(fr,t)
 return fr
def cover():
 fr=real(.69,1594,1100);shade(fr,835,1420);d=ImageDraw.Draw(fr)
 txt(fr,80,128,'古物是怎么做出来的',43,gold,1,'lm')
 txt(fr,998,130,'第一集',38,gold,7,'rm')
 d.line((80,180,1000,180),gold,2)
 txt(fr,540,326,'瓷瓶里的鱼会游？',115,ivory,0)
 txt(fr,540,1735,'清乾隆   /   霽青描金游魚轉心瓶',45,ivory,1)
 txt(fr,540,1814,'國立故宮博物院，臺北    ·    黨若洪 摄影    ·    CC BY 4.0',30,gold,7)
 return fr
def sheet(ims,file,n=4):
 b=Image.new('RGB',(270*n,480*math.ceil(len(ims)/n)))
 for j,im in enumerate(ims):b.paste(im.resize((270,480),Image.Resampling.LANCZOS),(j%n*270,j//n*480))
 b.save(file,quality=93)
if __name__=='__main__':
 if 'render' not in sys.argv:
  cover().save('cover.png')
  sheet([cover()]+[frame(t) for t in [1,5.5,9.92,10.75,14.96,18.7,20.76,22.8,24.54,26.65,27.84,29.45,34,36,41.8]],'sheet.jpg')
 else:
  proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','25','-i','-','-i','sound.wav','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','libx264','-crf','16','-preset','veryfast','-threads','5','-c:a','aac','-b:a','192k','-movflags','+faststart','review.mp4'],stdin=subprocess.PIPE)
  for k in range(1125):
   proc.stdin.write(frame(k/25).tobytes())
   if k%100==0:print(k,flush=True)
  proc.stdin.close();sys.exit(proc.wait())
