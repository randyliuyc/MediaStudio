from mix import *
bed=np.zeros_like(vo)
def pluck(start,note,amp,length,bright=False):
 f=440*2**((note-69)/12);k=round(start*S)
 t=np.arange(min(len(vo)-k,int(length*S)))/S
 a=np.zeros(len(t))
 for i,q in enumerate(([1,2.007,2.72,4.12,6.76] if bright else [1,2.002,3.01,4.013,5.02])):
  a+=np.sin(2*np.pi*(f*q*t+.01*np.sin(t*8)))*np.exp(-t*(2.1+i*1.2)/length)*[1,.37,.18,.09,.05][i]
 a*=amp*(1-np.exp(-t*85))*np.clip((length-t)*4,0,1)
 bed[k:k+len(t)]+=a
for start,n in [(0,50),(4.72,43),(10.4,45),(14.4,50),(17.6,47),(21.13,43),(23.72,45),(27.27,50),(31.12,43),(35.42,47),(39.95,45),(43.48,50)]:
 pluck(start,n,.023,4.3);pluck(start+.22,n+7,.013,3.2)
for start,n in [(0,81),(.31,78),(1.92,74),(4.75,69),(6.95,74),(7.30,76),(10.4,81),(12.16,78),(14.20,76),(14.48,74),(17.51,71),(19.22,74),(21.07,69),(23.72,76),(25.18,78),(25.64,81),(26.36,86),(28.15,81),(29.83,76),(30.55,74),(31.2,69),(33.0,71),(35.32,74),(37.69,78),(38.12,76),(38.77,74),(40,69),(40.65,76),(43.5,74),(43.8,81)]:
 pluck(start,n,.020,2.25,n>=76)
bed+=np.roll(bed,15550)*.16
bed*=np.clip((45-np.arange(len(bed))/S)*1.3,0,1)
audio=.88*np.tanh((vo+bed)*1.36)
write('sound.wav',S,(audio*32767).astype('int16'))
