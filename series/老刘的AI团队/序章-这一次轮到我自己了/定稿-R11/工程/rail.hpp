// Parallel projection. The long direction is horizontal, +depth projects (38,-38).
void rail(double x,double y,double width,double cx,double scale,bool mark){
 loc(x,y);
 double len=width-60;
 poly({{0,0},{60,-60},{len+60,-60},{len,0}},0x314d57);
 poly({{len,0},{len+60,-60},{len+60,-40},{len,20}},0x435d66);
 rect(58,-68,len+3,9,0x405b64,2);
 segment(60,-68,len+60,-68,0x95a9af,2.5);
 int count=round(len/24);
 double pitch=len/count;
 for(int i=0;i<count;i++){
   double x0=i*pitch;
   loc(x0,0);cairo_matrix_t tr;cairo_matrix_init(&tr,1,0,-1,1,0,0);cairo_transform(c,&tr);
   box(.5,-60,pitch-1.4,61,2);
   grad(0,0,pitch,0,{{0,0x657c82},{.19,0x9cabad},{.41,0xe3e8e4},{.51,0xf8f9f5},{.81,0xaebdbd},{1,0x5a747c}});
   double spin=(cx-200)/(pitch*.50);
   if(cos(spin)>0){
     double a=pitch*(.5+.43*sin(spin));segment(a,-58,a,-2,0x345460,1.5,.29*cos(spin));
   }
   pop();
 }
 rect(-1,-1,len+1,21,0x58727b,2);rect(0,1,len,12,0x789097);
 segment(0,-1,len,-1,0xcbd8d6,2);
 for(int i=0;i<=6;i++)screw(9+i*(len-18)/6.,7.5,.76);
 pop();
 double cy=y-11-77*scale;
 loc(cx,cy,scale);
 poly({{-122,77},{86,77},{124,39},{132,39},{92,83},{-119,83}},0x0a202b,.45);
 poly({{86,-57},{124,-95},{124,39},{86,77}},0x183f55);
 poly({{-122,-57},{-84,-95},{124,-95},{86,-57}},0x6895a6);
 poly({{-104,-63},{-79,-88},{105,-88},{80,-63}},0x153950);
 poly({{-79,-88},{-79,-63},{-104,-63}},0x315875);
 box(-122,-57,208,134,2);grad(-122,0,86,0,{{0,0x2e5b74},{.38,0x40778d},{1,0x24516a}});
 for(int i=0;i<7;i++){double u=-117+32*i;rect(u,-54,7,127,0x173e56,2);segment(u,-52,u,70,0x74a1b4,2);}
 for(double z:{-57.,62.}){
   rect(-124,z,212,14,0x143e52,2);segment(-122,z,87,z,0x98bdc6,2);
   poly({{88,z},{126,z-38},{126,z-24},{88,z+14}},0x2d596e);
   segment(88,z,126,z-38,0x729ead,2);
 }
 if(mark){rect(-85,-23,134,62,pap,4);txt("P-01",-18,0,27,ink,2);barcode(-69,20,100,9,ink);}
 pop();
}
