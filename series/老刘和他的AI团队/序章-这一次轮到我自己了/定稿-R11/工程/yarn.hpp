const C hue[]={0x28633c,0x8a4727,blue,purple};
string letter(int i){return string(1,'A'+i);}
void stamp(int i,double x,double y,double d=54){
 loc(x,y,d/54);rect(-29,-25,58,50,hue[i],8);txt(letter(i),0,-1,32,wh,2);pop();}
void arrow(double x,double y,double x2,C color,double anim=1,double width=3.3){
 if(anim<.01)return;double xx=mix(x,x2,anim),s=x2>x?1:-1;segment(x,y,xx-s*7,y,color,width);arr(xx,y,s>0?0:PI,color,14);}
void rowMarks(double x,double y,double s=1){loc(x,y,s);for(int i=0;i<4;i++)stamp(i,-105.+i*70,0);pop();}
void yarnLine(double x,double y,double w,int i,double run=0){
 double r=i==0?14:i==1?9:5;
 loc(x,y);box(0,-r,w,r*2,r*.6);push();cairo_clip_preserve(c);
 grad(0,-r,0,r,{{0,0x25454d},{.23,0x577783},{.48,0x97adb1},{.7,0x496871},{1,0x254650}});
 for(int j=-40;j<w+40;j+=6)segment(j+fmod(run,6.),-r,j+fmod(run,6.)-r,r,ink,1.8,.35);pop();pop();}
void yarnCard(double x,double y,int i,double fill,int outsize=0){
 loc(x,y);paper(-214,-138,428,276);rect(-214,-138,428,7,hue[i],2);stamp(i,-151,-80,58);
 txt("色纺订单",-98,-80,32,ink,2,-1);barcode(98,-96,81,34,slate);
 segment(-180,-33,180,-33,slate,1.3,.45);
 txt("工序",-142,9,24,slate);txt("并条",103,9,30,ink,1);
 if(fill>0){cairo_push_group(c);rect(-181,51,362,63,0xe3f0e7,4);txt("粗纱规格",-102,83,26,ink,1);txt("R-01",105,83,29,leaf,2);alpha(fill);}
 pop();}
void early(){
 bool future=T>180;
 double reveal=future?E(186.33,187.26):E(98.65,99.6);
 top(future?"智能体   /   未来设想":"车间难题   /   订单示例",future?"将来，智能体能替人核对吗？":T<98.6?"同一道并条，要排两遍吗？":"先拿两张订单，核对粗纱规格");
 for(int i=0;i<2;i++){double a=future?E(183.39+i*.47,184.12+i*.47):E(93.07+.48*i,93.68+.48*i);
 loc(360+i*560,353+10*(1-a));cairo_push_group(c);yarnCard(0,0,i+2,reveal);alpha(a);pop();}
 double g=future?E(187.27,187.76):E(100,100.57);
 if(g>0){segment(542,436,738,436,teal,3.5,g);circ(640,436,26,leaf,g);check(640,436,wh,1.1*g);}
 if(future)txt("调出订单，再对照同一栏",640,545,28,leaf,1,0,E(185.35,186));
 else if(T<98.6)txt("排产员每天要做的判断",640,545,28,slate,1,0,E(94.6,95.18));
 else txt("两张单的规格相同，其他条件还得查",640,545,28,leaf,1,0,E(100.68,101.33));
}
void spools(){
 const int z=T<110.13?0:T<114.29?1:T<117.89?2:3;
 top("色纺排产   /   四单示例",vector<string>{"明天的活儿，怎么排？","四张订单，都是同一种颜色","颜色相同，纱有三种粗细","C 和 D，连纱也一样"}[z]);
 if(!z){for(int i=0;i<4;i++){double a=E(107.06+.26*i,107.74+.26*i);loc(242+i*265,359+29*(1-a),1,.035*(i-1.5));cairo_push_group(c);paper(-110,-142,220,284);stamp(i,0,-77,74);txt("色纺订单",0,4,30,ink,2);barcode(-67,54,134,40,slate);alpha(a);pop();}return;}
 if(z<3){
  for(int i=0;i<4;i++){double x=232+i*272;stamp(i,x,206);loc(x,359,.77);spool(0,0,0);pop();
  double a=E(114.9+i*.31,115.5+i*.31);
  if(a>0){cairo_push_group(c);yarnLine(x-91,495,182,min(i,2));txt(vector<string>{"纱支 Ⅰ","纱支 Ⅱ","纱支 Ⅲ","纱支 Ⅲ"}[i],x,547,27,ink,1);alpha(a);}}
 }else{
 for(int i=0;i<2;i++){double x=354+572*i;stamp(i+2,x,203);loc(x-110,367,.80);spool(0,0,0);pop();
 loc(x+114,383,.96);carton(0,0);pop();yarnLine(x-192,511,163,2);
 double a=E(120.39+.23*i,121.35+.23*i);if(a>0){cairo_push_group(c);tag(x+95,391-80*(1-a),i,.89,.10*(1-a));alpha(a);}
 txt("纱支 Ⅲ",x-110,555,25,ink,1);}
 segment(640,209,640,547,slate,1,.36);
 }
}
void schedule(){
 top("按成品分别排   /   排程示意",T<126.23?"一张一张排，会怎样？":T<129.3?"相同的前纺，排了四遍":"排产员还得挑出哪些能合");
 paper(116,178,1048,385);
 for(int i=0;i<5;i++){
  double x=319+i*180,act=E(126.21+i*.27,126.74+i*.27);
  if(i<4){rect(x-82,195,164,346,0xe2f0e7,8,act);if(T>=129.3)rim(x-82,195,164,346,leaf,8,2.2,E(129.55+.22*i,130.01+.22*i));}
  txt(vector<string>{"拌棉","梳棉","并条","粗纱","细纱"}[i],x,223,29,ink,2);
 }
 for(int j=0;j<4;j++){
 double y=289+73*j;double a=E(122.54+.72*j,122.94+.72*j);
 if(a<=0)continue;cairo_push_group(c);stamp(j,185,y,48);
 for(int i=0;i<5;i++){
 double x=319+i*180,phase=E(122.58+j*.72+.104*i,122.88+j*.72+.104*i);
 if(phase>.02){cairo_push_group(c);if(i<4){rect(x-62,y-18,124,36,0xffffff,5);rim(x-62,y-18,124,36,0x648177,5,1.5);rect(x-40,y-4,80,8,slate,2);}
 else yarnLine(x-61,y,122,min(j,2));alpha(phase);}}
 alpha(a);}
 if(T>130.62){for(int j=0;j<4;j++){double a=wave(130.62+.57*j,131.77+.57*j);if(a>0)rim(149,258+73*j,72,62,rust,9,3,a);}}
}
void conditions(){
 bool hyp=T>=140.18;
 top(hyp?"四张订单   /   假设推演":"合排条件   /   工序示意",hyp?"假设四张订单都满足条件":"颜色一样，够了吗？");
 paper(113,173,663,397);rowMarks(451,230,.85);
 for(int i=0;i<4;i++){double y=308+i*69;
 if(i)segment(156,y-34,725,y-34,slate,1.3,.25);
 double act=E(136.66+i*.63,137.16+i*.63);
 txt(vector<string>{"配方","原料","工艺","粗纱规格"}[i],165,y,29,ink,1,-1);
 txt(vector<string>{"配比相容","用料要求相容","前纺要求相同","后道可共用粗纱"}[i],365,y,26,slate,0,-1,act);
 double p=E((i==3?144.36:141.59+.50*i),(i==3?144.78:142.03+.50*i));
 if(p>.01)dot(703,y,19*p,leaf);else txt("?",703,y,32,rust,2);}
 loc(982,350,1.05);spool(0,0,0);pop();
 txt(hyp?"同规格粗纱":"同色还得逐项核对",985,542,28,hyp?leaf:ink,1);
}
void shared(){
 bool div=T>=150.58;
 top("四张订单   /   假设条件相容",div?"前面一起做，细纱分几路？":"四张订单，共用一段前纺");
 if(!div){
 for(int i=0;i<4;i++){double y=216+i*99;stamp(i,126,y);p(167,y);l(218,y);l(289,365);stroke(hue[i],3.2);}
 for(int i=0;i<3;i++){
 if(i==0)arrow(289,365,343,leaf);double x=409+i*158; C col=leaf;double a=E(146.1+.65*i,146.52+.65*i);
 if(i<2)arrow(x+62,365,x+96,leaf);
 rect(x-60,324,120,82,a>.48?col:0xe1e9de,7);txt(vector<string>{"拌棉","并条","粗纱"}[i],x,365,29,a>.48?pap:ink,2);}
 arrow(789,365,922,leaf,E(147.86,148.83));loc(1032,362,.88);spool(0,0,36*E(147.93,149.55));pop();
 txt("前纺工序节选",564,282,23,slate);rowMarks(1034,523,.81);
 }else{
 loc(244,366,1);spool(0,0,40*E(150.83,154.92));pop();rowMarks(244,537,.88);
 for(int i=0;i<3;i++){
 double y=224+i*145,h=E(152.31+.72*i,153.16+.72*i);
 p(367,369);l(453,369);l(531,y);l(589,y);stroke(0xb8c9bd,3);
 if(h>.01){cairo_push_group(c);p(367,369);l(453,369);l(531,y);l(589,y);stroke(leaf,3.5);arr(598,y,0,leaf,11);
 yarnLine(616,y,162,i,18*h);txt(vector<string>{"纱支 Ⅰ","纱支 Ⅱ","纱支 Ⅲ"}[i],889,y,31,ink);stamp(i,1054,y);if(i==2)stamp(3,1127,y);
 alpha(h);}}
 }
}
void labels(){
 bool back=T>=160.25;
 top("四张订单   /   假设推演",back?"从 D 箱，能查回哪张单？":"同一种纱，在哪一步分开？");
 double run=E(156.64,158.10),feed=E(158.,158.49);
 loc(196,375,.86);spool(0,0,run*32);pop();
 txt("纱支 Ⅲ",196,538,30,ink,1);txt("贴外箱标签",624,530,30,ink,1);
 for(int k:{0,1}){double y=k?483:254;
 loc(1089,y,.94);carton(0,0);pop();}
 for(double x:{356.,493.})roller(x,397,21,run*12);
 yarnLine(284,371,269,2,run*169);
 for(int i=0;i<2;i++){double x=mix(346+i*68,617+i*43,run);stamp(i+2,x,369,50);}
 for(int k:{0,1}){double y=k?489:260;double f=E(158.38+.30*k,159.37+.30*k);
 if(f>0){dash(6,6);p(700,371);bez(815,371,820,y,968,y);stroke(hue[k+2],3.5,min(1.,f*2));dash();
 tag(mix(624,1068,f),mix(371,y,ease(f)),k,mix(.5,1.,f),.1*sin(PI*f));}}
 press(624,371,wave(158.17,159.08));
 if(back){
 double a=E(160.40,160.92),u=E(161.31,162.66),b=E(162.67,163.9);
 rim(977,430,180,116,purple,9,4,a);
 double v=E(162.37,162.85);
 if(v>0){cairo_push_group(c);dash(5,6);p(542,370);bez(503,369,486,236,444,236);stroke(purple,3.5);dash();
 paper(277,174,168,125);rect(278,175,166,7,purple,4);txt("原单 D",361,223,30,purple,2);barcode(303,257,115,24,ink);alpha(v);}
 double x=mix(966,700,u),y=489-118*ease(u);
 if(b>0){x=mix(545,444,b);y=370-134*ease(b);}
 auto cubic=[](double p,double q,double r,double s,double t){double z=1-t;return z*z*z*p+3*z*z*t*q+3*z*t*t*r+t*t*t*s;};
 if(!b)x=cubic(968,820,815,700,u);else x=cubic(542,503,486,444,b);
 if(u>0){push();box(x,320,968-x,200);cairo_clip(c);p(700,371);bez(815,371,820,489,968,489);stroke(purple,5);pop();}
 if(b>0){push();box(x,210,542-x,183);cairo_clip(c);p(542,370);bez(503,369,486,236,444,236);stroke(purple,5);pop();}
 if(u>0){double fade=(1-E(162.51,162.67)+E(162.68,162.87))*(1-E(163.9,164.13));if(fade>.001){circ(x,y,18,purple,.21*fade);circ(x,y,10,purple,fade);circ(x,y,4,wh,fade);}}
 if(T>163.82){rim(277,174,168,125,purple,8,4,E(163.82,164.19));txt("再核对这张单的数量",702,205,28,purple,1,0,E(163.82,164.19));}}
}
