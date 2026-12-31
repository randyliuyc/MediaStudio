void spool(double x,double y,double motion){
 loc(x,y);ground(5,112,106,16);
 p(-66,-94);bez(-66,-123,66,-123,66,-94);l(109,97);bez(118,148,-118,148,-109,97);cairo_close_path(c);
 push();cairo_clip_preserve(c);
 grad(-106,0,110,0,{{0,0x405b68},{.13,0x7195a3},{.31,0xbbd1d5},{.57,0x83a5b4},{.82,0x486b7b},{1,0x263f52}});
 for(int i=-174;i<170;i+=3){
 double z=i+fmod(motion,3);
 p(-120,z-15);bez(-80,z+19,76,z+20,121,z-35);stroke(i%6?0x152e3b:wh,1.35,i%6?.33:.34);
 p(-125,z-36);bez(-48,z+17,60,z+12,121,z-8);stroke(0xcee2e8,1.15,.26);}
 pop();ell(0,-95,66,20,0x8eafbc);ell(-3,-96,59,16,0xc8d6d7,.42);
 ell(0,-96,41,13,0x586d74,.34);ell(0,-96,37,11,0x425c66,.8);
 p(-33,-132);l(-33,-96);bez(-33,-82,33,-82,33,-96);l(33,-132);cairo_close_path(c);
 grad(-33,0,33,0,{{0,0x957045},{.21,0xb69565},{.46,0xe2c494},{.8,0xb89468},{1,0x916a41}});
 ell(0,-132,33,10.5,0xf2d9a9);
 ell(0,-132,25.5,7.8,0x4d3628);
 ell(0,-130,23.2,5.9,0x30251e);
  pop();}
void tag(double x,double y,int k,double s=1,double a=0){
 loc(x,y,s,a);C col=k?purple:blue;
 shadow(-73,-38,146,76,6);rect(-73,-38,146,76,pap,6);
 rim(-73,-38,146,76,0xbbaf94,6,1.2);
 rect(-66,-31,61,62,col,4);txt(k?"D":"C",-35,0,46,wh,2);
 barcode(6,-20,54,24,ink);rect(6,12,49,3,col,1);rect(6,19,31,3,col,1);
 pop();}
void press(double x,double y,double phase){
 loc(x,y);ground(0,94,85,13);shadow(-82,-92,164,182,12);
 rect(-82,-86,164,180,0x203f44,14);
 box(-82,-94,164,172,14);grad(-75,-120,72,95,{{0,0x597970},{.51,0x315551},{1,0x164345}});
 rim(-80,-93,160,169,0x78968a,14,1.8);
 for(int i:{-1,1})for(int j:{-1,1})screw(i*66,j*68-8,.78);
 rect(-61,-23,122,54,0x0e282c,6);
 rect(-57,-15,114,33,0x789694,4);rect(-56,-10,112,24,0x203337,3);
 rect(-53,-14,106,8+19*phase,0xd3dcd1,2);
 circ(-11,50,4,0xb0cabd);circ(11,50,4,phase>.1?0xffc978:ice);
 txt("贴签",0,-56,24,0xf7f7e7,1);pop();}
