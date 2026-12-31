#include <cairo.h>
#include <cairo-ft.h>
#include <cmath>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
#include <utility>
using namespace std;
using Pt=pair<double,double>;
using C=int;
using Stops=initializer_list<pair<double,C>>;
const double PI=M_PI;
const C ink=0x103636,leaf=0x116352, slate=0x47635F,blue=0x225F7A,purple=0x723F75,rust=0x905025,pap=0xFFFDF4,cn=0xF9F7F0,wh=0xffffff,teal=0x007775,ice=0x77E9DB,night=0x09283B,brass=0xEDB86A;
const int WW=1920,HH=1080;
cairo_t* c; cairo_font_face_t* fonts[4];FT_Library lib;FT_Face faces[4];
double T;
void start(){
 FT_Init_FreeType(&lib);
 if(FT_New_Face(lib,"素材/字体/SourceHanSerifCN-Heavy.otf",0,faces+3))abort();fonts[3]=cairo_ft_font_face_create_for_ft_face(faces[3],0);
 const char* names[]={"Medium","Bold","Heavy"};
 for(int i=0;i<3;i++){
 string fn=string("素材/字体/SourceHanSansCN-")+names[i]+".otf";
 if(FT_New_Face(lib,fn.c_str(),0,faces+i))abort();
 fonts[i]=cairo_ft_font_face_create_for_ft_face(faces[i],0);}
}
void push(){cairo_save(c);}void pop(){cairo_restore(c);}
void loc(double x,double y,double s=1,double a=0){push();cairo_translate(c,x,y);cairo_scale(c,s,s);cairo_rotate(c,a);}
void color(C k,double a=1){cairo_set_source_rgba(c,((k>>16)&255)/255.,((k>>8)&255)/255.,(k&255)/255.,a);}
void p(double x,double y){cairo_move_to(c,x,y);}void l(double x,double y){cairo_line_to(c,x,y);}
void bez(double x,double y,double u,double v,double a,double b){cairo_curve_to(c,x,y,u,v,a,b);}
void stroke(C k,double w=2,double a=1){color(k,a);cairo_set_line_width(c,w);cairo_stroke(c);}
void fill(C k,double a=1){color(k,a);cairo_fill(c);}
void box(double x,double y,double w,double h,double r=0){
 if(!r){cairo_rectangle(c,x,y,w,h);return;}
 r=min(r,min(h,w)*.5);cairo_new_sub_path(c);cairo_arc(c,x+w-r,y+r,r,-PI/2,0);cairo_arc(c,x+w-r,y+h-r,r,0,PI/2);cairo_arc(c,x+r,y+h-r,r,PI/2,PI);cairo_arc(c,x+r,y+r,r,PI,PI*1.5);cairo_close_path(c);}
void rect(double x,double y,double w,double h,C k,double r=0,double a=1){box(x,y,w,h,r);fill(k,a);}
void rim(double x,double y,double w,double h,C k,double r=0,double width=2,double a=1){box(x,y,w,h,r);stroke(k,width,a);}
void segment(double x,double y,double a,double b,C k,double w=2,double opacity=1){p(x,y);l(a,b);stroke(k,w,opacity);}
void arc(double x,double y,double r){cairo_new_sub_path(c);cairo_arc(c,x,y,r,0,2*PI);}
void circ(double x,double y,double r,C k,double a=1){arc(x,y,r);fill(k,a);}
void ell(double x,double y,double a,double b,C k,double alpha=1){loc(x,y);cairo_scale(c,a,b);circ(0,0,1,k,alpha);pop();}
void poly(initializer_list<Pt> pts,C k, double alpha=1){bool first=true;for(auto [x,y]:pts){if(first)p(x,y);else l(x,y);first=false;}cairo_close_path(c);fill(k,alpha);}
void grad(double x,double y,double u,double v,Stops stops,double a=1){
 auto pat=cairo_pattern_create_linear(x,y,u,v);
 for(auto [s,k]:stops)cairo_pattern_add_color_stop_rgba(pat,s,((k>>16)&255)/255.,((k>>8)&255)/255.,(k&255)/255.,a);
 cairo_set_source(c,pat);cairo_fill(c);cairo_pattern_destroy(pat);}
void shadow(double x,double y,double w,double h,double r=3,double strength=1){for(int i=1;i<=12;i++)rect(x-i*.71,y+5-i*.38,w+1.65*i,h+1.48*i,0x071B25,r+i,.012*strength);}
void ground(double x,double y,double w,double h){for(int z=1;z<=16;z++)ell(x+z*.8,y+z*.5,w*.74+z*w*.032,h*.57+z*h*.056,0x1A2821,.017);}
void dash(double a=0,double b=0,double phase=0){double d[]={a,b};cairo_set_dash(c,d,a?2:0,phase);}
double sat(double a){return clamp(a,0.,1.);}
double ease(double v){v=sat(v);return v*v*(3-2*v);}
double E(double a,double b){return ease((T-a)/(b-a));}
double mix(double a,double b,double f){return a+(b-a)*f;}
double wave(double a,double b){return sin(PI*sat((T-a)/(b-a)));}
void txt(string s,double x,double y,double z,C col,int face=1,int align=0,double alpha=1){
 if(alpha<=0)return;auto f=fonts[face];cairo_set_font_face(c,f);cairo_set_font_size(c,z);cairo_text_extents_t e;cairo_text_extents(c,s.c_str(),&e);
 double ref=align==0?-e.x_advance/2:(align==-1?0:-e.x_advance);
 color(col,alpha);p(x+ref,y+z*.37);cairo_show_text(c,s.c_str());cairo_new_path(c);}
void screw(double x,double y,double s=1){loc(x,y,s);circ(0,0,6,ink,.68);circ(-.6,-.9,4.5,0xb9c8bf);segment(-2.5,1.1,2,-2,0x426564,1.6);pop();}
void arr(double x,double y,double angle,C col,double sz=10,double a=1){loc(x,y,sz,angle);poly({{-1,-.65},{.18,0},{-1,.65},{-.78,0}},col,a);pop();}
void check(double x,double y,C col,double s=1){loc(x,y,s);p(-10,0);l(-3,7);l(11,-8);stroke(col,4);pop();}
void stage(bool dark);
void header(int n,string label,string title,bool dark=false){
 C fg=dark?pap:ink,mut=dark?0xAECECE:slate;
 stage(dark);
 for(int j:{-1,1}){double x=640+j*575;segment(x,171,x,187,mut,1.3,.45);segment(x-j*16,171,x,171,mut,1.3,.45);segment(x,574,x,590,mut,1.3,.45);segment(x-j*16,590,x,590,mut,1.3,.45);}
 rect(62,39,6,23,dark?ice:teal,2);txt("0"+to_string(n)+"   /   "+label,83,50,22,mut,1,-1);
 txt(title,60,109,48,fg,2,-1);
 segment(64,617,1216,617,mut,1.5,.25);}
void caption(string s,bool dark=false,double a=1){txt(s,640,659,34,dark?pap:ink,1,0,a);}
void cap(initializer_list<pair<double,string>> words,bool d=false){auto it=words.begin();for(;it<words.end();++it){double t=it->first,end=it+1==words.end()?100:(it+1)->first;if(T>=t&&T<end){caption(it->second,d,(t?E(t,t+.23):1)*(1-E(end-.17,end)));return;}}}
void barcode(double x,double y,double w,double h,C col){
 for(int n=0;n<46;){int k=1+(n*13+1)%3;rect(x+n*w/48.,y,k*w/48.,h,col);n+=k+1+n%2;}}
void roller(double x,double y,double r,double spin){
 loc(x,y,r/40);circ(0,4,41,ink,.18);circ(0,0,40,0x466265);
 arc(0,0,37);grad(-23,-32,21,34,{{0,0xfffffd},{.42,0xb9cdca},{1,0x778c8d}});
 circ(0,0,29,0x344e55);circ(0,0,23,0xb2c3bd);
 circ(0,0,12,0x516766);circ(0,0,6,0xd6e2d8);
 cairo_rotate(c,spin);for(int i=0;i<3;i++){cairo_rotate(c,PI*2/3);circ(16,0,3.2,0x395254);}
 pop();}
