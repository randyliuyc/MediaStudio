#include "rail.hpp"
void bin(double x,double y,double sc=1,bool mark=true){
 loc(x,y,sc);ground(7,78,126,11);
 poly({{-122,-57},{-71,-99},{125,-99},{86,-57}},0x709caa);
 poly({{-110,-61},{-68,-91},{108,-91},{74,-61}},0x153950);
 poly({{-67,-90},{-67,-63},{-106,-63}},0x315875);
 poly({{87,-53},{125,-96},{117,41},{79,77}},0x164255);
 box(-117,-51,203,128,4);grad(-115,-67,80,93,{{0,0x40758c},{1,0x225167}});
 for(int j=0;j<7;j++){double a=-111+30.9*j;rect(a,-41,7,115,0x163f57,3);segment(a+1,-41,a+1,72,0x83a7ad,2);}
 for(int j=0;j<2;j++){double h=j?59:-55;rect(-123,h,213,14,0x1a4559,4);segment(-119,h,87,h,0x82adb6,2.8);poly({{89,h},{124,h-42},{124,h-29},{89,h+14}},0x325f70);}
 if(mark){rect(-85,-23,134,62,pap,4);txt("P-01",-18,0,27,ink,2);barcode(-69,20,100,9,ink);}pop();}
void handover(){
 top("老刘的带队难题   /   示意",T<77.78?"程序写快了，谁来分工？":"交回来，谁来验收？");
 double a=E(74.48,76.74),b=E(77.9,79.59);
 for(int i=0;i<2;i++){double x=i?1055:225;
 terminal(x,354,i?"AI 团队":"老刘",i?(a<.98?"接收任务":"交回结果"):(b<.98?"交代功能":"怎么验？"),.91);}
 double x=523+226*(a-b);C col=T<77.78?leaf:blue;
 if(T<77.78)arrow(387,349,904,leaf);else arrow(904,349,378,blue);
 loc(x,349);paper(-118,-76,236,152);rect(-118,-76,236,9,col,4);txt(T<77.78?"一项功能":"能演示了",0,-15,32,col,2);barcode(-60,24,120,25,ink);pop();
 if(b>0){txt("能演示，就能验收吗？",640,537,32,rust,2,0,b);}
}
void team(bool late){
 top(late?"重组团队   /   做法示意":"带队开发   /   分工示意",late?"一项任务，先定谁负责":"这箱货，仓库收下了吗？");
 double a=late?E(444.43,445.51):E(262.78,263.96);
 bin(215,346,.91);txt("采购收货",208,516,29,ink,2);
 double u=late?446.35:265.33;
 if(a<.42){double lift=1-ease(a/.42);dash(6,8);rim(415,247,278,210,slate,10,2.3,lift);dash();txt(late?"谁来负责？":"谁来统筹？",554,350,31,slate,1,0,lift);}if(a>.42){a=ease((a-.42)/.58);cairo_push_group(c);arrow(337,348,398,leaf);ticket(-1,554,350,late?"负责人":"AI 项目总监",late?"按需安排成员":"统筹这项任务",leaf,.96);alpha(a);}
 for(int i=0;i<3;i++){
 double v=E(u+i*(late?.88:1.74),u+.62+i*(late?.88:1.74));if(v<=0)continue;
 double y=232+i*132;cairo_push_group(c);
 p(694,350);l(745,350);l(798,y);l(834,y);stroke(leaf,3);arr(841,y,0,leaf,11);
 paper(857,y-46,321,92);rect(857,y-46,7,92,leaf,3);txt(vector<string>{"前端","后端","运维"}[i],923,y,28,ink,2);
 segment(975,y-26,975,y+26,slate,1.4,.3);txt(vector<string>{"显示收货状态","核对收货记录","准备运行环境"}[i],1077,y,25,ink,1);alpha(v);}
}
void overloaded(){
 top("老刘的担心   /   情境推演","如果所有事都交给同一个 AI 呢？",true);
 terminal(632,386,"同一个 AI","采购收货",1.21);
 for(int i=0;i<3;i++){
 double g=E(270.46+.87*i,271.56+.87*i);if(!g)continue;
 double x=196+45*g,y=221+i*132;
 cairo_push_group(c);arrow(x+128,y,435,ice);rect(x-135,y-38,256,76,pap,6);txt(vector<string>{"界面怎么显示","收货如何核对","环境怎样准备"}[i],x-6,y,27,ink,2);alpha(g);}
 double f=E(273.73,274.72);if(f>0){cairo_push_group(c);dash(5,7);segment(833,352,924,352,ice,3);dash();txt("？",1046,306,85,brass,2);txt("会不会互相干扰",1054,414,27,pap);alpha(f);}
}
void compare(){
 top("从车间到软件   /   类比","两个功能，哪些规则可以共用？");
 loc(231,344,.81);spool(0,0,0);pop();txt("前纺工序",228,529,30,ink,2);
 dash(4,6);segment(445,198,445,539,slate,2);dash();
 for(int i=0;i<2;i++){
 double f=E(282.43+.47*i,283.13+.47*i);if(!f)continue;cairo_push_group(c);ticket(-1,714+229*i,322,i?"采购退货":"采购收货",i?"退回供应商":"送进仓库",i?blue:leaf,.75);alpha(f);}
 double f=E(284,284.78);if(f>0){cairo_push_group(c);p(714,422);l(714,451);l(945,451);l(945,422);stroke(leaf,3);segment(829,451,829,485,leaf,3);txt("共同规则？",829,528,33,rust,2);alpha(f);}
}
void direction(){
 bool back=T>=297.6,both=T>=300.48;top("采购业务   /   流向示意",both?"箱子没变，方向变了":back?"退货，箱子往回走":"收货，箱子进仓库");
 for(int i=0;i<2;i++){loc(153+974*i,362,1.50);factory(0,0,!i);pop();}
 double f=E(294.36,297.23)-E(297.96,300.10);
 double x=390+500*f;
 rail(261,452,760,x,.83,false);
 if(!back||both){arrow(325,214,960,leaf);txt("收货",640,179,27,leaf,2);}
 if(back){double y=both?515:214;arrow(960,y,325,blue);txt("退货",640,both?554:179,27,blue,2);}
}
void deskSessions(){
 top("停工复盘   /   记录整理","留下一个助手，先查清三件事");
 terminal(253,372,"项目审查","三个会话",1.02);
 for(int i=0;i<3;i++){
 double y=236+i*133;double f=E(412.52+.58*i,413.10+.58*i);
 if(!f)continue;cairo_push_group(c);
 p(421,353);l(472,353);l(528,y);l(567,y);stroke(leaf,3);arr(573,y,0,leaf,12);
 paper(589,y-53,574,106);
 double b[]={415.95,417.58,419.74};double h=E(b[i],b[i]+.42);rect(589,y-53,9,106,leaf,3);txt(vector<string>{"分支","待合并","工作区"}[i],694,y,32,ink,2);
 marker(810,y+7,295,h,0x1e996f);txt(vector<string>{"分别改了什么？","哪几项还在等？","还留了什么？"}[i],808,y,30,ink,1,-1,h);
 alpha(f);}
}
void retry(){
 top("老刘的打算   /   验收示意","拿同一张单，自己试一次");
 double f=E(451.87,453.6),g=E(453.32,453.95);double x=207+346*f;
 rail(88,485,603,x,.81,true);arrow(119,222,658,leaf);txt("送进仓库",387,182,27,leaf);
 terminal(954,347,"收货记录  P-01",g<.56?"未收货":"已收货",1.26);
 if(g>0){cairo_push_group(c);txt("同一单号，核对状态",944,531,30,leaf,1);alpha(g);}
}
void endBeat(){
 bool now=T>=462.78;
 top("回到车间   /   四单示例",now?"排产员明天的活儿，好排了吗？":"下次再试，看什么？");
 if(!now){for(int i=0;i<3;i++){double a=i?E(456.76+1.58*i,457.36+1.58*i):1;if(a<.01)continue;cairo_push_group(c);
 double x=249+393*i;ticket(-1,x,367,vector<string>{"怎么用 AI","哪里返工","改完再试"}[i],vector<string>{"谁来做","为何要改","怎样核对"}[i]);if(i)arrow(x-232,367,x-161,leaf);alpha(a);}
 }else{for(int i=0;i<4;i++){
 double x=229+274*i,f=E(463.73+i*.4,464.48+i*.4);
 loc(x,371,.87);spool(0,0,f*28);pop();stamp(i,x,195,49);yarnLine(x-84,534,168,min(i,2),f*18);}}
}
bool work(int k){
 if(k<2483)handover();
 else if(k<8324){if(T<270.39)team(false);else{overloaded();return true;}}
 else if(k<8587)compare();else if(k<9168)direction();else if(k<12662)deskSessions();else if(k<13702){if(T<450.86)team(true);else retry();}else endBeat();
 return false;
}
