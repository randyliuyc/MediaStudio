#include "draw.hpp"
#include "desk.hpp"
#include "proof.hpp"
#include "objects.hpp"
#include "merge.hpp"
#include "crew.hpp"
#include "mill.hpp"
#include "work.hpp"
#include <map>
const string pre="素材/";
const string facesDir="素材/头像/";
const string logo="素材/totallink-logo.png";
const string side="素材/A4-隔窗侧脸.png";
const string plate=pre+"A·工作桌与空椅·无字上下两幅.png";
const string names[9]={"韩信","萧何","张择端","宋慈","李冰","张良","桑弘羊","苏轼","司马光"};
map<string,cairo_surface_t*> cache;
void art(string path,double x,double y,double w,double h,double a=1,int crop=0){
 if(a<=0)return;
 auto& im=cache[path];if(!im)im=cairo_image_surface_create_from_png(path.c_str());
 if(cairo_surface_status(im)){fprintf(stderr,"asset %s",path.c_str());abort();}
 double u=cairo_image_surface_get_width(im),v=cairo_image_surface_get_height(im);
 double y0=crop==2?668:0;if(crop)v=crop==1?664:662;
 double s=max(w/u,h/v);
 push();box(x,y,w,h);cairo_clip(c);cairo_translate(c,x+(w-u*s)/2,y+(h-v*s)/2-s*y0);cairo_scale(c,s,s);
 cairo_set_source_surface(c,im,0,0);cairo_pattern_set_filter(cairo_get_source(c),CAIRO_FILTER_BEST);cairo_pattern_set_extend(cairo_get_source(c),CAIRO_EXTEND_PAD);cairo_paint_with_alpha(c,a);pop();
}
void tone(double y=596){
 auto g=cairo_pattern_create_linear(0,y,0,720);
 cairo_pattern_add_color_stop_rgba(g,0,.01,.09,.12,0);cairo_pattern_add_color_stop_rgba(g,.48,.02,.10,.115,.78);cairo_pattern_add_color_stop_rgba(g,1,.02,.10,.115,.90);
 cairo_set_source(c,g);cairo_paint(c);cairo_pattern_destroy(g);
}
void packaging(bool end){
 double time=T-(end?493.5:1447./30);
 auto show=[time](double a,double d=.34){return ease((time-a)/d);};
 art(plate,0,0,1280,720,1,end?2:1);
 auto g=cairo_pattern_create_linear(0,0,end?880:685,0);
 cairo_pattern_add_color_stop_rgba(g,0,.974,.977,.937,.83);
 cairo_pattern_add_color_stop_rgba(g,.71,.974,.977,.937,.59);
 cairo_pattern_add_color_stop_rgba(g,1,.974,.977,.937,0);
 cairo_set_source(c,g);cairo_paint(c);cairo_pattern_destroy(g);
 txt("AI 创作 · 情境示意",73,60,24,slate,0,-1);
 if(!end){
  txt("老刘的",68,151,98,ink,3,-1,show(.78));txt("AI 团队",70,263,110,ink,3,-1,show(1.17));
  txt("伴随着 AI 一起成长",74,365,34,leaf,1,-1,show(1.65));
  txt("Orca 团队头像",75,417,22,slate,1,-1,show(1.87));
  for(int i=0;i<9;i++){
    double a=show(1.93+i*.092,.30);if(a<=0)continue;
    double x=75+(i%5)*84,y=447+84*(i/5)+7*(1-a);
    rect(x-2,y-2,76,76,pap,1,a);art(facesDir+names[i]+".png",x,y,72,72,a);
  }
 }else{
  txt("换你来定",73,142,37,leaf,1,-1,show(.24));
  txt("功能能演示了，",70,232,55,ink,3,-1,show(.42));
  txt("你会先验哪一步？",70,302,55,ink,3,-1,show(.56));
  double b=show(2.02,.44);
  segment(75,380,667,380,leaf,1.7,.4*b);
  txt("下集",74,427,28,leaf,2,-1,b);
  txt("两款礼盒，同一种咖啡，能一起做吗？",74,480,32,ink,1,-1,b);
  txt("关注《老刘的 AI 团队》",74,562,28,ink,0,-1,show(5.08,.55));
  tone(581);
 }
}
void manual(double x,double y,int i,double angle){
 loc(x,y,1,angle);
 paper(-131,-139,262,278);rect(-131,-139,262,8,hue[i],3);stamp(i,-77,-84,51);
 txt("订单",44,-84,32,ink,2);segment(-100,-34,100,-34,ink,1.3,.42);
 yarnLine(-96,12,192,min(i,2),0);barcode(-97,71,194,37,ink);pop();
}
void stack(bool returning){
 double b=returning?462.78:67.60;
 top(returning?"回到车间   /   复试设想":"排产员手边   /   订单示例",returning?"排产员明天的活儿，好排了吗？":T<69.52?"排产员手里有一摞订单":"明天，先排哪张单？");
 for(int i=3;i>=0;--i){
   double r=E(b+.90+.16*(3-i),b+1.98+.16*(3-i));
   if(returning)r=1;
   double x=mix(620.+13*i,202+292*i,r);
   double flag=returning&&i==3?E(464.6,465.21):0;
   manual(x,369+(1-r)*(i-1)*9-flag*12-9*4*r*(1-r),i,(i-1.5)*.065*(1-r));
 }
 if(returning)txt("拿这四张单，请排产员再排一次",640,551,29,leaf,1,0,E(464.86,465.57));
}
void dOrder(){
 nextAI();
 double q=E(214.77,215.47);
 if(q>0){cairo_push_group(c);rim(92,242,310,236,brass,10,3);segment(246,481,246,501,brass,3);
 txt("同一张订单 D",246,535,30,brass,1);alpha(q);}
}
void suite(){
 top("产品规划   /   设计思路","TotalLINK Suite");
 if(T>=219.22&&T<225.67)art(logo,978,62,232,47.367, min(E(219.22,219.48),1.-E(225.38,225.67)));
 segment(640,188,640,553,slate,1.6,.32);
 double q=E(220.72,221.52);
 for(int i=0;i<2;i++){
   double x=350+580*i;
   if(i&&!q)continue;cairo_push_group(c);
   if(!i){
    terminal(x-121,325,"智能体","预留查单能力",.79,true);
    dash(5,7);segment(x+6,311,x+95,311,leaf,3);dash();arr(x+96,311,0,leaf,13);
    loc(x+166,311);paper(-64,-74,128,148);txt("Q-01",0,-22,29,ink,2);barcode(-43,13,86,28,ink);pop();
   }else{
    terminal(x-104,325,"原系统","订单 Q-01",.86);
    double k=E(222.46,224.81);
    segment(x+25,310,x+55,310,slate,4);rect(x+51,293,11,34,slate,2);
    loc(x+135+51*k,310);shadow(-62,-65,124,130,9);rect(-62,-65,124,130,0xf2dfbd,9);
    rect(-73,-15,15,30,rust,1);segment(-80,-8,-72,-8,rust,3);segment(-80,8,-72,8,rust,3);txt("排产",0,-10,29,0x663719,2);segment(-33,25,33,25,rust,3);pop();
   }
   txt(i?"可拆卸":"AI 原生",x,462,40,i?rust:leaf,2);
   txt(i?"保留原系统，按需接入排产":"设计时就考虑智能体怎样查单",x,529,26,ink);
   alpha(i?q:1);
 }
}
void trial(){
 double q=E(249.30,249.76);
 top("排产规划   /   待验证","排程送回来，先核哪一项？");
 for(int i=0;i<2;i++){
   double x=i?952:324;paper(x-207,193,414,280);rect(x-207,193,414,7,i?blue:leaf,3);
   txt(i?"返回的排程（示例）":"原系统订单",x,248,28,slate,1);
   txt("Q-01",x,317,53,i?blue:leaf,2);
   segment(x-167,364,x+167,364,slate,1.4,.45);
   txt(i?"机台   /   时段":"原单号",x,411,30,ink,1);
 }
 double v=E(247.23,248.20);
 dash(7,6);segment(543,316,733,316,slate,3);dash();
 rect(592,276,94,80,cn,0);txt("？",652,316,48,rust,2);
 if(q>0){cairo_push_group(c);
 for(double x:{324.,952.})rim(x-126,280,252,76,leaf,6,3.6);
 txt("排产员先核单号，再核机台和时段",640,543,32,leaf,1);alpha(q);}
 else if(v>0){segment(211,356,211+224*v,356,leaf,4);segment(839,356,839+224*v,356,blue,4);}
}
void scene(int k){
 T=k/30.;bool dark=false;
 if(k>=2029&&k<2199)stack(false);else if(k>=6327&&k<6562){dOrder();dark=true;}else if(k>=6562&&k<6778)suite();else if(k>=7393&&k<7567)trial();else if(k>=13884&&k<14083)stack(true);else if(k>=9168&&k<9932){T-=305.5;if(k<9419)intro();else if(k<9659)demo(false);else if(k<9753)demo(true);else {inside();dark=true;}}
 else if(k>=10249&&k<11038){T-=305.5;if(k<10419)learn();else if(k<10735)retest();else practice();}
 else if(k>=11038&&k<11191)toolsDesk();
 else if(k>=11191&&k<11374){T=(k-11191)/30.*1.20;version();dark=true;}
 else if(k>=2792&&k<5957)dark=mill(k);
 else if(k>=6058&&k<6562){nextAI();dark=true;}else if(k>=6562&&k<7393)design();else dark=work(k);
 words(k,dark);
}

#include "plates.hpp"
int main(int argc,char** argv){
 start();
 auto im=cairo_image_surface_create(CAIRO_FORMAT_RGB24,WW,HH);c=cairo_create(im);
 cairo_scale(c,1.5,1.5);cairo_set_line_cap(c,CAIRO_LINE_CAP_ROUND);cairo_set_line_join(c,CAIRO_LINE_JOIN_ROUND);
 auto f=cairo_font_options_create();cairo_font_options_set_hint_style(f,CAIRO_HINT_STYLE_NONE);cairo_font_options_set_hint_metrics(f,CAIRO_HINT_METRICS_OFF);cairo_set_font_options(c,f);
 bool still=string(argv[1])=="still";
 for(int i=still?2:atoi(argv[1]);i<(still?argc:atoi(argv[2]));i++){
 int n=still?atoi(argv[i]):i;push();frame(n);pop();
 if(cairo_status(c))return 5;
 cairo_surface_flush(im);
 if(still)cairo_surface_write_to_png(im,("复审/spot"+to_string(n)+".png").c_str());
 else if(fwrite(cairo_image_surface_get_data(im),1,WW*HH*4,stdout)!=WW*HH*4)return 6;}
 return 0;
}
