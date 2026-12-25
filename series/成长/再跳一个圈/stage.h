#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>
#include <thread>
#include <atomic>
using namespace std;
using F=float;
const F pi=M_PI;
F sat(F x){return clamp(x,0.f,1.f);}
F sq(F x){return x*x;}
F smooth(F x){x=sat(x);return x*x*(3-2*x);}
F step(F a,F b,F t){return smooth((t-a)/(b-a));}
struct V{
 F x=0,y=0,z=0;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator-()const{return {-x,-y,-z};}
 V operator*(F k)const{return {x*k,y*k,z*k};}
 V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
 F dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 F len()const{return sqrtf(dot(*this));}
 V unit()const{return *this*(1/max(.00000001f,len()));}
};
const V X{1},Y{0,1},Z{0,0,1},one{1,1,1};
V rgb(int c){return {F(c>>16&255),F(c>>8&255),F(c&255)};}
template<class T>T mix(T a,T b,F k){return a*(1-k)+b*k;}
struct M{
 V x=X,y=Y,z=Z;
 V operator*(V a)const{return x*a.x+y*a.y+z*a.z;}
 M operator*(M b)const{return {*this*b.x,*this*b.y,*this*b.z};}
};
M yaw(F a){return {{cosf(a),0,-sinf(a)},Y,{sinf(a),0,cosf(a)}};}
M pitch(F a){return {X,{0,cosf(a),sinf(a)},{0,-sinf(a),cosf(a)}};}
M roll(F a){return {{cosf(a),sinf(a),0},{-sinf(a),cosf(a),0},Z};}
M along(V d,V forward=Z){V y=d.unit(),x=y.cross(forward).unit(); if(x.len()<.8)x=y.cross(X).unit();return {x,y,x.cross(y)};}
F noise(int x,int y){unsigned a=x*1779033703u+y*3141592653u;a=(a^(a>>16))*0x7feb352du;a=(a^(a>>15))*0x846ca68bu;return (a^(a>>16))*2.3283064e-10f;}
struct Vert{V p,n;};
struct Tri{Vert a,b,c;V col;};
vector<Tri> mesh;
template<class Func>void grid(int n,int m,V col,Func fn){
 vector<Vert> v((n+1)*(m+1));auto g=[&](int i,int j)->Vert&{return v[i+(n+1)*j];};
 for(int j=0;j<=m;j++)for(int i=0;i<=n;i++)g(i,j).p=fn(i*2*pi/n,F(j)/m);
 for(int j=0;j<=m;j++)for(int i=0;i<=n;i++){
 auto &a=g(i,j); int r=clamp(j,1,m-1);
 V u=g((i+1)%n,j).p-g((i+n-1)%n,j).p;
 if(u.dot(u)<1e-14)u=g((i+1)%n,r).p-g((i+n-1)%n,r).p;
 a.n=u.cross(g(i,min(m,j+1)).p-g(i,max(0,j-1)).p).unit();
 if(i&&j){auto A=g(i-1,j-1),B=g(i,j-1),C=g(i-1,j);mesh.push_back({A,B,a,col});mesh.push_back({A,a,C,col});}
 }
}
void ball(V p,V r,V c,M R={},int N=24){
 grid(N,N/2,c,[&](F a,F h){F b=(h-.5)*pi;return p+R*(r*V{sinf(a)*cosf(b),sinf(b),cosf(a)*cosf(b)});});
}
void dot(V p,F r,V c,int N=16){ball(p,one*r,c,{},N);}
void rod(V a,V b,F r,F s,V c,int N=18){
 M R=along(b-a);
 grid(N,7,c,[&](F t,F h){bool hi=h>.5;F u=(h*7-(hi?4:3))*pi/6;
 return (hi?b:a)+R*V{sinf(t)*cosf(u),sinf(u),cosf(t)*cosf(u)}*(hi?s:r);});
}
void line(V a,V b,F r,V c){rod(a,b,r,r,c,12);}
template<class Func>void path(int count,F r,V col,Func fn){V p=fn(0.f); for(int j=1;j<=count;j++){V q=fn(F(j)/count);line(p,q,r,col);p=q;}}
struct Ring{F y,w,d,z=0;};
void loft(V p,M R,V c,vector<Ring> k,int N=40){
 grid(N,k.size()-1,c,[&](F a,F h){auto l=k[roundf(h*(k.size()-1))];return p+R*V{l.w*sinf(a),l.y,l.z+l.d*cosf(a)};});
}
void torus(V p,V x,V z,F rad,F tube,V col){
 grid(112,18,col,[&](F a,F h){F b=h*2*pi;return p+(x*sinf(a)+z*cosf(a))*(rad+tube*cosf(b))+z.cross(x)*(tube*sinf(b));});
}
V joint(V a,V b,F l,V pole){
 V d=b-a; V e=d.unit(); return (a+b)*.5+(pole-e*pole.dot(e)).unit()*sqrtf(max(.00008f,l*l-.25f*d.dot(d)));
}
const V hair=rgb(0x392635),lockc=rgb(0x49313b),skin=rgb(0xffbb90),pink=rgb(0xf38a78),dark=rgb(0x341f29),white=rgb(0xfff6de),navy=rgb(0x24335a),ice=rgb(0xa5d5fd),sky=rgb(0x6fa4de),jeans=rgb(0x6a90b2),gold=rgb(0xe5a043),cream=rgb(0xf4e2cc),trim=rgb(0xcdb699);
F T;
F ease(F a,F b){return step(a,b,T);}
F pulse(F a,F b){return expf(-sq((T-a)/b));}
void head(V p,M R,bool mom,F grin,F blink,F gaze,F sway){
 F s=mom?1.055:1;
 auto P=[&](F x,F y,F z){return p+R*V{x,y,z}*s;};
 auto B=[&](F x,F y,F z,V r,V c,M q={},int n=22){ball(P(x,y,z),r*s,c,R*q,n);};
 B(0,0,0,{.143,.145,.135},skin,{},56);
 B(0,.023,-.026,{.154,.158,.142},hair,{},48);
 if(mom){
  B(0,.092,-.105,{.129,.103,.094},hair);
  V root=P(0,.06,-.181);
  B(0,.059,-.18,{.06,.059,.047},rgb(0xdd774f));
  M q=R*roll(.55+sway)*pitch(.66+sway);
  V a=root-q.y*.132,b=a-q.y*.128+R.z*.035;
  rod(root,a,.048,.067,hair);rod(a,b,.067,.023,hair);
  rod(a-R.x*.048,b-R.x*.038+R.y*.025,.023,.006,lockc);
 }
 for(int i:{-1,1}){
  B(.137*i,-.016,.002,{.029,.037,.023},skin);B(.147*i,-.017,.019,{.012,.021,.006},pink);
  if(mom) B(.15*i,-.044,.02,{.008,.008,.008},white);
  B(.125*i,.047,.013,{.026,.073,.054},hair,roll(i*.13));
  if(mom) B(.127*i,-.015,-.053,{.025,.12,.036},hair,roll(i*.18));
 }
 for(int j=-5;j<=5;j++){
  F u=j/5.f,a=u*1.12f;
  F low=(mom?.051:.08)+.017*sq(u)+.005*sinf(5*j+1);
  V a1=P(.071*sinf(a),.154,.072*cosf(a)),a2=P(.142*sinf(a),low,.139*cosf(a));
  M q=along(a1-a2,R*V{sinf(a),0,cosf(a)});
  ball((a1+a2)*.5,V{.031,(a1-a2).len()*.56f,.021}*s,j%3==0?lockc:hair,q);
 }
 for(int i:{-1,1}){
  M f=yaw(.41*i);
  B(i*.056,.011,.124,{.0215f,.027f*(1-blink)+.001f,.0095},rgb(0xfff4de),f);
  if(blink<.94){
   F h=1-blink;
   B(i*.055+gaze*.005,.01,.129,{.0165f,.025f*h,.011},dark,f);
   B(i*.055+gaze*.005,.005,.138,{.011f,.011f*h,.003},rgb(0x70402a),f);
   B(i*.055+gaze*.005,.014,.139,{.011f,.014f*h,.003},rgb(0x281824),f);
   B(i*.055-.005+gaze*.005,.011+.011*h,.142,{.0047f,.0055f*h,.002},one*255,f);
  }
  path(5,.0028,dark,[&](F u){F a=(u-.5)*.045;return P(i*(.056+a),.010+(.026-.01*sq(2*u-1))*(1-blink)+.005*blink*sinf(pi*u),.135-.44*a);});
  path(4,.0035,hair,[&](F u){return P(i*(.039+.036*u),.049+.006*sinf(u*pi)+grin*.003,.124-.018*u);});
  B(i*.082,-.03,.105,{.025,.012,.004},rgb(0xf89982),yaw(.67*i)*pitch(-.21));
 }
 B(0,-.016,.134,{.013,.011,.009},rgb(0xf7a779));
 F w=.021+.012*grin;
 path(8,.0033,rgb(0x813838),[&](F t){F u=t*2-1;return P(u*w,-.057+u*u*(.006+.009*grin),.125);});
 if(grin>.01){
  B(0,-.057,.124,{w*.84f,.017f*grin,.004},rgb(0x8b3537),pitch(-.39));
  B(0,-.057-.009*grin,.124,{w*.57f,.006f*grin,.003},rgb(0xee7365),pitch(-.39));
  B(0,-.057+.009*grin,.131,{w*.72f,.0045f*grin,.002},white,pitch(-.39));
 }
}
