void marker(double x,double y,double w,double f,C hue){
 if(f<=0)return;loc(x,y);poly({{-3,1},{w*f,-2},{w*f-4,16},{-8,17}},hue,.24);pop();}
void snippet(double x,double y,int n,double focus){
 loc(x,y);paper(-252,-157,504,314);rect(-219,-156,92,6,n?blue:leaf,2);
 for(int i=0;i<5;i++)circ(-236,-108+i*55,4,0xd0d8c8);
 txt(n?"02":"01",-204,-103,29,n?blue:leaf,2,-1);for(int i=0;i<3;i++)rect(-128,-119+i*11,337-i*44,5,0xacbcb1,2,.7);
 segment(-205,-64,207,-64,slate,1.4,.34);
 marker(-205,16,n?324:327,focus,n?0x498dac:0x28b395);
 txt(n?"先想好怎么验证":"反复出错，程序查",-205,3,40,ink,2,-1);
 for(int i=0;i<3;i++)rect(-205,78+i*15,414-i*i*28,5,0xbeccb9,2,.52);
 pop();}
void learn(){
 top("两份提示词   /   要点转述","老刘从别人那儿学到了什么？");
 double d=E(38.75,39.82);
 if(d<.99){loc(643,360,1,.085*(1-d));paper(-250,-155,500,310);pop();}
 snippet(640-288*d,361,0,E(39.25,39.95));
 if(d>.001){cairo_push_group(c);snippet(640+288*d,361-20*wave(38.75,39.82),1,E(40.15,40.88));alpha(E(38.75,39.01));}
}
void retest(){
 top("自动检查   /   批号假设推演","同一个改动，怎样查出漏改？");
 paper(104,180,1072,367);rect(104,180,1072,64,0x1d4c48,9);rect(104,225,1072,19,0x1d4c48);
 for(int i=0;i<4;i++)txt(vector<string>{"单据","批号","应该","实际"}[i],218+239*i,211,27,pap,1);
 for(int k=0;k<4;k++){
  double y=282+k*74;bool miss=k==3;double a=E(43.46+.91*k,43.82+.91*k),pass=E(42.05+.18*k,42.35+.18*k);C col=miss?rust:leaf;
  if(k>0)segment(143,y-37,1138,y-37,slate,k==2?1.7:1.1,k==2?.35:.17);
  if(miss)rect(112,y-34,1056,65,0xf8e4c6,3,a*.92);
  for(int i=0;i<5;i++)circ(120+k*0,y-20+10*i,2,0xd2dacd);
  txt(k%2?"退货":"收货",218,y,29,ink);txt(k<2?"B07":"空白",457,y,29,k<2?ink:rust,1);
  txt(k<2?"放行":"拦截",696,y,29,ink,1,0,pass);
  if(pass>0&&a<1)segment(922,y,948,y,slate,2.3,(1-a)*.44);
  if(a>0){cairo_push_group(c);txt(k==2?"拦截":"放行",935,y,30,col,2);dot(1085,y,19,col,!miss);alpha(a);}
 }
 double sy=245+295*E(43.04,46.98);
 if(T<47){segment(115,sy,1165,sy,teal,2.3,wave(42.94,47));}
 double v=E(47.45,48.15);
 if(v>0){double hi=E(48.62,49.23);rim(601,471,432,64,rust,9,2.5,hi);
 txt("改完再跑四项，既要拦得住，也要放得过。",640,573,25,leaf,1,0,v);}
}
void codePage(double x,double y,double f,int k){
 loc(x,y);paper(-121,-120,242,240);rect(-121,-120,242,7,slate,3);
 for(int j=0;j<9;j++){
 double yi=-84+j*21;double dx=-85+((j+k)%3)*11;
 if(j==4){
 rect(-106,yi-19,212,42,0xf3d7ac,3,.8*f);
 txt("同一条规则",0,yi,27,ink,2,0,.32+.68*f);
 }else if(abs(j-4)>1){
 rect(dx,yi-3,28,7,k?blue:leaf,3,.58);
 rect(dx+35,yi-3,78+((j*k+j)%4)*12,7,0x9eb0ae,3,.77);
 }}
 pop();}
void practice(){
 top("老刘的实践   /   过程示意","老刘给团队加了两项工作");
 double move=E(56.99,58.17),h=E(54.8,55.56),u=E(55.56,56.27);
 loc(640-290*move,377,1.07-.07*move);
 txt("盘点旧代码",0,-171,34,ink,2);
 codePage(-137,0,h,0);codePage(137,0,u,1);
 segment(-30,0,30,0,rust,2.8,u);circ(-30,0,4,rust,u);circ(30,0,4,rust,u);
 txt("找出重复的地方",0,166,30,rust,1,0,E(55.72,56.28));pop();
 if(move<=0)return;
 segment(640,193,640,558,slate,1.4,.28*move);
 loc(940+295*(1-move),377);cairo_push_group(c);
 txt("交给程序检查",0,-171,34,ink,2);
 paper(-233,-120,466,240);
 for(int i=0;i<3;i++){
  double y=-75+i*75;double f=E(58.16+i*.75,58.67+i*.75);
  if(i)segment(-196,y-37,200,y-37,slate,1,.2);
  circ(-180,y,10,slate,.45);
  rect(-143,y-4,178-i%2*42,9,0xa6b9af,4);
  rect(92,y-4,98,9,0xc1d0c7,4);
  if(f>0){circ(-180,y,11,leaf,f);circ(-180,y,5,pap,f);rect(-143,y-4,(178-i%2*42)*f,9,leaf,4,.8);}
 }
 double scan=E(58.15,60.58);if(scan>0&&scan<1)segment(-215,-99+193*scan,215,-99+193*scan,teal,2.8,wave(58.15,60.58));
txt("反复出现的问题，自动查",0,166,30,leaf,1,0,E(59.32,59.85));
 alpha(move);pop();
}
