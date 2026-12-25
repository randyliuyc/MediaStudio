import numpy as np
from scipy import signal
from scipy.io import wavfile
import sys
fs=48000
rng=np.random.default_rng(132)
mix=np.zeros((9*fs,2))
def time(d):return np.arange(int(fs*d))/fs
def add(start,x,vol,pan=0):
    i=round(start*fs)
    n=min(len(mix)-i,len(x))
    if n>0: mix[i:i+n]+=vol*x[:n,None]*np.sqrt([1-pan,1+pan])
def air(t,lo,hi):
    a=signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=fs,output='sos'),rng.normal(size=len(t)))
    return a/np.std(a)
def osc(t,f):return np.sin(2*np.pi*t*f)
def hit(at,f,d,v,p,hard=1):
    t=time(1.3)
    shape=np.exp(-t/d)*(1-np.exp(-1200*t))
    a=sum(osc(t,f*q*(1+.009*np.exp(-t*78)))*g*np.exp(-(q-1)*t*8) for q,g in [(1,1),(1.995,.35),(3.118,.26),(4.34,.196),(6.39,.085)])
    add(at,(a+air(t,620,6300)*.34*hard*np.exp(-t*92))*shape,v,p)
def pluck(at,n,v,p,d=.25,bell=False):
    t=time(2.2)
    f=440*2**((n-69)/12)
    val=0
    for ratio,amp in ([(1,1),(2.006,.28),(3.99,.16),(6.123,.056)] if bell else [(1,1),(2.001,.45),(3.002,.22),(4.04,.084),(5.01,.037)]):
        val+=osc(t,f*ratio)*amp*np.exp(-t*(ratio**.85)/d)
    val=val*(1-np.exp(-360*t))+air(t,1200,4900)*.03*np.exp(-t*108)
    add(at,val,v,p)
# Four bars, with a short rest for the landing
for i,(root,chord) in enumerate([(50,[57,62,66]),(47,[54,59,62]),(43,[55,59,62]),(45,[52,57,61])]):
    start=.13+i*1.88
    pluck(start,root,.044,-.18,.35)
    for j,n in enumerate(chord):
        pluck(start+.04+j*.036,n,.020,.28,.31)
        if i!=2:pluck(start+1.15+.018*j,n,.015,-.26,.21)
    if i!=2:pluck(start+.946,root+7,.022,-.15,.22)
for k,n in [(0,74),(1,76),(2,78),(4,81),(6,78),(8,76),(10,74),(12,71),(14,74),(16,71),(18,69),(19,71),(23,74),(24,78),(25,81),(26,83),(28,81),(30,76),(31,73),(32,74)]:
    pluck(.145+.235*k,n,.027 if k%2 else .036,.13*np.sin(k),.23 if k<32 else .49,True)
for j,n in enumerate([50,57,62,66,69,86]):
    pluck(7.66+.049*j,n,.028 if j<5 else .011,-.17+.069*j,.45,True)
# rubber court, jacket rustle and breeze
t=time(9)
for side in [-1,1]:
    add(0,air(t,180,980)*(.72+.24*osc(t,.47+.1*side))+.08*air(t,1600,3700),.0023,side)
for at,d,v,p in [(1.73,.86,.009,.22),(2.91,.39,.008,.12),(4.23,.49,.012,-.21),(4.72,.33,.01,-.14),(5.10,.31,.013,-.18),(5.86,.38,.006,.28),(6.65,.27,.007,-.12)]:
    t=time(d)
    add(at,air(t,570,3100)*np.sin(t/d*np.pi)**2,v,p)
for at,f,v in [(2.771,438,.095),(2.807,562,.053),(2.893,463,.021)]:
    hit(at,f,.038,v,-.14)
    t=time(.21)
    add(at,air(t,920,6200)*np.exp(-t*75),v*.48,-.14)
for at,f,v,p in [(4.692,156,.046,-.26),(5.096,104,.136,-.19),(5.112,136,.101,-.07)]:
    t=time(.34)
    add(at,(air(t,79,570)*.71+air(t,1000,5200)*.21*np.exp(-68*t))*np.exp(-t*32)*(1-np.exp(-1600*t)),v,p)
    add(at,osc(t,f+82*np.exp(-39*t))*np.exp(-t*22),v,p)
for at,a in [(6.56,.95),(7.03,.87),(7.52,1.0)]:
    t=time(.22)
    for delay,amp in [(0,1),(.003,.66),(.008,.39),(.017,.18)]:
        sound=air(t,730,2200)*.88+air(t,2300,8900)*.62+air(t,315,750)*.5
        add(at+delay,sound*np.exp(-t*(78+15*rng.random())),.102*amp*a,.23)
    add(at,air(t,430,3200)*np.exp(-t*24),.019,.2)
# short outdoor reflections
for side in (0,1):
    t=time(.46)
    ir=air(t,320,5200)*np.exp(-t*12)*(t>.024)
    ir=ir/np.linalg.norm(ir)
    mix[:,side]+=.11*signal.fftconvolve(mix[:,side],ir)[:len(mix)]
mix*=np.minimum(1,np.minimum(time(9)*12,(9-time(9))*2.3))[:,None]
mix=.91*np.tanh(mix*2.27)
print('peak dB',20*np.log10(abs(mix).max()),'RMS',10*np.log10(np.mean(mix**2)))
wavfile.write(sys.argv[1],fs,(mix*32767).astype(np.int16))
