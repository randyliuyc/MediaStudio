const string phot="素材/";
const string r02="素材/";
int number=0;
void still(string f,double x=0,double y=0,double w=1280,double h=720,double a=1) {
 string key=f+to_string(x)+to_string(y)+to_string(w)+to_string(h);
 auto &pic=cache[key];
 if(!pic){
    cairo_t* save=c;
    pic=cairo_image_surface_create(CAIRO_FORMAT_ARGB32,WW,HH);c=cairo_create(pic);
    cairo_scale(c,1.5,1.5);art(f,x,y,w,h);cairo_destroy(c);c=save;
 }
 push();cairo_identity_matrix(c);cairo_set_source_surface(c,pic,0,0);cairo_paint_with_alpha(c,a);pop();
}
void stage(bool dark){
 rect(0,0,1280,720,dark?0x0d2331:cn);
 if(!dark)return;
 string f=number<6562?phot+"mill.png":number<8500?phot+"office.png":r02+"night2.png";
 still(f,0,0,1280,720,number<6562?.13:.075);
}
void note(string s,double x,double y,double w){
 cairo_set_font_face(c,fonts[0]);cairo_set_font_size(c,19);cairo_text_extents_t ext;cairo_text_extents(c,s.c_str(),&ext);w=ext.x_advance+22;rect(x,y,w,32,0x0c2028,2,.69);txt(s,x+11,y+15,19,0xf4f3ec,0,-1);
}
void deskShot(){
 still("素材/工作台合成.png");
 // Soft contact shadow and an antialiased inset over the original subpixel matte.
 push();cairo_set_line_join(c,CAIRO_LINE_JOIN_ROUND);
 for(auto [w,a]:vector<Pt>{{10,.105},{6,.20},{3.6,.52},{2,.74}}){
 p(538.7,23.4);l(982.9,22.8);l(990.4,272.2);l(536.5,274.25);cairo_close_path(c);stroke(0x151b26,w,a);
 }pop();
 note("AI 情境  /  屏内为脱敏实测截图",53,43,264);
 tone(560);
}
void summary(bool dev){
 top(dev?"TotalLINK Suite   /   项目进展":"序章   /   企业的实际难题",dev?"眼下，AI 团队正在开发":"把手里的项目一路拍下去");
 still(phot+(dev?"office.png":"roving.png"),65,181,747,379);
 txt(dev?"今天":"用得上",858,321,38,ink,2,-1);
 txt(dev?"把实际需求做踏实":"从车间的难题出发",858,381,30,leaf,1,-1);
}
void explain(){
 top("老刘的回顾   /   开发要求","交代清楚了什么？");
 still(r02+"write.png",65,175,560,380);
 for(int i:{0,1}){
   double a=E(i?336.01:331.06,i?336.51:331.43);
   if(!a)continue;
   double y=i?382:185;
   cairo_push_group(c);paper(665,y,546,157);
   rect(665,y,6,157,i?rust:leaf,3);
   txt(i?"代码怎样组织、怎样维护":"功能做成什么样",696,y+49,35,ink,2,-1);
   txt(i?"起初没讲细":"已经交代",696,y+110,31,i?rust:leaf,1,-1);alpha(a);
 }
}
void decision(){
 still(r02+"night2.png");
 rect(0,0,1280,720,0x0c1720,0,.56);
 txt("老刘的决定",111,145,35,0xf6f3e9,1,-1);
 segment(113,193,1161,193,0xf6eddc,1.4,.57);
 double a=E(398.34,398.68),b=E(399.49,399.86);
 txt("先把所有工作停下来，",107,305,75,0xfffaef,3,-1,a);
 txt("我要全面整改！",105,432,92,0xffedc5,3,-1,b);
 txt("据当晚记录改写   /   AI 情境",112,585,25,0xe6e6df,0,-1);
}
void frame(int k){
 number=k;T=k/30.;bool dark=false;
 if(k<113){
  still(r02+"dock.png");
  if(k<113){rect(49,49,441,171,0x10222b,4,.67);txt("开发正忙，",71,98,46,pap,3,-1);txt("他为什么叫停？",71,165,46,pap,3,-1);}
  note("AI 情境",49,239,86);tone(565);dark=true;
 }else if(k<1270||(k>=12824&&k<12938)){deskShot();dark=true;}
 else if(k<1982)summary(false);
 else if(k>=7567&&k<7821)summary(true);
 else if(k>=9932&&k<10249)explain();
 else if(k>=11471&&k<11608){still(phot+"construction.png");note("工地比喻  /  AI 情境",52,48,175);tone(555);dark=true;}
 else if(k>=11927&&k<12122){decision();return;}
 else if(k>=14083&&k<14233){still(phot+"cart-final.png");note("本人原声  /  AI 情境",53,43,188);tone(565);dark=true;}
 else {scene(k);return;}
 words(k,dark);
}
