void toolsDesk(){
 top("交付与交接   /   过程示意","工具多了，改动去了哪里？");
 for(int i=0;i<3;i++){
  double f=E(367.9+i*.68,368.53+i*.68);if(!f)continue;
  loc(260+i*380,354+24*(1-f));cairo_push_group(c);
  paper(-147,-128,294,262);rect(-97,-137,194,28,slate,5);
  for(int k=0;k<4;k++){double yy=-17+31*k;rim(-100,yy-10,19,19,slate,3);rect(-61,yy-5,132-k%2*38,10,0xadbeb7,3);double a=E(369.13+i*.6+.16*k,369.43+i*.6+.16*k);if(a>0)check(-90,yy,leaf,a*.92);}
  txt(vector<string>{"生成","盘查","交付前检查"}[i],0,-68,34,ink,2);alpha(f);pop();
  if(i){segment(47+380*i,357,80+380*i,357,leaf,3,f);arr(90+380*i,357,0,leaf,12,f);}
 }
}
