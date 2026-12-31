from pathlib import Path
from PIL import ImageFont
import json,re
font=ImageFont.truetype("素材/字体/SourceHanSansCN-Medium.otf",60)
stem="序章·这一次轮到我自己了·R11·竖屏1080p"
manual={
7:'过去，到一家企业，/老刘常跟人家坐在一起，/梳理业务流程。',
15:'老刘决定把手里这个项目/一路拍下去。',
22:'也正因为写程序快了，/过去受限于人手、/一直搁着的想法，',
24:'以前，老刘带着团队/做 TotalLINK，',
27:'先把一件天天让人犯难的事/解决好。',
35:'想合在一起做，/排产员还得从一堆工单里，/把能合的挑出来。',
38:'假设这四张单，/前纺条件都合得上，/需要的粗纱规格也一样。',
41:'C 和 D，到贴外箱标签的时候/才分开。',
43:'原来的 TotalLINK，/已经能管生产来源、/生产任务和生产排程。',
45:'分开以后怎么核对，/老刘一直觉得，/这些地方还能做得更好。',
46:'以后，智能体能不能/直接从系统里调出 C 和 D/这两张订单，核对粗纱规格？',
47:'老刘判断，未来的系统/很可能更多给智能体使用，/也更需要给智能体使用。',
52:'老刘想给中小制造企业/做一套新软件。/谁来查，都得对得上原单。',
53:'老刘用两个词概括/TotalLINK Suite 的设计思路，/AI 原生和可拆卸。',
55:'比如排产吃紧，原系统把这张订单/送到排产，安排好机台和时段，/再把安排送回去。',
62:'运维管运行环境。/什么事都让同一个 AI 做，/老刘担心，',
71:'按老刘的回忆，/AI 把先做好的功能复制了一份，/改改变量，',
73:'老刘担心，假如以后收货、退货/都得填批号，收货这边改了，/退货那边漏了呢？',
84:'他让 AI 团队把反复出现的问题/交给程序检查。',
86:'可每份改动放在哪儿，/哪些等着合并，/老刘反而越来越难理清。',
105:'他决定简化流程，/先定一位负责人，/需要哪些 AI 参与，',
108:'老刘想把怎么用 AI、/哪里返了工、改完怎么再试，/都拍下来。',
112:'我也想成为/整个 AI 洪流中的一滴水，',
114:'从一项新技术的出现，/到它真正解决企业里的/一个具体问题，'
}
def wrap(n,s):
 if n in manual:
  a=manual[n].split('/')
  assert ''.join(s.split())==''.join(''.join(a).split()),(s,a)
  return a
 if font.getlength(s)<=915:return [s]
 w=[font.getlength(ch) for ch in s]
 for N in [2,3,4]:
  d={0:(0,[])}
  for r in range(N):
   nxt={}
   for i,(a,rows) in d.items():
    for j in range(i+1,len(s)+1):
     z=sum(w[i:j])
     if z>935:break
     if j<len(s) and (s[j] in '，。、！？：；”》％」' or s[j-1] in '“《「' or re.match('[a-zA-Z0-9-]{2}',s[j-1:j+1])):continue
     penalty=0 if j==len(s) or s[j-1] in '，。：？！；' else 40 if any(s[j:].startswith(q) for q in ['还有','可以','还是','就','也','一','都','让','再','和','把','能','到','给','要','有','没','这个','对','在','那','去','是','的','一个','怎么','他','你','我','老刘','而','才','用','从','先']) else 100
     cost=a+((z-sum(w)/N)/60)**2+penalty
     if j not in nxt or nxt[j][0]>cost:nxt[j]=(cost,rows+[s[i:j].strip()])
   d=nxt
  if len(s) in d:return d[len(s)][1]
 raise ValueError(s)
def ms(st):
 a,b,c,d=map(int,re.split('[:,]',st))
 return ((a*60+b)*60+c)*1000+d
srt=[];cues=[]
for block in Path('母版/序章·R11.srt').read_text(encoding='utf-8-sig').strip().split('\n\n'):
 n,t,*lines=block.splitlines()
 a,b=map(ms,t.split(' --> '))
 s=''.join(lines)
 r=wrap(int(n),s)
 print(n,'/'.join(r))
 srt.append('\n'.join([n,t]+r))
 cues.append('{%s,%s,{%s}}'%(a,b,','.join(json.dumps(l,ensure_ascii=False) for l in r)))
Path(stem+'.srt').write_text('\n\n'.join(srt)+'\n')
Path('工程/cues.hpp').write_text('struct Cue{int a,b;vector<string> lines;};\nconst Cue cues[]={\n'+',\n'.join(cues)+'\n};\n')
