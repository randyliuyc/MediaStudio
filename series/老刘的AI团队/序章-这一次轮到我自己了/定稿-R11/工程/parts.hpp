void belt(double x,double y,double w,double move){
 loc(x,y);
 rect(0,-41,w,90,0x82958a,19);
 box(0,-44,w,85,18);grad(0,-44,0,41,{{0,0xDDE2CD},{.18,0xB7C8B9},{.78,0xC6D0BE},{1,0xA3B4A6}});
 push();box(0,-38,w,76,18);cairo_clip(c);
 for(int i=-1;i<=22;i++){double j=i*33+fmod(move,33.);
  box(j,-38,29,76,5);grad(j,0,j+29,0,{{0,0xb8c3b8},{.22,0xe3e8d8},{.44,0xf1f3e9},{1,0xb2c1b4}});
 }
 pop();
 for(int k:{-1,1}){rect(-1,k*41-4,w+2,7,0x607970,3);
  segment(3,k*41-4,w-4,k*41-4,0xf8fbf2,2);
  for(int j=0;j<=5;j++)screw(9+(w-18)/5*j,k*41,.56);}
 pop();}
void gate(double x,double y,double angle,bool verified){
 loc(x,y);ground(0,66,42,7);
 rect(-22,-83,44,21,0x8f9f93,8);rect(-16,58,32,19,0x334E49,6);
 for(int k:{-1,1}){rect(-27,k*66-13,54,26,0x204b44,6);screw(-15,k*66,.7);screw(15,k*66,.7);}
 loc(0,-63,1,angle);shadow(-14,-5,28,134,5,.45);
 rect(-14,-5,28,134,0xf6f2d9,4);rim(-14,-5,28,134,0x799684,4,1);
 for(int j=12;j<108;j+=26)poly({{-13,double(j+9)},{13,double(j)},{13,double(j+12)},{-13,double(j+21)}},verified?0x126c5b:0xac642f);
 circ(0,0,13,0x163d36);circ(0,0,8,verified?0xa4e1c7:brass);pop();pop();}
void carton(double x,double y){
 loc(x,y);ground(2,68,126,11);
 poly({{-113,-50},{-65,-82},{116,-82},{68,-50}},0xe4c290);
 poly({{68,-50},{116,-82},{116,37},{68,71}},0x9f7146);
 box(-113,-50,181,121,2);grad(-100,-66,53,106,{{0,0xe5bf89},{.77,0xc99a66},{1,0xbe8e5a}});
 for(int i=0;i<89;i++)segment(-111+i*2,-48,-111+i*2,68,0x572e19,.55,.058);
 poly({{-40,-50},{8,-82},{41,-82},{-7,-50},{-7,-12},{-40,-12}},0xfce3ac,.78);
 segment(-24,-51,24,-81,0xae814d,1.55);
 segment(-111,-50,67,-50,0xf8e3bc,2);
 segment(68,-50,68,69,0xf8d7a4,1.6);
 loc(92,32);cairo_matrix_t mat;cairo_matrix_init(&mat,1,-34./48,0,1,0,0);cairo_transform(c,&mat);cairo_translate(c,-92,-37);for(double j:{84.,100.}){segment(j,32,j,15,0x59381d,2);arr(j,11,-PI/2,0x59381d,7);}
 segment(79,37,107,37,0x59381d,1.8);pop();
 pop();}
