#include "parts.hpp"
#include "fulltext.hpp"
void top(string section,string title,bool dark=false){
 C base=dark?pap:ink,sub=dark?0xB4D1CC:slate;
 stage(dark);
 rect(65,39,5,25,dark?ice:leaf,2);txt(section,85,51,23,sub,1,-1);txt(title,62,110,47,base,2,-1);segment(65,600,1215,600,sub,1.3,.32);
}
void alpha(double amt){auto a=cairo_pop_group(c);cairo_set_source(c,a);cairo_paint_with_alpha(c,amt);cairo_pattern_destroy(a);}
void paper(double x,double y,double w,double h,C edge=0xABBEB0){
 shadow(x,y,w,h,9,.75);rect(x,y,w,h,pap,9);rim(x,y,w,h,edge,9,1.6);
 segment(x+1,y+2,x+w-3,y+2,wh,2,.9);
}
void dot(double x,double y,double s,C hue,bool ok=1){
 circ(x,y,s,hue);if(ok)check(x,y,wh,s/18);else{segment(x-.37*s,y-.37*s,x+.37*s,y+.37*s,wh,s/5.5);segment(x+.37*s,y-.37*s,x-.37*s,y+.37*s,wh,s/5.5);}
}
void signboard(double x,double y,string name,C color,bool extra=0){
 loc(x,y);rect(-82,-26,164,52,color,7);txt(name,0,-1,27,pap,1);pop();}
void slip(double x,double y,bool filled){
 loc(x,y);cairo_scale(c,1,.94);paper(-109,-55,218,110);for(int i=0;i<6;i++)circ(-96,-40+16*i,3.5,0xd9dfce);
 txt("批号",-47,-11,25,ink,1);txt(filled?"B07":"空白",45,-12,31,filled?leaf:rust,2);
 segment(4,10,83,10,filled?leaf:rust,1.9);barcode(-74,23,72,14,slate);rect(14,26,64,5,0x93b2a6,2);pop();
}
void factory(double x,double y,bool isPlant){
 loc(x,y);rect(-41,-2,82,51,0x63868a,4);rect(-41,-8,82,55,0xe1e8dd,4);rim(-41,-8,82,55,0x698984,4,2);
 if(isPlant){
 rect(-28,-44,12,35,0x518381);rect(-29,-44,14,5,0x2f5457);
 for(int k=-1;k<2;k++){double a=k*27.;poly({{a-14,-2},{a+14,-24},{a+14,-2}},0x275c60);rect(a-8,8,14,11,0x6b918d,1);}
 rect(-13,28,26,19,0x4a7273,2);
 }else{
 poly({{-47,-2},{0,-29},{47,-2},{47,2},{-47,2}},0x215159);rect(-27,11,54,36,0x5b8080,1);
 for(int k=1;k<5;k++)segment(-25,11+6*k,25,11+6*k,0xd2e1d8,1.6);}
 segment(-47,49,47,49,ink,3);txt(isPlant?"供应商":"仓库",0,77,25,ink);pop();}
void copyPage(double x,double y,double flip,double s,double boxPos){
 loc(x,y,s);paper(-255,-176,510,352);rect(-255,-176,510,8,flip>=.5?blue:leaf,4);
 for(int i=0;i<7;i++)circ(-240,-121+i*44,4.9,0xd4dccc);
 txt(flip>=.5?"采购退货":"采购收货",-205,-119,34,flip>=.5?blue:leaf,2,-1);
 barcode(110,-136,105,32,slate);segment(-206,-78,213,-78,slate,1.6,.32);
 factory(-157,23,1);factory(157,23,0);
 segment(-85,58,85,58,slate,2.2,.45);
 loc(mix(-56,56,boxPos),24,.4);carton(0,0);pop();
 C hue=flip>=.5?blue:leaf;loc(0,-33);cairo_scale(c,(flip<.5?1:-1)*max(.005,abs(1-2*flip)),1);segment(-79,0,68,0,hue,4);arr(78,0,0,hue,15);pop();pop();
}
void intro(){
 top("老刘回忆   /   复制过程示意","货能收，也能退，就能验收吗？");
 double d=E(2.73,3.99),f=E(4.45,5.18),shift=E(1.86,3.37),b=E(.15,1.94);
 double x=640-292*shift;
 copyPage(x,365,0,1.04-.04*shift,b);
 if(d>0){cairo_push_group(c);copyPage(mix(x,932,d),365-20*wave(2.73,3.99),f,1,1-E(5.88,7.62));alpha(E(2.73,2.93));}
 if(d>.97){segment(622,363,653,363,slate,2.8);arr(661,363,0,slate,11);txt("复制",640,331,21,slate);}
 double hi=wave(4.3,5.84);if(hi>0)rim(714,213,174,66,blue,8,3,hi);
}
void demo(bool filled){
 top(filled?"批号规则   /   假设推演":"老刘的担心   /   假设推演",filled?"填好批号，两边都能过":"如果批号必填，留空会怎样？");
 for(int j:{0,1}){
  double a=filled?E(16.46+.53*j,18.16+.53*j):E(10.2,12.75);
  double b=filled?1:j?E(13.63,14.96):0;
  double x=348+(filled?504*a:186*a+j*318*b);
  double y=263+212*j;
  txt(j?"退货单":"收货单",144,y,31,ink,2);belt(228,y,765,x-348);
  double opened=filled?E(16.46+.53*j,17.06+.53*j):j*E(13.02,13.67);
  slip(x,y+6,filled);gate(668,y,-1.565*opened,true);
  bool ok=filled||j==0;double show=filled?E(17.87+.6*j,18.15+.6*j):j?E(14.76,15.06):E(12.64,13.03);
  if(show>0){cairo_push_group(c);loc(1102,y,.91+.09*show);dot(0,-24,25,ok?leaf:rust,ok);txt(filled?"放行":j?"误放行":"拦截",0,32,34,ok?leaf:rust,2);pop();alpha(show);}
 }
}
void chip(double x,double y,bool warm,double s=1){
 loc(x,y,s);C hu=warm?0xeabe76:0x7ae2cf;
 for(int j:{-1,1})for(int i=-3;i<=3;i++)rect(i*19-3,j*41-10,6,20,0xb0a888,2);
 rect(-86,-39,172,84,9,8,.44);rect(-86,-41,172,78,0x102933,7);rim(-86,-41,172,78,hu,7,1.8,.8);
 circ(-72,-28,3,hu);txt("规则",0,-4,30,hu,2);pop();
}
void circuit(double x,double y,bool common,double lift){
 loc(x,y);shadow(-261,-156,522,312,16,.6);rect(-261,-150,522,312,0x051923,16);
 box(-261,-156,522,309,16);grad(0,-156,0,155,{{0,0x24535c},{1,0x103d49}});rim(-261,-156,522,310,0x578282,16,1.6);
 for(int i:{-1,1})for(int j:{-1,1})screw(i*240,j*134,.93);
 for(int k=0;k<6;k++){int s=k%2?1:-1;double w=220-k*5;
 p(s*w,-110);l(s*w,55);l(s*(w-40),95);l(s*138,95);stroke(0x789c9b,2,.27);circ(s*w,-110,2,0xb0cebf,.38);}
 for(int k:{-1,1}){double dx=120*k;
  rect(dx-69,-123,138,50,0x092935,7);txt(k<0?"收货":"退货",dx,-99,26,pap);
  double end=common?0:dx;
  p(dx,-73);l(dx,-38);l(end,-38);l(end,8);stroke(common?ice:brass,4);
  circ(dx,-70,5,pap);
 }
 if(common)chip(0,45,0);else{chip(-120,45,1);chip(120,45,1);}
 if(lift<1){push();box(-256,-151,512,300,12);cairo_clip(c);
 double yp=-152-309*lift;box(-257,yp,514,302,11);grad(-240,yp,245,yp+242,{{0,0x436c72},{1,0x153941}});
 for(int k=-3;k<=3;k++)rect(-83,yp+150+k*12,166,5,0x0d303b,2);
 txt("演示通过",0,yp+66,33,pap,1);
 dot(0,yp+244,23,leaf);segment(-252,yp+300,252,yp+300,0x92aba2,4);pop();}
 pop();}
void inside(){
 top("看代码   /   两种可能的写法","演示结果相同，里面也一样吗？",true);
 double a=E(20.18,21.28),b=E(20.67,21.77);
 circuit(351,343,false,a);circuit(929,343,true,b);
 txt("各写一份",351,551,35,brass,2,0,a);txt("共用一份",929,551,35,ice,2,0,b);
}
