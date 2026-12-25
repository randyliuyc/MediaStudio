from film import *
c=cv2.VideoCapture("review.mp4")
c.set(cv2.CAP_PROP_POS_FRAMES,593)
region=np.asarray(mm)>0
outside=cv2.dilate(region.astype('uint8'),np.ones((9,9),'uint8'))==0
outside[:400]=False;outside[1390:]=False
counts=[]
for i in range(593,778):
 ok,b=c.read();assert ok
 if i==593:ref=b
 d=cv2.absdiff(b,ref)
 red=(b[:,:,2]>168)&(b[:,:,1]<106)&(b[:,:,0]<78)&(d[:,:,2]>45)
 counts.append([(red&region).sum(),(red&outside).sum(),d[outside].mean()])
data=np.array(counts)
print('At 25 fps, frames 593–777 inclusive, decoded. Exclude a 4 px AA/chroma margin, titles and captions. Compare to entry frame to remove static gold from red threshold.')
print('Max changed red pixels inside / outside, max outside mean abs difference:',data.max(axis=0))
print('Frame range with at least 50 changed red pixels inside:',(np.nonzero(data[:,0]>=50)[0][[0,-1]]+593)/25)
