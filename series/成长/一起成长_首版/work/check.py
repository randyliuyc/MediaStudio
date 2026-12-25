import numpy as np,glob,itertools
from scipy.io.wavfile import read
for f in sorted(glob.glob("voice/s*.wav")):
 r,a=read(f)
 y=np.std(a.reshape(-1,r//50),1)
 pauses=[(round(min(b)*.02,2),round((max(b)+1)*.02,2)) for k,g in itertools.groupby(range(len(y)),lambda i:y[i]<.0015) if k and len(b:=list(g))>=7]
 print(f,len(a)/r,pauses,round(np.std(a),4))
