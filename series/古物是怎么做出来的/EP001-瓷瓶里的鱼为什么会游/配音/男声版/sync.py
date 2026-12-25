import json,cv2,numpy as np
v=cv2.VideoCapture('male.mp4')
times=[17.84,19.96,26.6,27.68,28.96,29.52,30.16,34,36.4,40.2,42,43.32]
grid=[]
for t in times:
 v.set(cv2.CAP_PROP_POS_FRAMES,round(t*25))
 ok,im=v.read()
 assert ok
 grid.append(cv2.resize(im,(216,384),interpolation=cv2.INTER_AREA))
cv2.imwrite("check.jpg",np.vstack([np.hstack(grid[i:i+4]) for i in range(0,len(grid),4)]))
print('Frames:',times)
c=json.load(open('../cue.json'));p=json.load(open('master-times.json'))
for i,((a,b,s),(x,y,r)) in enumerate(zip(c,p)):
 assert s==r
 side=lambda t: next(k/25 for k in range(1126) if k/25>=t)
 begin=side(a-.06)
 end=side(min(b+.23,c[i+1][0]-.06 if i<17 else 45))
 print(s, 'caption',begin,end,'voice',round(x,3),round(y,3),'overhang',round(max(0,begin-x,y-end),3))
 assert x>=begin-.041 and y<=end+.041
