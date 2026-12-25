from art import *
def cl(t):return max(0,min(1,t))
def ease(t):
 t=cl(t);return t*t*(3-2*t)
body='M396 671 Q540 705 684 671 C706 782 847 820 858 898 C842 1090 760 1258 684 1313 L716 1354 Q727 1407 540 1407 Q353 1407 364 1354 L396 1313 C320 1258 238 1090 222 898 C233 820 374 782 396 671Z'
inner='M419 670 Q540 692 661 670 C663 803 776 822 779 909 C781 1083 696 1233 660 1281 Q540 1329 420 1281 C384 1233 299 1083 301 909 C304 822 417 803 419 670Z'
neck='M429 375 Q420 342 540 342 Q660 342 651 375 Q643 560 680 680 Q540 733 400 680 Q437 560 429 375Z'
holes='M287 998 Q301 946 347 981 C392 996 406 1029 431 1053 Q480 1084 462 1130 Q470 1170 426 1174 Q401 1218 342 1180 Q280 1140 274 1040 Q264 1002 287 998Z'
neckm=svg(W,H,path(neck,'white')).getchannel('A')
baseneck=svg(W,H,path(neck,'url(#navy)',gold,5))
neckrim=svg(W,H,'<ellipse cx="540" cy="362" rx="114" ry="18" fill="#91c9cd" stroke="#ffedbd" stroke-width="9"/>'+path('M430 395 Q540 428 650 395 M429 406 Q540 439 651 406 M420 595 Q540 642 660 595 M415 612 Q540 659 665 612','none',gold,4))
ntex=np.asarray(svg(6320,336,''.join(group(blossom(8)+path('M0 45 Q-12 70 0 94 Q12 70 0 45',gold)+circle(0,104,4,gold),f'translate({790+i*395} 142) scale(3.9 1.28)') for i in range(-2,15))))
nm=mapping(280,336,122);nm=(nm[0],nm[1]*336/820)
tm=mapping(480,325,242)
imask=svg(W,H,path(inner,'white')).getchannel('A')
baseinner=svg(W,H,'<rect x="298" y="630" width="484" height="720" fill="url(#sea)"/>'+path('M297 913 Q540 963 783 913 M296 923 Q540 973 784 923 M330 1210 Q540 1275 750 1210','none','#48877d',3))
shell=path(body,'url(#navy)',gold,5)
for x in [251,829]:
 shell+=f'<circle cx="{x}" cy="836" r="25" stroke="#18355d" stroke-width="17" fill="none"/><circle cx="{x}" cy="836" r="33" stroke="#dbb675" stroke-width="2" fill="none"/>'
shell+=path('M225 891Q540 1000 855 891 M222 904Q540 1013 858 904 M383 725 Q540 777 697 725 M396 1313Q540 1370 684 1313 M384 1327 Q540 1386 696 1327 M364 1357Q540 1418 716 1357','none','url(#g)',5)
shell+=path('M397 678Q540 728 683 678 L694 716 Q540 768 386 716Z','url(#g)')
for i in range(-6,7):
 shell+=group(blossom(6,'#533926'),f'translate({540+i*22} {725-i*i*.62}) scale(.31)')
for x,sc in [(540,1),(540,-1)]:
 shell+=group(group(vine,'translate(8 876) scale(1.09 .81)')+group(vine,'translate(26 1245) scale(.59 .5)'),f'translate({x} 0) scale({sc} 1)')
for y,z in [(814,1.22),(1000,.72),(1100,1.25),(1212,.66),(1291,.52)]:
 shell+=group(blossom(8),f'translate(540 {y}) scale({z})')
shell+=path(holes,'none','url(#g)',15)+group(path(holes,'none','url(#g)',15),'translate(1080 0) scale(-1 1)')
sh=svg(W,H,shell)
hm=svg(W,H,path(holes,'white')+group(path(holes,'white'),'translate(1080 0) scale(-1 1)')).getchannel('A')
sh.paste((0,0,0,0),mask=hm)
shadow=svg(W,H,'<ellipse cx="540" cy="1410" rx="298" ry="26" fill="#020910"/>').filter(ImageFilter.GaussianBlur(21))
back.paste(shadow,mask=shadow.getchannel('A'))
guide=svg(W,H,path('M435 475 L328 407 H195 M366 881 L238 780 H124 M660 1036 L810 948 H947','none',ivory,2.6)+circle(435,475,7,gold)+circle(366,881,7,gold)+circle(660,1036,7,gold))
arrow=svg(W,H,path('M382 555 C240 682 764 699 732 573','none',gold,7)+path('M735 556 L706 597 L752 587Z',gold))
def full(ang,cut):
 fr=back.copy()
 n=baseneck.copy()
 n.alpha_composite(spin(ntex,nm,ang),(400,342))
 fr.paste(n,mask=neckm)
 fr.paste(neckrim,mask=neckrim.getchannel('A'))
 inside=baseinner.copy()
 inside.alpha_composite(spin(tex,tm,ang),(300,935))
 fr.paste(inside,mask=imask)
 mask=sh.getchannel('A')
 if cut>0:
  edge=840-round(437*cut)
  dc=ImageDraw.Draw(mask);dc.rectangle((edge,755,897,1303),0)
  dc=ImageDraw.Draw(fr);dc.line((edge,756,edge,1303),gold,5)
 fr.paste(sh,mask=mask)
 return fr
