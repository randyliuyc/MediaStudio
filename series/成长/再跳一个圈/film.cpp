#include "stage.h"
void shoe(V p,M R,bool mom){
 F s=mom?1.22:1;
 auto P=[&](F x,F y,F z){return p+R*V{x,y,z}*s;};
 V c=mom?cream:rgb(0xd39a7b);
 ball(P(0,.025,.018),V{.05,.024,.089}*s,white,R);
 ball(P(0,.044,.015),V{.048,.035,.083}*s,c,R);
 ball(P(0,.043,.059),V{.047,.026,.044}*s,mom?white:rgb(0xffe3c3),R);
 ball(P(0,.064,-.01),V{.047,.038,.05}*s,c,R);
 for(int j=0;j<3;j++)line(P(-.025,.08-j*.005,.017+j*.014),P(.025,.08-j*.005,.017+j*.014),.005,white);
 for(int i:{-1,1})line(P(i*.045,.04,-.035),P(i*.046,.045,.028),.004,mom?trim:rgb(0xc67b59));
}
void pants(V hip,V knee,V ankle,bool mom){
 V col=mom?jeans:gold,light=mom?rgb(0x91afc7):rgb(0xf3b557);
 F r=mom?.09:.071;
 rod(hip,knee,r*1.13,r,col,28);
 rod(knee,ankle,r,r*.82,col,28);
 M R=along(knee-ankle);
 ball(ankle+R.y*.013,V{r*.9f,.026f,r*.9f},mom?rgb(0x496e98):rgb(0xd28b38),R);
 ball(ankle+R.y*.047,V{r*.91f,.026f,r*.91f},col,R*roll(.19));
 for(int i:{-1,1})line(ankle+R.y*.03+R.x*(i*r*.84),knee+R.x*(i*r*.98),.0022,light);
}
void sleeve(V sh,V el,V wr,bool mom){
 V c=mom?cream:ice;
 F r=mom?.067:.064;
 rod(sh,el,r*1.08,r,c,24);
 V d=(wr-el).unit();
 rod(el,wr-d*.035,r,r*.87,c,24);
 ball(wr-d*.052,{.061,.039,.059},c,along(d)*roll(.17));
 rod(wr-d*.039,wr-d*.013,.054,.047,mom?trim:navy);
 if(!mom){
  for(int j=0;j<2;j++){
   V off=V{0,0,.065}+X*(.015*j-.0075);
   V width=(el-sh).unit().cross(wr-el).unit(); V tangent=(el-sh).unit().cross(X).unit(); V acc=Z-(el-sh).unit()*(el-sh).unit().dot(Z); acc=acc.unit(); if(acc.len()<.5)acc=tangent; V off2=acc.cross((el-sh).unit())*(.015*j-.0075); line(sh+acc*.069+off2,el+acc*.064+off2,.004,navy);
   V next=(Z-d*d.z).unit(); V tail=next.cross(d)*(.015*j-.0075); line(el+next*.064+tail,wr-d*.065+next*.058+tail,.004,navy);
  }
 }
}
void fist(V p,M q,bool mom){
 F r=mom?.036:.032;
 ball(p,{r,r*1.12f,r},skin,q);
 for(int j=-1;j<=1;j++)ball(p+q*V{j*.016f,-.012,.019},{.012,.022,.015},skin,q);
 ball(p+q*V{-.022,.006,.026},{.014,.023,.013},skin,q*roll(-.6));
}
void jacket(V p,M R,bool mom){
 auto P=[&](F x,F y,F z){return p+R*V{x,y,z};};
 V c=mom?cream:navy;
 loft(p,R,c,{{-.037,0,0},{-.034,.137,.101},{-.024,.159,.126},{.01,.162,.128},{.08,.169,.133},{.2,.167,.127},{.288,.164,.106},{.322,.123,.081},{.33,0,0}});
 if(!mom){
  loft(p,R,white,{{.17,.167,.13},{.176,.17,.13},{.245,.172,.122},{.287,.171,.114},{.324,.126,.084},{.33,.07,.065}});
  loft(p,R,ice,{{.212,.176,.134},{.275,.18,.124},{.3,.171,.114},{.334,.118,.088},{.34,.05,.065}});
  for(int i:{-1,1}){
   line(P(.057*i,.213,.123),P(.065*i,.311,.101),.012,white);
   line(P(.104*i,.132,.102),P(.14*i,.061,.073),.007,sky);
  }
  ball(P(.092,.249,.108),{.025,.025,.006},navy,R*yaw(.46));
  ball(P(.092,.249,.114),{.015,.015,.006},rgb(0x7bc7b6),R*yaw(.46));
 }else{
  for(int i:{-1,1}){
   V a=P(.145*i,.298,.038),b=P(0,.2,.135);
   rod(a,b,.046,.009,white);
   line(P(.123*i,.31,.093),P(0,.203,.141),.005,trim);
   line(P(.09*i,.123,.112),P(.136*i,.065,.075),.005,trim);
  }
 }
 ball(P(0,.313,-.046),{.185,.061,.107},mom?white:sky,R);
 rod(P(0,.29,0),P(0,.415,0),.062,.063,skin);
 if(!mom)ball(P(0,.332,0),{.123,.042,.112},sky,R);
 F r=mom?.004:.019;
 line(P(0,-.018,.126),P(0,.17,.134),r,mom?trim:navy);
 line(P(0,.17,.134),P(0,mom?.205:.33,mom?.133:.114),r,mom?trim:navy);
 if(mom)dot(P(0,.182,.14),.009,white);
 else for(int j=0;j<3;j++)dot(P(0,j==0?-.01:.245+.029*j,j==0?.146:.139-.003*j),.008,sky);
}
void child(){
 const F start=4.72,end=5.10;
 F u=sat((T-start)/(end-start)),flight=4*u*(1-u),h=.176*flight;
 F squat=.10*pulse(4.46,.208)+.077*pulse(5.25,.165)+.023*pulse(3.81,.19)+.032*pulse(7.28,.18);
 F win=ease(6.42,7.07)-.86*ease(7.72,8.63);
 F look=ease(1.21,1.77)-ease(1.96,2.74)+ease(5.42,6.17);
 F down=ease(1.8,2.83)-ease(5.36,6.1);
 F body=.06+.38*look+.15*down;
 F bend=.065+squat*2.8+.066*down-.15*flight-.085*win;
 M R=yaw(body)*pitch(bend)*roll(.042*sin(3*T)+.07*win);
 V base=V{-.219,0,0}+V{.083,0,.439}*u;
 V pos=base+V{.008f*sinf(T*3),.432f+h-squat+.003f*sinf(5*T),-.105f*sq(squat/.10f)+.019f*flight+.041f*(pulse(4.73,.138)-pulse(5.10,.135))};
 jacket(pos,R,false);
 F sweep=-.83*pulse(4.40,.23)+1.04*pulse(4.93,.27)+.5*pulse(5.32,.25);
 for(int i:{-1,1}){
  V foot=base+V{.063f*i,.197f*flight,-.005f*i-.042f*flight};
  M S=yaw(.16+.19*i)*pitch(.27*flight-.14*pulse(5.035,.063));
  V hip=pos+yaw(body)*X*(.064*i),ankle=foot+S*Y*.11;
  V knee=joint(hip,ankle,.164,V{.29f*i+.15f,0,1});
  pants(hip,knee,ankle,false);shoe(foot,S,false);
  V sh=pos+R*V{i*.163f,.268,0};
  M A=yaw(body)*roll(i*(.26+.84*flight+win*(i>0?.72:1.38)+.083*sin(5*T+i)))*pitch(-sweep-.08);
  V el=sh-A.y*.148,wr=el-(A*pitch(-.27-.57*win)*roll(i*1.30*win)).y*.14;
  if(i>0){
    el=mix(el,sh+R*V{.015,-.113,.094},win);
    wr=mix(wr,sh+R*V{-.061,.001,.165},win);
  }
  sleeve(sh,el,wr,false);fist(wr+(wr-el).unit()*.024,A*roll(i*1.30*win),false);
 }
 F blink=max({pulse(1.33,.049),pulse(3.17,.053),pulse(5.17,.05),pulse(7.39,.09)});
 M H=yaw(.055+look*.86+.135*down)*pitch(.13+.425*down-.095*look-.22*flight+.10*pulse(5.28,.14)+.055*sinf(4*T))*roll(.035+.076*look);
 head(pos+R*V{0,.483,.022},H,false,.11+.29*look+.57*ease(5.36,6.31),blink,.9*look,0);
}
void mom(){
 F lower=ease(1.52,2.80),reach=lower-ease(3.04,4.08),hold=1-ease(2.87,3.37);
 F prep=ease(5.58,6.22);
 F clap=pulse(6.56,.121)+pulse(7.03,.124)+pulse(7.52,.13);
 F nod=pulse(6.62,.16)+pulse(7.09,.16)+pulse(7.58,.16)+1.55*pulse(8.19,.21);
 V hip={.515,.312,-.28},knee={.254,.087,-.195},ankle={.368,.092,-.519};
 pants(hip-X*.069,knee,ankle,true);shoe(ankle+V{0,-.029,-.032},yaw(2.88)*pitch(.65),true);
 pants(hip+X*.072,V{.609,.446,-.04},V{.664,.139,.052},true);
 shoe({.664,0,.052},yaw(-.17),true);
 ball(hip,{.18,.112,.155},jeans);
 M R=yaw(-.54-.06*prep)*pitch(.275+.711*reach+.06*nod+.028*sin(T*3))*roll(.05+.065*reach);
 V pos=hip+V{-.018f-.005f*reach,.045f-.025f*reach,.013f+.079f*reach};
 jacket(pos,R,true);
 F angle=.694*(1-lower);
 V dx=yaw(.22*(1-lower))*roll(angle)*X,dz=yaw(.22*(1-lower))*Z;
 V center=mix(V{.093,.012,.20},V{-.134,.012,.47},lower)+Y*(.224*sinf(angle)+.024*(1-lower)+.042*sin(lower*pi));
 torus(center,dx,dz,.224,.012,rgb(0x2587ef));
 V handle=center+dx*(.224*cosf(.54*lower))-dz*(.224*sinf(.54*lower));
 for(int i:{-1,1}){
  V sh=pos+R*V{.172f*i,.269,0};
  V rest=i<0?V{.305,.293,.011}:V{.485,.561,.136};
  if(i>0)rest=rest+V{.022,-.026,.02}*reach;
  V hand=i<0?mix(rest,handle+Y*.023,hold):rest;
  if(i<0)hand=hand+Y*(.083*sin(hold*pi));
  M C=yaw(-.82);
  V cp=V{.298,.642,.159}+C.x*(i*(.125-.104*clap))+Y*(.021*clap-.025*nod+.009*sin(T*5));
  F palms=prep-.36*ease(7.71,8.57);
  hand=mix(hand,cp,palms);
  V wr=hand+mix((sh-hand).unit()*.036,-Y*.045,palms);
  V el=joint(sh,wr,.26,V{i*.83f,-1,-.21});
  if(i>0)el=mix(V{.685,.49,.041}+V{-.015,.01,.026}*reach,el,prep);
  if(i<0){
    V bent=mix(V{.197,.463,-.032},V{.198,.253,.115},lower);
    V retract=mix(V{.235,.302,.026},V{.193,.407,-.125},1-reach);
    el=mix(mix(retract,bent,hold),el,prep);
  }
  sleeve(sh,el,wr,true);
  if(palms<.02)fist(hand,{},true);
  else{
   M P=C*roll(i*.37*(1-clap))*pitch(.25);
   ball(hand,{.023,.040f+.014f*palms,.039},skin,P);
   for(int j=-1;j<=1;j++)rod(hand+P*V{0,.019f,.016f*j},hand+P*V{0,.03f+palms*(.039f-.009f*abs(j)),.018f*j},.014,.011,skin);
   rod(hand+P*V{0,0,.023},hand+P*V{-.01f*i,.035,.05},.016,.012,skin);
  }
 }
 F down=1-ease(3.05,3.89)+.29*pulse(4.47,.28)+.38*pulse(5.23,.22);
 F blink=max({pulse(1.84,.054),pulse(3.42,.06),pulse(5.53,.05),pulse(7.58,.11)});
 M H=yaw(-.49-.50*ease(3.03,3.83)+.21*ease(4.68,5.35))*pitch(.43*down+.205*reach-.07+.125*nod-.145*pulse(4.91,.177))*roll(-.09-.073*prep);
 head(pos+R*V{0,.50,.006},H,true,.42+.54*prep,blink,-.8,.1*sinf(T*5)+.35*reach);
}
struct Pixel{F d=100; V c,n;};
int W,H;
const int S=1536;
vector<Pixel> img;
vector<F> shadow;
M cam,sun=along(Y); V camera;
F focus;
V project(V p,bool light){
 if(light)return {(sun.x.dot(p)*.465f+.5f)*S,(.59f-sun.y.dot(p)*.465f)*S,-sun.z.dot(p)};
 V v=p-camera;F d=-cam.z.dot(v);
 return {W*.5f+v.dot(cam.x)*focus/d,H*.5f-v.dot(cam.y)*focus/d,d};
}
template<bool light>void raster(const Tri& t){
 auto [a,b,c,col]=t;
 V A=project(a.p,light),B=project(b.p,light),C=project(c.p,light);
 V U=B-A,D=C-A;
 F det=U.x*D.y-D.x*U.y;if(fabs(det)<1e-6)return;
 int minx=max(0,(int)ceilf(min({A.x,B.x,C.x}))),maxx=min((light?S:W)-1,(int)max({A.x,B.x,C.x}));
 int miny=max(0,(int)ceilf(min({A.y,B.y,C.y}))),maxy=min((light?S:H)-1,(int)max({A.y,B.y,C.y}));
 F du=D.y/det,dv=-U.y/det;
 for(int y=miny;y<=maxy;y++){
 F u=(minx-A.x)*du-(y-A.y)*D.x/det,v=(minx-A.x)*dv+(y-A.y)*U.x/det;
 for(int x=minx;x<=maxx;x++,u+=du,v+=dv){
 if(u<0||v<0||u+v>1)continue;
 F d=A.z+u*U.z+v*D.z;
 if(light){F &z=shadow[y*S+x];z=min(z,d);}
 else{
 Pixel& px=img[y*W+x];
 if(d<px.d){V n=(a.n*(1-u-v)+b.n*u+c.n*v).unit();if(n.dot(cam.z)<-.02)n=-n;px={d,col,n};}
 }
 }
 }
}
vector<V> bg;
void backdrop(){
 bg.resize(W*H);
 F k=H/768.f;
 auto oval=[&](F x,F y,F w,F h,int c,bool rect=false){
 int l=max(0,int((x-w)*k)),r=min(W,int((x+w)*k));
 for(int j=max(0,int((y-h)*k));j<min(H,int((y+h)*k));j++)
 for(int i=l;i<r;i++)if(rect||sq((i/k-x)/w)+sq((j/k-y)/h)<1)bg[j*W+i]=rgb(c);
 };
 auto box=[&](F x,F y,F w,F h,int c){oval(x,y,w,h,c,true);};
 box(512,384,520,400,0xd3e6ec);
 for(int i=0;i<12;i++){
 int x=i*103-80;
 box(x,215,50,170+noise(i,4)*120,0xd8d8cd);
 for(int j=0;j<6;j++)box(x,j*60,36,19,0xb7c8c9);
 }
 box(222,165,365,320,0xe5bd88);
 for(int j=0;j<3;j++){
 for(int i=0;i<7;i++){
 int x=94*i-70;
 box(x,j*157,42,58,0xffe6bc);
 box(x,j*157,37,54,0x697b81);
 box(x,j*157-16,36,31,0x95adb0);box(x,j*157,3,55,0xf7dbb8);}
 box(222,j*157+66,367,9,0xc69568);box(222,j*157+59,377,8,0xffedc6);}
 box(475,140,75,277,0xf3d3a3);
 for(int i=0;i<85;i++){
 F x=680+noise(i,1)*368,y=noise(i,2)*315;
 if(i%16==0)box(x,348,12,164,0x9f7356);
 oval(x,y,62,65,i%3?0x8eaa79:0xc4c879);
 }
 box(510,605,530,212,0xd3d6c2);box(514,671,530,219,0xadd2ea);
 for(int i=0;i<19;i++){
 F x=i*61-35,y=470+noise(i,4)*57,s=.64+.33*noise(i,7);
 if(x>510&&x<845)continue;
 int top=vector<int>{0x797e9b,0xffe7ce,0x587897,0xeea573,0xb1cbdf}[i%5];
 for(int d:{-1,1}){oval(x+d*14*s,y-67*s,15*s,70*s,0x586077);oval(x+d*15*s,y,17*s,8*s,0xffedcf);}
 box(x,y-162*s,33*s,56*s,top);oval(x,y-202*s,39*s,34*s,top);
 oval(x,y-250*s,33*s,38*s,0x65414a);oval(x,y-241*s,27*s,26*s,0xe9b292);
 for(int d:{-1,1}){oval(x+d*36*s,y-170*s,13*s,43*s,top);oval(x+d*31*s,y-143*s,10*s,11*s,0xf6bf95);}
 }
 for(int i=0;i<90;i++){
 F x=noise(i,44)*1024,y=noise(i,18)*250;
 if(x>630)oval(x,y,5+noise(i,7)*16,6+noise(i,7)*14,i%2?0xffebb5:0xf6db83);
 }
 vector<V> a(bg.size());
 for(int pass=0;pass<6;pass++){
 int r=roundf(k*7);
 int m=pass%2?H:W,n=pass%2?W:H;
 for(int j=0;j<n;j++){
 auto idx=[&](int i){i=clamp(i,0,m-1);return pass%2?i*W+j:j*W+i;};
 V v{};for(int i=-r;i<=r;i++)v=v+bg[idx(i)];
 for(int i=0;i<m;i++){a[idx(i)]=v*(1.f/(2*r+1));v=v-bg[idx(i-r)]+bg[idx(i+r+1)];}}
 bg.swap(a);
 }
}
V taps[24];
vector<F> floorShade;
void softShadows(){
 int n=512;
 floorShade.resize(n*n);
 for(int y=0;y<n;y++)for(int x=0;x<n;x++){
   V uv=project(V{(x-256)/240.f,.002f,(y-256)/240.f},true);
   int i=uv.x,j=uv.y;
   floorShade[y*n+x]=i>=0&&i<S&&j>=0&&j<S&&shadow[j*S+i]<uv.z-.006f;
 }
 vector<F> work(n*n);
 for(int pass=0;pass<6;pass++){
  for(int j=0;j<n;j++){
    F acc=0;
    auto ix=[&](int x){x=clamp(x,0,n-1);return pass%2?x*n+j:j*n+x;};
    int r=9;
    for(int k=-r;k<=r;k++)acc+=floorShade[ix(k)];
    for(int i=0;i<n;i++){
     work[ix(i)]=acc/(2*r+1);acc+=floorShade[ix(i+r+1)]-floorShade[ix(i-r)];
    }
  }
  floorShade.swap(work);
 }
}
V shade(int x,int y){
 Pixel &a=img[y*W+x];F d=a.d;
 V dir=cam*V{(x-W*.5f)/focus,(H*.5f-y)/focus,-1};
 V p=camera+dir*d,n=a.n,col=a.c;
 bool ground=d>90;
 F bgMix=0;
 V back=bg[(int)clamp(y+(cam.z.y-.115f)*H*.89f,0.f,H-1.f)*W+int(clamp(x+cam.z.x*W*.47f,0.f,W-1.f))];
 if(ground){
 d=-camera.y/dir.y;if(d<0)return back;
 p=camera+dir*d;n=Y;
 bgMix=step(-.47,-2.02,p.z);
 if(bgMix>.999)return back;
 col=mix(rgb(0x88a9cb),rgb(0xa5c1da),sat(-p.z+.44));
 F mark=abs(p.x+.22+p.z*.21);
 col=mix(col,rgb(0xf9f6e2),.62*step(.016,.011,mark));
 if(p.x>.94)col=rgb(0xd8c5ac);
 F grain=(noise(floorf(p.x*507),floorf(p.z*507))-.5)*12+(noise(floorf(p.x*125),floorf(p.z*125))-.5)*6;
 col=col+one*grain;
 }
 V sp=project(p+n*.0025,true);
 F sh=0,ao=0;
 int sx=sp.x,sy=sp.y;
 if(sx>38&&sy>38&&sx<S-39&&sy<S-39){
 F depth=sp.z-shadow[sy*S+sx];
 F radius=clamp(depth*85.f,3.f,37.f);
 for(auto q:taps){
 F diff=sp.z-shadow[int(sy+q.y*radius)*S+int(sx+q.x*radius)];
 sh+=smooth((diff-.0015f)/(.003f+radius*.0013f));}
 sh/=24;
 }
 if(!ground||p.z>-.62){
 F rad=focus/d*.115f;
 for(auto q:taps){
 int i=x+int(q.x*rad*q.z),j=y+int(q.y*rad*q.z);
 if(i<0||j<0||i>=W||j>=H)continue;
 F b=img[j*W+i].d;if(b>90)continue;
 V v=dir*(b-d)+cam.x*((i-x)*b/focus)+cam.y*((y-j)*b/focus);
 F len=v.len();
 ao+=sat((v.dot(n)-.00055f)/(len+.0002f)-.06f)*sat(1-len*6.f);
 }
 ao=sat(ao*.085f);
 }
 if(ground){
 int xx=int(p.x*240+256),yy=int(p.z*240+256);
 if(xx>0&&xx<512&&yy>0&&yy<512)sh=.15*sh+.93*floorShade[yy*512+xx];
 auto occlude=[&](F x,F z,F w,F l,F m){ao=max(ao,m*sat(1-sqrtf(sq((p.x-x)/w)+sq((p.z-z)/l))));};
 for(int i:{-1,1})occlude(-.219+.083*sat((T-4.72)/.38)+.063*i,.439*sat((T-4.72)/.38)+.02,.119,.159,.92*(1-step(4.72,4.82,T)+step(5.01,5.11,T)));
 occlude(.664,.072,.132,.18,.87);occlude(.254,-.195,.174,.197,.8);
 occlude(.366,-.38,.147,.3,.57);
 ao=max(ao,.35f*sat(1-fabs(hypotf(p.x+.207,p.z)-.22f)/.031f));
 ao=max(ao,.35f*sat(1-fabs(hypotf(p.x+.134,p.z-.47)-.224f)/.031f)*ease(2.55,2.8));
 }
 if(!ground)ao=max(ao,.45f*step(.045,0,p.y));
 F key=sat(n.dot(sun.z)*.73+.27)*(1-.69*sh);
 F edge=powf(sat(1-n.dot(cam.z)),3.f)*sat(n.dot(V{.73,.53,-.45}));
 F spec=powf(sat(n.dot((sun.z+cam.z).unit())),27.f)*(1-sh);
 V ambient=V{.764,.748,.764}+V{.05,.07,.094}*n.y;
 V f=col*(ambient+V{.37,.339,.28}*key)+V{1,.80,.57}*(edge*69+spec*15);
 f=f*(one-V{.56,.605,.65}*ao);
 if(ground)f=mix(f,back,bgMix);
 return f;
}
void frame(){
 F drift=ease(.94,5.25)-.82*ease(5.3,8.75);
 F move=ease(1.34,4.22);
 F pan=.064*drift;
 cam=yaw(pan)*pitch(-.117-.213*drift-.052*move);
 V aim={.02f+.043f*move-.087f*(1-move),.556f-.078f*move+.014f*(1-move)+.046f*drift,.242f*move};
 camera=aim+cam.z*4.37;
 focus=H*(2.91-.326*drift-.033*move-.069*(1-move));
 sun=along(V{.45,1,.55},Z)*pitch(-pi/2);
 mesh.clear();child();mom();
 torus({-.207,.012,0},X,Z,.22,.012,rgb(0xee3c42));
 img.assign(W*H,{});shadow.assign(S*S,100);
 thread light([]{for(auto &t:mesh)raster<true>(t);});
 for(auto &t:mesh)raster<false>(t);light.join();softShadows();
 vector<unsigned char> bytes(W*H*3);
 atomic<int> line{0};vector<thread> jobs;
 for(int i=0;i<8;i++)jobs.emplace_back([&]{
 while(true){int y=line++;if(y>=H)break;
 for(int x=0;x<W;x++){
 V result=shade(x,y);
 F vig=1-.172*(sq((x-W*.5)/W)+sq((y-H*.5)/H));
 result=result*vig+one*((noise(x,y)-.5)*4);
 int j=(y*W+x)*3;
 for(F c:{result.x,result.y,result.z})bytes[j++]=clamp(c>236?236+20*(1-expf(-(c-236)/20)):c,0.f,255.f);
 }}});
 for(auto &j:jobs)j.join();
 fwrite(bytes.data(),1,bytes.size(),stdout);
}
int main(int argc,char** argv){
 W=atoi(argv[1]);H=W*3/4;backdrop();
 for(int j=0;j<24;j++){F a=j*2.39996,k=sqrtf((j+.4f)/24);taps[j]={sinf(a)*k,cosf(a)*k,k};}
 for(int j=2;j<argc;j++){T=atof(argv[j]);frame();}
}
