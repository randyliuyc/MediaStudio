void cone(double x,double y,double scale,double motion=0){loc(x,y,scale);spool(0,0,motion);pop();}
void textile(int k){
 const string sec="色纺排产   /   四单示例";
 if(k<2199||k>=13884||k>=3208&&k<3304){
 bool ret=k>=13884,deck=k<2199;
 if(ret)headerV("回到车间   /   复试设想","排产员明天的活儿，","好排了吗？");
 else if(deck)headerV("排产员手边   /   订单示例",T<69.52?"排产员手里有一摞订单":"明天，先排哪张单？");
 else headerV(sec,"明天的活儿，怎么排？");
 for(int i=3;i>=0;i--){
 double t=(ret?463.22:68.39)+i*.126,f=ret||deck?E(t,t+1.06):1;
 loc(mix(493+32*i,305+465*(i%2),f),mix(805+33*i,ret?628+446*(i/2):603+491*(i/2),f),mix(1.68,ret?1.34:1.47,f));
 if(deck||ret)manual(0,0,i,(i-1.5)*.102*(1-f));
 else{double a=E(107.06+.26*i,107.74+.26*i);cairo_push_group(c);paper(-114,-139,228,278);stamp(i,0,-77,72);txt("色纺订单",0,5,33,ink,2);barcode(-68,52,136,41,slate);alpha(a);}
 pop();
 }
 if(ret)txt("拿这四张单，请排产员再排一次",540,1342,46,leaf,1,0,E(464.86,465.57));
 }else if(k<2483){
 bool done=T>=77.78;headerV("老刘的带队难题   /   示意",done?"交回来，谁来验收？":"程序写快了，谁来分工？");
 vertical(540,done?1005:655,done?655:1005,done?rust:leaf);
 terminal(540,501,"老刘",done?"怎么验？":"交代功能",1.46);
 terminal(540,1193,"AI 团队",done?"交回结果":"接收任务",1.46);
 double u=E(74.48,76.74)-E(77.9,79.59);
 loc(540,791+102*u,1.18);paper(-139,-71,278,142);rect(-139,-71,278,9,done?rust:leaf,3);txt(done?"能演示了":"一项功能",0,-20,36,done?rust:leaf,2);barcode(-80,20,160,30,ink);pop();
 txt("能演示，就能验收吗？",540,1366,43,rust,1,0,E(79.67,80.48));
 }else if(k<3208||k>=5501&&k<5714){
 bool future=k>5000;
 headerV(future?"智能体   /   未来设想":"车间难题   /   订单示例",future?"将来，智能体能替人核对吗？":T<98.6?"同一道并条，要排两遍吗？":"先拿两张订单，核对粗纱规格");
 if(!future&&T<98.6)txt("排产员每天要做的判断",540,1348,46,slate,1,0,E(94.6,95.18));
 double reveal=future?E(186.33,187.26):E(98.65,99.60),a=future?E(187.27,187.68):E(100.68,101.12);
 for(int i=0;i<2;i++){loc(500,578+i*469,1.52);yarnCard(0,0,i+2,reveal);pop();}
 if(a>0){
 cairo_push_group(c);p(803,704);l(922,704);l(922,1173);l(803,1173);stroke(teal,6);dot(922,938,44,leaf);
 txt(future?"调出订单，再对照同一栏":"两张单的规格相同，其他条件还得查",540,1348,47,leaf,1);alpha(a);
 }
 }else if(k<3537){
 bool show=T>114.29;headerV(sec,show?"颜色相同，纱有三种粗细":"四张单，都是同一种颜色");
 for(int i=0;i<4;i++){
 double x=311+i%2*461,y=558+i/2*511;
 cone(x+35,y,1.20);stamp(i,x-132,y-110,78);
 double a=E(114.29+i*.26,114.68+i*.26);
 if(a>0){cairo_push_group(c);yarnLine(x-133,y+195,266,min(2,i));txt(i==0?"纱支 Ⅰ":i==1?"纱支 Ⅱ":"纱支 Ⅲ",x,y+247,43,ink);alpha(a);}
 }
 }else if(k<3677){
 headerV(sec,T<120.4?"C 和 D，连纱也一样":"只差外箱上的标签");
 for(int i=0;i<2;i++){
 double y=570+503*i;stamp(i+2,130,y-132,78);cone(338,y,1.27);
 yarnLine(213,y+211,250,2);txt("纱支 Ⅲ",338,y+257,39,ink);
 loc(763,y+48,1.74);carton(0,0);double f=E(120.39+i*.23,121.35+i*.23);
 if(f>0){cairo_push_group(c);tag(-22,10-102*(1-f),i,.97,-.13*(1-f));alpha(min(1.,f*4));}pop();}
 segment(100,881,980,881,slate,2,.26);
 }else if(k<4046){
 headerV("按成品分别排   /   排程示意",T<126.23?"一张一张排，会怎样？":T<129.30?"相同的前纺，排了四遍":"排产员还得挑出哪些能合");
 string s[]={"拌棉","梳棉","并条","粗纱","细纱"};
 for(int i=0;i<5;i++){double x=288+159*i;double a=i<4?E(126.21+.27*i,126.66+.27*i):0;
 rect(x-75,418,150,867,0xdcece0,13,a);txt(s[i],x,491,43,ink,2);
 for(int j=0;j<4;j++){
 double y=655+j*174,r=E(122.54+.72*j+.049*i,122.99+.72*j+.049*i);
 if(r>0){cairo_push_group(c);if(!i)stamp(j,135,y,84);
 if(i<4){paper(x-65,y-44,130,88);segment(x-41,y,x+41,y,leaf,9);}
 else yarnLine(x-54,y,108,min(2,j));alpha(r);}
 }}
 }else if(k<4380){
 headerV(sec,T<140.18?"颜色一样，够了吗？":"假设四张订单都满足条件");
 cone(261,554,1.16);rowMarks(694,554,1.89);
 string a[]={"配方","原料","工艺","粗纱规格"},b[]={"配比相容","用料要求相容","前纺要求相同","后道可共用粗纱"};
 for(int i=0;i<4;i++){double y=803+154*i;
 segment(82,y-75,992,y-75,slate,2,.3);
 txt(a[i],103,y,47,ink,2,-1);txt(b[i],403,y,44,slate,1,-1,E(136.66+.63*i,137.07+.63*i));
 if(T>(i==3?144.36:141.59+.5*i))dot(932,y,33,leaf);}
 }else if(k<4518){
 headerV("四张订单   /   假设条件相容","四张订单，共用一段前纺");
 for(int i=0;i<4;i++){
 double x=196+i*228;stamp(i,x,454,94);
 p(x,521);bez(x,600,540,536,540,654);stroke(leaf,4,.61);}
 vertical(540,636,702);
 string ops[]={"拌棉","并条","粗纱"};

 for(int i=0;i<3;i++){double x=224+316*i,a=E(146.1+.65*i,146.62+.65*i);
 rect(x-130,717,260,135,0xdce8df,10);rect(x-130,717,260,135,leaf,10,a);txt(ops[i],x,782,52,a>.5?pap:ink,2);
 if(i<2)arrow(x+134,782,x+181,leaf);}
 vertical(540,861,945);cone(540,1154,1.41,T*4);
 txt("前纺工序节选",99,946,36,slate,0,-1);
 }else if(k<4692){
 headerV("四张订单   /   假设条件相容","前面一起做，细纱分几路？");
 cone(540,538,1.13);rowMarks(540,759,1.68);
 for(int i=0;i<3;i++){
 double x=234+305*i,t=152.31+i*.72,a=E(t,t+.59);
 p(540,827);bez(540,919,x,861,x,993);stroke(leaf,4,.27+.7*a);arr(x,995,PI/2,leaf,23);
 if(a>0){cairo_push_group(c);yarnLine(x-115,1050,230,i,T*7);txt(i==0?"纱支 Ⅰ":i==1?"纱支 Ⅱ":"纱支 Ⅲ",x,1142,45,ink);stamp(i,x-(i==2?56:0),1273,89);if(i==2)stamp(3,x+56,1273,89);alpha(a);}
 }
 }else if(k<4980){
 bool back=T>=160.25;headerV("四张订单   /   假设推演",back?"从 D 箱，能查回哪张单？":"同一种纱，在哪一步分开？");
 cone(281,627,1.32);txt("纱支 Ⅲ",281,854,39,ink);
 if(T<162.37)arrow(461,624,597,leaf);loc(767,599,1.49);press(0,0,wave(158.17,159.08));pop();txt("贴外箱标签",767,809,42,ink,1,0,back?0:1.-E(158.15,158.39)+E(159.67,159.94));
 for(int i=0;i<2;i++){
 double x=290+491*i;
 if(!back){p(770,862);bez(770,947,x,856,x,1033);stroke(i?purple:blue,5,.63);arr(x,1039,PI/2,i?purple:blue,25);}
 loc(x,1192,1.80);carton(0,0);pop();
 double f=E(158.38+.3*i,159.37+.3*i);if(f>0){cairo_push_group(c);tag(mix(760,x-40,f),mix(633,1210,f),i,1.73,-.103*(1-f));alpha(min(f*4,1.));}
 }
 if(back){
 double t=E(160.43,162.39);
 rim(542,1008,465,370,purple,20,6);
 dash(9,11);segment(782,1040,782,779,purple,5);dash();arr(782,762,-PI/2,purple,26);circ(782,1047-275*t,17,purple,1-t);
 double a=E(162.37,162.77);
 if(a>0){cairo_push_group(c);rect(62,398,521,548,cn);ticket(3,295,615,"原单","保留来源标识",purple,1.40);txt("再核对这张单的数量",318,880,46,purple,1,0,E(163.82,164.21));arrow(623,608,516,purple);alpha(a);}
 }
 }else if(k<5191){
 headerV("原 TotalLINK   /   据回忆绘制","原系统能管到哪一步？");
 double r=E(166.21,166.61);txt("示例单  Q-01",540,458,48,slate);
 string a[]={"生产来源","生产任务","生产排程"},b[]={"从哪张单来","安排哪道工序","安排机台、时段"};
 for(int i=0;i<3;i++){double y=654+294*i,t=166.21+1.7*i,v=E(t,t+.43);rowCard(y,a[i],b[i],leaf,v);if(i<2)vertical(540,y+94,y+184,leaf,v);}
 }else if(k<5501){
 headerV("合排与回查   /   设想",T<178.22?"哪几张能合，在哪里分？":"分开交货，怎么核对？");
 for(int i=0;i<4;i++){
 double x=188+233*i,a=E(175.91+.15*i,176.48+.15*i);
 stamp(i,x,468,92);p(x,540);bez(x,639,540,551,540,674);stroke(leaf,4,.8);
 p(540,964);bez(540,1108,x,965,x,1140);stroke(i==3?purple:leaf,4,a);
 if(a>0){cairo_push_group(c);stamp(i,x,1201,91);alpha(a);}
 }
 cone(540,830,1.08,T*3);
 double a=E(178.22,178.6);rim(819,1128,138,147,purple,13,5,a);txt("原单 D 的数量？",540,1344,53,purple,2,0,a);
 }else{
 headerV("老刘的判断   /   未来设想","将来，谁会用这套系统？","",true);
 terminal(540,546,"工厂原系统","保留现有系统",1.57);vertical(540,703,1015,ice,.72,true);
 double y=774+147*E(190.78,194.65);rect(345,y-63,390,126,pap,15);txt("Q-01",540,y,66,ink,2);txt("示例单",830,y,40,pap);
 ticket(-1,540,1185,"智能体","尝试调取订单",blue,1.48);txt("仍待验证",890,1182,41,brass,1,0,E(195.2,195.62));
 }
}
