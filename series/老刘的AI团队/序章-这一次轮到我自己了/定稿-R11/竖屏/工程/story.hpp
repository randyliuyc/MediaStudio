void story(int k){
 if(k<1982||k>=7567&&k<7821||k>=9932&&k<10249){
 bool intro=k<1982,look=k>=9932;
 headerV(intro?"序章   /   企业的实际难题":look?"老刘的回顾   /   开发要求":"TotalLINK Suite   /   项目进展",intro?"把手里的项目一路拍下去":look?"交代清楚了什么？":"眼下，AI 团队正在开发");
 shotV(intro?"roving":look?"write":"office",look?.54:.50,.43,1.02+.015*cos(T*.64),390,look?496:632,1,0,0,77,925);
 if(look){
 rowCard(1024,"已经交代","功能做成什么样");rowCard(1230,"起初没讲细","代码怎样组织、怎样维护",rust,E(336.01,336.57));
 }else{
 titleV(intro?"用得上":"今天",1143,76,leaf);
 titleV(intro?"从车间的难题出发":"把实际需求做踏实",1275,61,ink,1);
 }
 }else if(k<6562){
 headerV(T<210.88?"订单追溯   /   设计思路":"新软件   /   设计思路",T<210.88?"这批纱里，有多少属于 D？":"谁来查，都要对得上原单","",true);
 cone(289,626,1.45);txt("这批纱",284,916,50,pap);
 arrow(468,636,555,ice);
 ticket(3,784,633,"原单","保留来源标识",purple,1.4);
 txt("同一张订单 D",780,920,48,brass,1,0,E(210.87,211.42));
 rowCard(1075,"排产员","今天就要查清",leaf,E(204.94,205.55));
 rowCard(1291,"智能体","未来也可能查",blue,E(207.78,208.44));
 }else if(k<6778){
 headerV("产品规划   /   设计思路","TotalLINK Suite");
 if(T>=219.22&&T<225.67)art(logo,680,115,316,316*98./480,min(E(219.22,219.48),1.-E(225.38,225.67)));
 for(int i=0;i<2;i++){
 double y=550+i*531,f=i?E(220.72,221.52):1;if(f<.002)continue;
 cairo_push_group(c);
 terminal(321,y,i?"原系统":"智能体",i?"订单 Q-01":"预留查单能力",1.31,!i);
 if(i){
 double x=875-102*f;rect(x-135,y-107,270,162,0xf0d6af,6);rect(x-170,y-55,37,52,rust,4);
 segment(x-195,y-42,x-170,y-42,rust,5);segment(x-195,y-14,x-170,y-14,rust,5);txt("排产",x,y-36,55,0x663719,2);
 }else{
 dash(10,12);segment(531,y-29,655,y-29,leaf,5);dash();arr(674,y-29,0,leaf,21);
 paper(703,y-153,234,252);txt("Q-01",820,y-73,51,ink,2);barcode(742,y+1,156,49,ink);}
 txt(i?"可拆卸":"AI 原生",540,y+184,61,i?rust:leaf,2);
 txt(i?"保留原系统，按需接入排产":"设计时就考虑智能体怎样查单",540,y+267,46,ink);
 alpha(f);}
 segment(76,881,1000,881,slate,2,.28);
 }else if(k<7393){
 bool many=k>=7180;headerV("产品规划   /   接口与结果待验证",many?"哪一部分，值得先接进来？":"工厂原系统保留，怎么用上排产？");
 terminal(540,552,"原系统","保留现有系统",1.59);
 if(!many){
 double f=E(232.78,234.77),g=E(236.82,238.29);bool back=T>=236.82;
 vertical(540,back?980:740,back?740:980,back?blue:leaf);
 double y=810+103*(f-g);
 rect(265,y-56,550,112,back?blue:leaf,8);
 txt(back?"排程   Q-01":"订单   Q-01",540,y,50,pap,2);
 terminal(540,1152,"排产","机台、时段",1.52);
 txt(T<232.8?"按需要接入排产":T<236.78?"送去一张订单":"安排送回同一张单",540,1360,43,leaf,1,0,E(228.65,229.5));
 }else{
 for(int i=0;i<2;i++){double x=292+i*496; p(540,742);bez(540,864,x,776,x,920);stroke(leaf,4);arr(x,932,PI/2,leaf,23);
 ticket(-1,x,1110,i?"质量管理":"排产","待验证",i?blue:leaf,1.36);}
 txt("按需选择，逐项验证",540,1332,47,leaf);
 }
 }else if(k<7567){
 headerV("排产规划   /   待验证","排程送回来，先核哪一项？");
 double a=E(249.30,249.79);
 for(int i=0;i<2;i++){double y=561+i*466;
 paper(109,y-185,844,370);rect(109,y-185,844,10,i?blue:leaf,4);
 txt(i?"返回的排程（示例）":"原系统订单",531,y-111,44,slate);
 txt("Q-01",532,y-8,81,i?blue:leaf,2);
 segment(195,y+58,867,y+58,slate,2,.37);txt(i?"机台   /   时段":"原单号",532,y+121,46,ink);
 rim(351,y-67,361,123,teal,7,4,a);}
 txt("？",552,796,64,rust,2,0,1-a);if(a>.5)dot(531,795,38,teal);
 txt("排产员先核单号，再核机台和时段",540,1328,47,leaf,1,0,a);
 }else if(k<8112||k>=13236&&k<13526){
 bool late=k>13000;headerV(late?"重组团队   /   做法示意":"带队开发   /   分工示意",late?"一项任务，先定谁负责":"这箱货，仓库收下了吗？");
 double a=late?E(444.43,445.17):E(262.78,263.52);
 bin(278,581,1.35);txt("采购收货",254,774,46,ink,2);
 if(a<1){dash(12,12);rim(534,417,440,332,slate,13,4,1-a);dash();txt(late?"谁来负责？":"谁来统筹？",754,581,46,slate,1,0,1-a);}
 if(a>0){cairo_push_group(c);arrow(451,582,523,leaf);ticket(-1,753,579,late?"负责人":"AI 项目总监",late?"按需安排成员":"统筹这项任务",leaf,1.46);alpha(a);}
 for(int i=0;i<3;i++){double t=late?446.35+.88*i:265.33+1.74*i;
 rowCard(919+190*i,vector<string>{"前端","后端","运维"}[i],vector<string>{"显示收货状态","核对收货记录","准备运行环境"}[i],leaf,E(t,t+.36));}
 }else if(k<8324){
 headerV("老刘的担心   /   情境推演","如果所有事都交给","同一个 AI 呢？",true);
 for(int i=0;i<3;i++){double y=495+135*i;double g=E(270.46+.87*i,271.56+.87*i);cairo_push_group(c);rect(227,y-53,626,106,pap,7);txt(vector<string>{"界面怎么显示","收货如何核对","环境怎样准备"}[i],540,y,48,ink,2);alpha(g);}
 vertical(540,842,914,ice);terminal(540,1091,"同一个 AI","采购收货",1.4);
 txt("会不会互相干扰？",540,1330,55,brass,2,0,E(273.73,274.72));
 }else if(k<8587){
 headerV("从车间到软件   /   类比","两个功能，哪些规则可以共用？");
 cone(540,564,1.26);txt("前纺工序",540,800,49,ink,2);
 for(int i=0;i<2;i++)ticket(-1,297+481*i,1050,i?"采购退货":"采购收货",i?"退回供应商":"送进仓库",i?blue:leaf,1.40);
 txt("共同规则？",540,1323,57,rust,2,0,E(284,284.78));
 }else if(k<9168){
 bool back=T>=297.60,both=T>=300.48;
 headerV("采购业务   /   流向示意",both?"箱子没变，方向变了":back?"退货，箱子往回走":"收货，箱子进仓库");
 for(int i=0;i<2;i++){loc(204+667*i,592,2.05);factory(0,0,i==0);pop();}
 if(!back||both){arrow(347,601,732,leaf);txt("收货",540,520,49,leaf,2);}
 if(back){double y=both?1233:601;arrow(732,y,347,blue);txt("退货",540,both?1301:520,49,blue,2);}
 rail(76,1135,925,285+483*(E(294.36,297.23)-E(297.96,300.10)),1.48,false);
 }else if(k<9419){
 headerV("老刘回忆   /   复制过程示意","货能收，也能退，就能验收吗？");
 double f=E(308.23,309.49),r=E(309.95,310.68),y=840-f*246;
 copyPage(540,y,0,1.31,E(306.23,307.58));if(f>0){cairo_push_group(c);copyPage(540,y+506*f,r,1.31,1-E(311.38,313.12));alpha(f);if(f>.98){txt("复制",958,837,40,slate);vertical(959,880,988,leaf);}}
 }else if(k<9753){
 bool filled=k>=9659;headerV(filled?"批号规则   /   假设推演":"老刘的担心   /   假设推演",filled?"填好批号，两边都能过":"如果批号必填，留空会怎样？");
 for(int j=0;j<2;j++){
 double a=filled?E(321.96+.53*j,323.66+.53*j):E(315.70,318.25),b=filled?1:j?E(319.13,320.46):0;
 double x=129+(filled?504*a:186*a+j*318*b),y=698+495*j;
 double open=filled?E(321.96+.53*j,322.56+.53*j):j*E(318.52,319.17);
 bool ok=filled||j==0;double show=filled?E(323.37+.6*j,323.65+.6*j):j?E(320.26,320.56):E(318.14,318.53);
 txt(j?"退货单":"收货单",83,y-225,54,ink,2,-1);
 loc(79,y,1.19);belt(0,0,765,x-129);slip(x,6,filled);gate(449,0,-1.565*open,true);pop();
 if(show>0){cairo_push_group(c);dot(710,y-223,33,ok?leaf:rust,ok);txt(filled?"放行":j?"误放行":"拦截",780,y-225,49,ok?leaf:rust,2,-1);alpha(show);}
 }
 }else if(k<9932){
 headerV("看代码   /   两种可能的写法","演示结果相同，里面也一样吗？","",true);
 for(int i=0;i<2;i++){double a=E(325.68+.49*i,326.78+.49*i);loc(540,552+i*536,1.18);circuit(0,0,i,a);pop();txt(i?"共用一份":"各写一份",540,806+i*536,51,i?ice:brass,2,0,a);}
 }else if(k<10419){
 headerV("两份提示词   /   要点转述","老刘从别人那儿学到了什么？");
 for(int i=0;i<2;i++){loc(540,604+513*i,1.45);snippet(0,0,i,i?E(344.25,345.32):E(342.35,343.05));pop();}
 }else if(k<10735){
 headerV("自动检查   /   批号假设推演","同一个改动，怎样查出漏改？");
 paper(65,439,950,775);rect(65,439,950,127,0x1d4c48,7);
 for(int i=0;i<4;i++)txt(vector<string>{"单据","批号","应该","实际"}[i],183+i*211,502,46,pap,1);
 for(int i=0;i<4;i++){
 double y=646+161*i,a=E(348.96+.91*i,349.32+.91*i);
 if(i==3)rect(71,y-75,938,147,0xf8e4c6,5,a);if(i)segment(88,y-80,993,y-80,slate,2,.24);
 txt(i%2?"退货":"收货",183,y,48,ink);txt(i<2?"B07":"空白",394,y,48,i<2?ink:rust);
 txt(i<2?"放行":"拦截",605,y,48,ink,1,0,E(347.55+.18*i,347.85+.18*i));
 if(a>0){cairo_push_group(c);txt(i==2?"拦截":"放行",816,y,48,i==3?rust:leaf,2);dot(944,y,30,i==3?rust:leaf,i!=3);alpha(a);}}
 txt("改完再跑四项，既要拦得住，也要放得过。",540,1326,44,leaf,1,0,E(352.33,352.86));
 }else if(k<11038){
 headerV("老刘的实践   /   过程示意","老刘给团队加了两项工作");
 double a=E(362.49,363.67),y=877-169*a;
 txt("盘点旧代码",540,y-292,55,ink,2);
 for(int i=0;i<2;i++){loc(301+i*468,y,1.68);codePage(0,0,E(360.30+.76*i,361.06+.71*i),i);pop();}
 segment(463,y,608,y,rust,5,E(361.06,361.77));
 txt("找出重复的地方",540,y+287,49,rust,1,0,E(361.22,361.78));
 rowCard(1228,"交给程序检查","反复出现的问题，自动查",leaf,a,false);
 }else if(k<11191){
 headerV("交付与交接   /   过程示意","工具多了，改动去了哪里？");
 for(int i=0;i<3;i++){
 double y=570+i*301,a=E(368.+.32*i,368.33+.32*i);
 if(a>0){cairo_push_group(c);paper(145,y-119,790,238);rect(145,y-119,790,10,leaf,3);
 txt(vector<string>{"生成","盘查","交付前检查"}[i],224,y,59,ink,2,-1);
 for(int j=0;j<3;j++){check(690,y-55+55*j,leaf,1.19);segment(729,y-55+55*j,851,y-55+55*j,slate,6,.42);}alpha(a);}}
 }else if(k<11374){
 headerV("改动交接   /   流程示意","检查通过，就等于","交到老刘手上了吗？",true);
 double f=E(374.80,376.0),stop=E(375.26,376.12);bool ok=T>374.33;
 txt("开发端",286,525,49,pap,2);txt(ok?"检查通过":"检查中",286,850,48,ice);
 txt("改动去向",768,525,49,pap,2);
 dash(14,15);segment(292,683,849,683,ice,4,.47);dash();
 vchip(282+466*f,679,ok,1.52);txt("等待合并",760,850,48,brass,1,0,stop);
 loc(709,1148,1.18);vpaper(0,0,false);pop();
 txt("老刘手上的版本",288,1076,48,pap,1);
 txt("需要核对",288,1200,51,brass,2,0,E(377.57,378.19));
 }else if(k<12662){
 headerV("停工复盘   /   记录整理","留下一个助手，先查清三件事");
 terminal(540,572,"项目审查","三个会话",1.72);
 for(int i=0;i<3;i++){
 double t=vector<double>{415.95,417.58,419.74}[i];
 rowCard(896+194*i,vector<string>{"分支","待合并","工作区"}[i],vector<string>{"分别改了什么？","哪几项还在等？","还留了什么？"}[i],leaf,E(t,t+.40));}
 }else if(k<13702){
 headerV("老刘的打算   /   验收示意","拿同一张单，自己试一次");
 txt("送进仓库",540,450,48,leaf,2);arrow(152,526,930,leaf);
 rail(76,829,924,290+488*E(451.87,453.6),1.42,true);
 double a=E(453.32,453.95);terminal(540,1111,"收货记录 P-01",a>.56?"已收货":"未收货",1.77);
 txt("同一单号，核对状态",540,1343,47,leaf,1,0,a);
 }else{
 headerV("回到车间   /   四单示例","下次再试，看什么？");
 for(int i=0;i<3;i++){
 double t=456.76+i*1.58,y=547+311*i;
 rowCard(y,vector<string>{"怎么用 AI","哪里返工","改完再试"}[i],vector<string>{"谁来做","为何要改","怎样核对"}[i],leaf,E(t,t+.44));
 if(i<2)vertical(540,y+94,y+209,leaf,E(t+.33,t+.69));}
 }
}
