#define main landscape_main
#include "scene.cpp"
#undef main
#include "cues.hpp"
static cairo_surface_t *film;
bool lowKey;
int K;
double fit(string s,int face,double size,double w){
 cairo_set_font_face(c,fonts[face]);cairo_set_font_size(c,size);
 cairo_text_extents_t e;cairo_text_extents(c,s.c_str(),&e);
 return size*min(1.,w/max(.01,e.x_advance));
}
void titleV(string s,double y,double z=78,int col=ink,int f=2,double o=1){
 txt(s,72,y,fit(s,f,z,928),col,f,-1,o);
}
void shotV(string file,double fx,double fy=.50,double zoom=1,double y=0,double height=1920,double a=1,double sy=0,double sh=0,double x=0,double width=1080){
 if(a<=0)return;
 auto im=film;
 if(file!=""){
 auto &buf=cache[pre+file+".png"];
 if(!buf)buf=cairo_image_surface_create_from_png((pre+file+".png").c_str());
 im=buf;
 }
 if(!im||cairo_surface_status(im)){fprintf(stderr,"image %s @ %d\n",file.c_str(),K);abort();}
 double w=cairo_image_surface_get_width(im),h=cairo_image_surface_get_height(im);
 if(sh==0)sh=file==""?876:h;
 double sc=max(width/w,height/sh)*zoom;
 double x0=clamp(fx*w-width/sc/2.,0.,max(0.,w-width/sc));
 double y0=sy+clamp(fy*sh-height/sc/2.,0.,max(0.,sh-height/sc));
 push();box(x,y,width,height);cairo_clip(c);cairo_translate(c,x-x0*sc,y-y0*sc);cairo_scale(c,sc,sc);
 cairo_set_source_surface(c,im,0,0);auto pat=cairo_get_source(c);cairo_pattern_set_filter(pat,CAIRO_FILTER_BILINEAR);cairo_pattern_set_extend(pat,CAIRO_EXTEND_PAD);cairo_paint_with_alpha(c,a);pop();
}
void veilV(double y,double h,double a){
 auto g=cairo_pattern_create_linear(0,y,0,h);
 for(auto [at,v]:vector<Pt>{{0,0},{.32,.21},{.73,.79},{1,1}})cairo_pattern_add_color_stop_rgba(g,at,.015,.065,.085,v*a);
 cairo_set_source(c,g);cairo_paint(c);cairo_pattern_destroy(g);
}
void headerV(string section,string title,string line="",bool dark=false){
 lowKey=dark;
 if(dark){shotV(T<250?"mill":"office",.43);rect(0,0,1080,1920,0x061f30,0,.92);}
 C sub=dark?0xc9dad8:slate;
 rect(74,127,9,42,dark?ice:leaf,3);txt(section,110,148,38,sub,1,-1);
 titleV(title,line==""?272:243,79,dark?pap:ink);
 if(line!="")titleV(line,340,79,dark?pap:ink);
 segment(75,1417,1005,1417,sub,2,.39);
}
void captions(int k){
 for(auto &s:cues)if(s.a*30<=k*1000&&k*1000<s.b*30){
  int n=s.lines.size();double y=1580-(n-1)*41,z=60;
  for(auto &a:s.lines)z=min(z,fit(a,0,60,930));
  for(auto &a:s.lines){
   if(lowKey)txt(a,541,y+3,z,0x02171c,0,0,.68);
   if(a=="AI 原生和可拆卸。"){
    cairo_text_extents_t e;cairo_set_font_face(c,fonts[0]);cairo_set_font_size(c,z);
    cairo_text_extents(c,a.c_str(),&e);double x=540-e.x_advance/2;
    for(auto p:vector<pair<string,C>>{{"AI 原生",leaf},{"和",ink},{"可拆卸",rust},{"。",ink}}){
    txt(p.first,x,y,z,p.second,0,-1);cairo_text_extents(c,p.first.c_str(),&e);x+=e.x_advance;}
   }else txt(a,540,y,z,lowKey?wh:ink,0);
   y+=82;
  }
 }
}
void vertical(double x,double y,double v,C col=leaf,double a=1,bool dashed=false){
 double sign=v>y?1:-1;
 if(dashed)dash(14,14);
 segment(x,y,x,v-17*sign,col,5,a);dash();arr(x,v,sign*PI/2,col,23,a);
}
void rowCard(double y,string mark,string line,C col=leaf,double a=1,bool ok=false){
 if(a<.005)return;
 cairo_push_group(c);paper(77,y-85,920,170);rect(77,y-85,10,170,col,5);
 txt(mark,126,y,fit(mark,2,50,288),col,2,-1);segment(433,y-46,433,y+46,col,2,.36);
 txt(line,477,y,fit(line,1,46,ok?407:488),ink,1,-1);if(ok)dot(930,y,32,col);alpha(a);
}
void panelV(int k){
 bool end=k>=14805;
 string bg="A·工作桌与空椅·无字上下两幅";
 shotV(bg,end?.69:.75,.54,1+E(end?493.5:48.23,end?501.5:53.23)*.035,0,end?635:712,1,end?668:0,end?662:664);
 txt("AI 创作 · 情境示意",76,end?689:769,32,slate,0,-1);
 if(end){
 double f=E(493.92,494.32),g=E(495.52,495.96);
 titleV("换你来定",786,50,leaf,2,f);
 titleV("功能能演示了，",905,95,ink,3,f);titleV("你会先验哪一步？",1026,95,ink,3,E(494.06,494.42));
 segment(76,1125,993,1125,leaf,2,.45*g);titleV("下集",1197,43,leaf,2,g);
 titleV("两款礼盒，同一种咖啡，能一起做吗？",1288,49,ink,1,g);
 txt("关注《老刘的 AI 团队》",540,1753,41,leaf,1,0,E(498.58,499.13));
 }else{
 double f=E(48.96,49.43);
 txt("老刘的 AI 团队",540,941+18*(1-f),121,ink,3,0,f);
 txt("伴随着 AI 一起成长",540,1105,55,leaf,1,0,E(49.84,50.24));
 segment(130,1221,950,1221,slate,2,.45*f);
 txt("Orca 团队头像",540,1298,39,slate,1,0,E(50.1,50.4));
 for(int i=0;i<9;i++){
 double a=E(50.15+i*.09,50.45+i*.09);
 double x=540+(i%5-(i<5?2.:1.5))*176,y=1447+175*(i/5)+13*(1-a);
 art(facesDir+names[i]+".png",x-77,y-77,154,154,a);
 }}
}
void photos(int k){
 lowKey=true;
 double zoom=1.014+.012*sin(.72*T);
 if(k<113){
 shotV("dock",.439-.022*E(0,3.8),.5,1+.042*E(0,3.8));veilV(695,1450,.86);
 titleV("开发正忙，",1093,90,pap,3);titleV("他为什么叫停？",1211,97,pap,3);titleV("AI 情境",1326,36,0xd9eae6,1);return;
 }
 if((k>=772&&k<946)||(k>=12662&&k<12824)||(k>=14341&&k<14451)){
 rect(0,0,1080,1920,0x0C2226);shotV("",.347,.43,1.02,0,741);shotV("",.733,.434,1.04,749,791);rect(0,741,1080,8,pap);veilV(1250,1540,.97);return;
 }else if((k>=1075&&k<1270)||(k>=12824&&k<12938)){
 shotV("工作台合成",.596,.5,1,0,678,1,0,322);rect(0,686,1080,1234,0x0c2026);shotV("工作台合成",.481,.5,1,686,637,1,285,435);
 rect(0,678,1080,8,cn);
 veilV(1085,1323,.94);titleV("AI 情境  /  屏内为脱敏实测截图",1361,36,pap,1);return;
 }else if((k>=11688&&k<11763)||(k>=11837&&k<11927)||(k>=12122&&k<12374)){
 rect(0,0,1080,1920,0x0c222e);shotV("",.405,.445,1.08,0,786);
 rect(0,786,1080,5,0x637b7b);
 txt("AI 团队",106,871,45,pap,1,-1);

 string state=k<11763?"多个窗口":k<11927?"准备输入":k<12244?"一个助手":"项目审查";
 if(k>=12122){
 rect(682,831,289,82,0x10544b,8);for(int j=-1;j<=1;j++)circ(725+13*j,866,3.7,pap);
 txt(state,772,871,41,wh,1,-1);
 }else if(k>=11837){
 rim(672,829,298,81,0x698790,8,2);txt(state,723,869,39,0xd2e8e9,0,-1);
 rect(910,846,4,48,ice,1,.55+.45*cos(2*PI*(T-394.6)));
 }else txt(state,966,871,39,0xc6d9dc,0,1);
 for(int i=0;i<9;i++){
 double x=540+(i%5-(i<5?2.:1.5))*180,y=i<5?1017:1251;
 double dark=E(404.74+.159*i,405.11+.159*i);
 rect(x-78,y-78,156,156,0xaec2cb,6,.26);
 art(facesDir+names[i]+".png",x-75,y-75,150,150,1-dark*.88);
 txt(names[i],x,y+109,35,pap,0,0,1-dark*.65);
 }
 segment(92,1431,985,1431,0x9ec8ce,2,.31);
 return;
 }else if(k>=11927&&k<12122){
 rect(0,0,1080,1920,0x0a181d);shotV("night2",.573,.5,1.012,0,1420);veilV(345,1300,1);
 titleV("老刘的决定",871,46,ice,1);segment(75,945,993,945,pap,2,.55);
 titleV("先把所有工作停下来，",1070,88,pap,3,E(398.34,398.68));
 titleV("我要全面整改！",1225,112,0xffedc5,3,E(399.49,399.87));
 titleV("据当晚记录改写  /  AI 情境",1426,39,0xcddbd9,0);return;
 }else if(k>=1597&&k<1682){
 shotV("场记B",.835,.5,1.015,0,1920,1,473,468);veilV(764,1570,.91);
 titleV("序章",1133,53,ice,1);titleV("这一次，",1286,106,pap,3);titleV("轮到我自己了",1435,111,pap,3);return;
 }else if(k<212)shotV("",.46);
 else if(k<316)shotV("",.505);
 else if(k<376||k>=1982&&k<2029)shotV("A4-隔窗侧脸",.38,.5,zoom);
 else if(k<499)shotV("",.374);
 else if(k<589||k>=14233&&k<14341)shotV("mill",.523,.5,zoom);
 else if(k<658)shotV("office",.425,.5,zoom);
 else if(k<772)shotV("",.64);
 else if(k<1075)shotV("",.605);
 else if(k<1372||k>=11374&&k<11471||k>=12938&&k<13053)shotV("write",.522,.5,zoom);
 else if(k<1447||k>=13053&&k<13236)shotV("",.752);
 else if(k<2598)shotV("",.483);
 else if(k<2698||k>=14673)shotV("",.334);
 else if(k<2792||k>=14451&&k<14556)shotV("roving",.72,.5,zoom);
 else if(k<6058)shotV("",.563);
 else if(k<8470){rect(0,0,1080,1920,0x0c2026);shotV("",.286,.46,1,0,671);shotV("",.811,.51,1,679,832);rect(0,671,1080,8,cn);veilV(1280,1511,.98);return;}
 else if(k<8815)shotV("",.491);
 else if(k<11608){shotV("construction",.35,.5,zoom);veilV(936,1500,.89);titleV("工地比喻  /  AI 情境",1355,37,pap,1);return;}
 else if(k<11688)shotV("",.257);
 else if(k<11837){rect(0,0,1080,1920,0x0a181d);shotV("night2",.573,.5,1+.012*E(392.1,394.57),0,1420);veilV(1010,1420,.99);return;}
 else if(k<14233){shotV("cart-final",.56,.5,zoom);veilV(995,1500,.87);titleV("本人原声  /  AI 情境",1355,37,pap,1);return;}
 else shotV("",.45);
 veilV(1090,1520,.84);
}
#include "textile.hpp"
#include "story.hpp"
extern "C" void portrait(unsigned char* out,unsigned char* src,int k){
 if(!fonts[0])start();
 film=src?cairo_image_surface_create_for_data(src,CAIRO_FORMAT_RGB24,1920,1080,7680):nullptr;
 auto image=cairo_image_surface_create_for_data(out,CAIRO_FORMAT_RGB24,1080,1920,4320);
 c=cairo_create(image);cairo_set_line_cap(c,CAIRO_LINE_CAP_ROUND);cairo_set_line_join(c,CAIRO_LINE_JOIN_ROUND);
 auto f=cairo_font_options_create();cairo_font_options_set_hint_style(f,CAIRO_HINT_STYLE_NONE);cairo_font_options_set_hint_metrics(f,CAIRO_HINT_METRICS_OFF);cairo_set_font_options(c,f);cairo_font_options_destroy(f);
 T=k/30.;K=k;lowKey=false;rect(0,0,1080,1920,cn);
 if((k>=1447&&k<1597)||k>=14805)panelV(k);
 else if(k>=2029&&k<2483||k>=2792&&k<5957||k>=13884&&k<14083)textile(k);
 else if(k>=1682&&k<1982||k>=6058&&k<8324||k>=8470&&k<8587||k>=8815&&k<11374||k>=12374&&k<12662||k>=13236&&k<13884)story(k);
 else photos(k);
 captions(k);
 if(cairo_status(c))abort();cairo_destroy(c);cairo_surface_flush(image);cairo_surface_destroy(image);if(film)cairo_surface_destroy(film);
}
