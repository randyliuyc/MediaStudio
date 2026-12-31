void pathLine(double x,double y,double b,double f,C col=ice){
 if(f<=0)return;double d=mix(x,b,f);segment(x,y,d,y,col,4);circ(d,y,11,col,.32);circ(d,y,6,col);
}
void ticket(int i,double x,double y,string line,string name,C col=leaf,double s=1){
 loc(x,y,s);paper(-144,-107,288,214);rect(-144,-107,288,7,i<0?col:hue[i],3);
 if(i>=0){stamp(i,-94,-55,48);txt(line,-48,-56,29,ink,2,-1);}else txt(line,0,-56,31,ink,2);
 segment(-116,-16,116,-16,slate,1.5,.42);txt(name,0,27,27,col,1);barcode(-77,64,154,21,slate);pop();}
void terminal(double x,double y,string title,string hint,double zoom=1,bool bot=0){
 loc(x,y,zoom);ground(0,92,141,11);rect(-34,31,68,58,0x637978,6);rect(-77,82,154,10,0x425e5f,4);
 rect(-149,-111,298,179,0x415756,14);rect(-149,-116,298,177,0x1c4145,14);rect(-138,-106,276,154,0xeff4ea,7);
 txt(title,0,-63,31,ink,2);segment(-109,-27,109,-27,0xaebfb6,1.6);txt(hint,0,10,25,bot?blue:leaf,1);circ(0,55,3,ice);
 pop();}
void oldSystem(){
 if(T<173.02){
 top("原 TotalLINK   /   据回忆绘制","原系统能管到哪一步？");
 for(int i=0;i<3;i++){
 double x=242+398*i;double a=E(166.21+i*1.7,166.96+i*1.7);
 if(i){arrow(x-242,356,x-158,leaf,a);}
 if(!a)continue;cairo_push_group(c);ticket(-1,x,356-13*(1-a),vector<string>{"生产来源","生产任务","生产排程"}[i],vector<string>{"从哪张单来","安排哪道工序","安排机台、时段"}[i]);
 alpha(a);}
 txt("示例单  Q-01",640,527,28,slate,1,0,E(166,166.45));}
 else{
 top("老刘的追问   /   流程示意",T<178?"哪几张能合，在哪里分？":"分开交货，怎么核对？");
 for(int i=0;i<4;i++){
 double y=214+105*i;stamp(i,177,y);p(220,y);l(292,y);l(416,371);stroke(hue[i],3);
 double f=E(175.91,177.23);if(f>.01){cairo_push_group(c);p(829,371);if(i<2)l(970,y);else{l(917,476);l(966,476);l(1016,y);}l(1059,y);stroke(hue[i],3.2);arr(1066,y,0,hue[i],11);stamp(i,1113,y);alpha(f);}
 }
 arrow(418,371,537,leaf);loc(643,363,.82);spool(0,0,0);pop();
 arrow(740,371,828,leaf,E(175.38,175.98));txt("合排",388,492,28,ink);txt("分开",850,232,28,ink,1,0,E(175.89,176.56));
 double q=E(178.22,178.83);
 if(q>0){cairo_push_group(c);dash(8,6);segment(1063,565,210,565,purple,3);dash();arr(193,565,PI,purple,13);rect(487,535,307,53,0xf3f4eb,6);txt("原单 D 的数量？",640,561,28,purple,2);alpha(q);}
 }
}
void nextAI(){
 bool query=T<210.88;
 top(T<198.57?"老刘的判断   /   未来设想":query?"订单追溯   /   设计思路":"新软件   /   设计思路",T<198.57?"将来，谁会用这套系统？":query?"这批纱里，有多少属于 D？":"谁来查，都要对得上原单",true);
 if(T<198.57){
  terminal(1002,385,"工厂原系统","保留现有系统",1.12);
  ticket(-1,253,368,"智能体","尝试调取订单",blue);
  dash(9,8);segment(420,370,822,370,0xa3c6c4,3);dash();arr(416,370,PI,0xa3c6c4,13);
  double f=E(192.02,194.1);loc(719-155*f,370);rect(-80,-37,160,74,pap,8);txt("Q-01",0,-2,32,ink,2);pop();
  txt("示例单",719-155*f,451,25,pap,1);txt("仍待验证",638,540,29,brass,1,0,E(195.2,195.8));return;}
 ticket(3,247,360,"原单","保留来源标识",purple);
 loc(646,345,.91);spool(0,0,0);pop();txt("这批纱",646,508,28,pap);
 arrow(539,363,415,ice);pathLine(536,363,420,E(202.31,204.01));
 double now=E(204.94,205.66),later=E(207.78,208.65);
 if(now>0){cairo_push_group(c);terminal(1010,274,"排产员","今天就要查清",.83);arrow(877,265,770,ice);alpha(now);}
 if(later>0){cairo_push_group(c);rim(880,413,260,129,0x9bc7c4,10,2);txt("智能体",1010,450,29,pap,2);txt("未来也可能查",1010,501,23,brass);dash(5,7);segment(877,471,771,471,ice,3);dash();arr(766,471,PI,ice,12);alpha(later);}
}
void design(){
 if(T<225.93){
 top("TotalLINK Suite   /   设计思路","老刘用哪两个词概括？");
 double a=1,b=E(220.82,221.5);
 for(int i=0;i<2;i++){
  double x=359+i*562;C col=i?rust:leaf;double opacity=i?b:a;
  if(opacity==0)continue;cairo_push_group(c);
  if(!i){terminal(x,325,"智能体","调取业务信息",1,1);}
  else{for(int j:{-1,0,1}){double u=x+j*(91+33*E(224,225));shadow(u-41,260,82,97);rect(u-41,260,82,97,j==0?0x274e50:0xdebb84,6);
  for(int k=-1;k<2;k++){rect(u-28,296+13*k,56,6,j==0?0x89c0b9:rust,2);}}}
  txt(i?"可拆卸":"AI 原生",x,467,40,col,2);txt(i?"原系统保留，按需接入":"设计时就考虑智能体怎么用",x,535,26,ink);alpha(opacity);}
 return;}
 bool end=T>=238.75;
 top("产品规划   /   接口与结果待验证",end?"哪一部分，值得先接进来？":"工厂原系统保留，怎么用上排产？");
 terminal(273,350,"工厂原系统","保留现有系统",1.1);
 if(!end){
 double a=E(228.15,229.32),send=E(232.78,234.77),back=E(236.82,238.29);
 if(a>0){cairo_push_group(c);terminal(1007,350,"排产",T<235.24?"接收订单":"安排机台和时段",1.1);alpha(a);}
 if(T>229.0){dash(6,7);segment(450,298,824,298,slate,3,a);dash();arr(840,298,0,slate,14,a);}
 if(T>=231.30){double x=mix(526,726,send);rect(x-59,264,118,68,leaf,6);txt("Q-01",x,297,27,pap,2);}
 if(T>235.8){double q=E(235.8,236.36);cairo_push_group(c);arrow(830,419,448,blue);double x=mix(739,604,back);rect(x-79,386,158,66,blue,7);txt("Q-01 排程",x,419,25,pap,2);alpha(q);}
 txt(T<232.8?"按需要接入排产":T<236.78?"送去一张订单":"安排送回同一张单",641,537,28,leaf,1,0,E(228.65,229.5));}
 else{for(int i=0;i<2;i++){
 double a=E(238.73+.8*i,239.29+.8*i);if(!a)continue;cairo_push_group(c);double y=277+156*i;
 p(449,322);l(544,322);l(632,y);l(717,y);stroke(i?blue:leaf,3.5);arr(718,y,0,i?blue:leaf,12);
 paper(741,y-58,362,116);txt(i?"质量管理":"排产",922,y,34,i?blue:leaf,2);alpha(a);}
 txt("按需选择，逐项验证",640,551,30,rust,1,0,E(242.28,242.85));}
}
