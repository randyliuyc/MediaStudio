from film import *
v=cv2.VideoCapture("review.mp4")
times=[1,4,5.8,9.6,11,15,18,19.6,21,23,24.5,26.6,27.4,28.2,29.4,30.48,31.96,34,36.5,38.5,40,42,43.2,44.96]
def read(t):
 v.set(cv2.CAP_PROP_POS_FRAMES,round(t*25))
 ok,a=v.read()
 assert ok
 return Image.fromarray(a[:,:,::-1])
frames=[read(t) for t in times]
sheet(frames,'decoded.jpg',6)
print('decoded.jpg times:',times)
def delta(t,ts,box,label):
 a=np.array(frames[times.index(t)].crop(box)).astype(float)
 print(label,box,t,[(j,round(float(np.mean(abs(a-np.array(frames[times.index(j)].crop(box))))),3)) for j in ts])
delta(18,[19.6,21],(290,860,391,932),'outer shoulder')
delta(18,[19.6,21],(445,422,641,573),'neck')
delta(18,[19.6,21],(433,984,724,1184),'inner')
delta(24.5,[26.6,27.4,28.2,29.4,30.48],(21,536,188,710),'frame left')
delta(24.5,[26.6,27.4,28.2,29.4,30.48],(249,722,831,1123),'inside')
mask=np.asarray(mm)>0
for t in [24.5,26.6,27.4,28.2,29.4,30.48]:
 a=np.array(frames[times.index(t)])
 red=(a[:,:,0]>158)&(a[:,:,1]<114)&(a[:,:,2]<80)
 print('red px / outside',t,red.sum(),(red&~mask).sum())
assert all(ImageDraw.Draw(frames[0]).textlength(s.rstrip('。，'),font=ft(60,11))<939 for _,_,s in cue)
print('max subtitle width',max(ImageDraw.Draw(frames[0]).textlength(s.rstrip('。，'),font=ft(60,11)) for _,_,s in cue))
print('cover',Image.open("cover.png").size)
