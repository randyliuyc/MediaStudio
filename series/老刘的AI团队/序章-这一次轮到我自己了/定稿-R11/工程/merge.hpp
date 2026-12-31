void vpage(double x,double y,double w,double h,C col, double a=1){
 double r=21; p(x+1,y);l(x+w-r,y);l(x+w,y+r);l(x+w,y+h);l(x,y+h);cairo_close_path(c);fill(col,a);poly({{x+w-r,y},{x+w-r,y+r},{x+w,y+r}},0x7998a1,a*.46);}
void vpaper(double x,double y,bool active){
 loc(x,y);
 shadow(-150,-124,304,248,9,1.45);
 rect(-139,-104,300,249,0x476778,7);
 rect(-145,-111,300,248,0x719399,7);
 rect(-150,-117,300,246,0x9eb6b3,7);
 vpage(-154,-126,304,246,0xf1f1e5);
 txt(active?"交付清单":"版本内容",-121,-84,28,ink,2,-1);
 segment(-122,-54,112,-54,0x9db2ac,1.6);
 for(int j=0;j<2;j++){double q=-31+j*36;circ(-109,q,10,0x49706a);check(-109,q,pap,.51);rect(-86,q-5,j?114:153,10,0xa5b8b0,3);}
 dash(8,6);rim(-124,36,241,63,0x587f82,6,2.3);dash();
 pop();}
void vchip(double x,double y,bool ok,double size=1,double a=0){
 loc(x,y,size,a);shadow(-119,-31,238,62,6,.7);rect(-119,-31,238,62,0xf6c576,6);
 segment(-66,-22,-66,22,0xaa6b2f,1.4);txt("这项改动",19,0,30,0x422b14,2);
 if(ok){circ(-92,0,17,ink);check(-92,0,pap,.79);}else{circ(-92,0,13,0xaf6a32);circ(-92,0,5,0xffe5b0);}
 pop();}
void version(){
 top("改动交接   /   流程示意","检查通过，就等于交到老刘手上了吗？",true);
 double ok=E(1.48,1.89),move=E(2.05,3.55),stop=E(3.35,3.98),proof=E(5.73,6.53);
 C dim=0xb5cacc;
 // Source clipboard
 loc(224,385);shadow(-148,-118,296,234,14,1.55);
 rect(-148,-118,296,235,0x243f51,14);rim(-148,-118,296,235,0x6e909c,14,2);
 rect(-129,-100,258,190,0x112e40,8);
 for(int i=0;i<3;i++){double y=-61+24*i;rect(-104,y,8,8,0x699394,2);rect(-78,y,i==1?172:116,7,0x537883,3);}
 rect(-37,101,74,4,0x9eb7bd,2);
 dash(5,6);rim(-114,18,228,57,0x5e8285,5,2);dash();pop();
 txt("开发端",224,213,30,pap,1);
 txt("改动去向",636,213,30,pap,1);
 txt("老刘手上的版本",1045,213,30,pap,1);
 vpaper(1045,382,false);
 // Two distinct routes and a break
 double h=431;segment(372,h,763,h,0x668a9c,3);
 for(int i=0;i<2;i++){double x=780+i*9;segment(x,270,x,505,0x8cafbd,1.5,.52);}
 for(int i:{-1,1}){double y=385+i*116;segment(458,y,761,y,0x71929c,1.1,.55);}
 dash(6,9);segment(796,431,883,431,dim,3,.67);dash();
 double x=mix(224,617,move);
 vchip(x,h,ok>.45,.93+.07*move+.037*wave(1.47,2.03),-.024*wave(2.07,3.6));
 if(ok>0){circ(137,550,16,ice,ok);check(137,550,ink,.83);txt("检查通过",242,550,29,ice,1,0,ok);}
 else txt("检查中",224,550,29,dim,1);
 if(stop>0){
 rect(746,386,10,88,brass,5,stop);txt("等待合并",614,550,29,brass,1,0,stop);
 }
 double lens=E(3.92,5.22);
 if(lens>0){
  loc(1042+106*(1-lens),450-60*(1-lens),.6+.4*lens);
  segment(49,49,100,100,0x122e3c,21,lens);segment(52,52,102,102,0xb78041,13,lens);
  circ(0,0,68,0xfffcf1,lens);arc(0,0,70);stroke(0x102d38,8,lens);arc(0,0,70);stroke(0xf7c881,3.5,lens);
  txt("?",0,-2,73,rust,2,0,lens);
  pop();}
 if(proof>0){txt("需要核对",1001,550,27,brass,1,0,proof);}
}
