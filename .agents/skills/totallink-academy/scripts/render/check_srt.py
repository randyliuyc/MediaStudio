from pathlib import Path
import json, re
t=json.loads(Path('timeline.json').read_text())
c=t['cues']
b=Path('ERP-SCH-001/ERP-SCH-001.srt').read_text().strip().split('\n\n')
def time(s):
 m=round(s*1000)
 return f'00:{m//60000:02}:{m//1000%60:02},{m%1000:03}'
assert len(c)==len(b)
for i,(x,(lo,hi,lines)) in enumerate(zip(b,c)):
 assert x.splitlines()==[str(i+1),time(lo)+' --> '+time(hi)]+lines
 assert (not i or lo>=c[i-1][1]) and hi>lo
 assert (hi<=t['total'])
 if hi-lo<1:print(i,lo,hi,lines)
print('字幕数',len(c),'最短时长',min(y-x for x,y,_ in c),'总时长',t['total'])
print('工作台章节',t['chapters'][7:13])
print('案例时长',t['chapters'][7]-t['chapters'][5])
print('工作台时长',t['chapters'][12]-t['chapters'][7])
