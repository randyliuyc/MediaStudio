// 由组合画面.py 加入基线渲染器。坐标沿用 1280×720 的纪录片构图。

func segmentPhoto(_ id: String, _ p: CGFloat, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat) {
    let still = image(id)
    let aspect = CGFloat(still.width) / CGFloat(still.height)
    let scale = 1.016 + 0.044*ease(p)
    let drawnWidth = max(w,h*aspect)*scale
    let drawnHeight = drawnWidth/aspect
    canvas.saveGState()
    canvas.clip(to: rect(x,y,w,h))
    canvas.translateBy(x: x+(w-drawnWidth)*0.50, y: y+(h-drawnHeight)*0.50+drawnHeight)
    canvas.scaleBy(x: 1, y: -1)
    canvas.draw(still,in:rect(0,0,drawnWidth,drawnHeight))
    canvas.restoreGState()
}

func teamFlow(_ p: CGFloat, _ t: CGFloat) {
    let steps = ["任务说明", "设计草图", "接口约定", "环境核对"]
    let owners = ["AI 项目总监", "AI 前端", "AI 后端", "AI 运维"]
    let details = ["业务问题", "需要交什么", "谁来核对", "提交复核"]
    let current = min(3, Int(p*4.35))
    box(0,0,1280,720,ink)
    segmentPhoto(current < 2 ? "office" : "screen",p,630,0,650,720)
    box(50,113,689,405,fade(ink,0.97),14)
    title("一项开发任务怎样交接？")
    badge("AI 画面 · 协作示意")
    for i in 0..<4 {
        let y = 205 + CGFloat(i)*71
        let active = i == current
        let done = i < current
        ellipse(84,y-15,26,26,(active || done) ? brass : color(176,193,200))
        if i < 3 { rule(97,y+13,97,y+52,fade(brass,done ? 0.8 : 0.24),2) }
        text(owners[i],130,y+8,27,active ? brass : mist,strong)
        text(steps[i],362,y+8,30,white,strong)
        if active { text(details[i],518,y+8,23,mist) }
    }
    let cardY: CGFloat = 378
    let cardX = 774 + 26 * ease(p)
    box(cardX,cardY,401,145,fade(color(255,255,255),0.96),10)
    text(steps[current],cardX+27,cardY+49,31,white,strong)
    if current == 1 {
        box(cardX+29,cardY+65,122,58,color(222,234,239),4)
        rule(cardX+39,cardY+85,cardX+141,cardY+85,blue,2)
        for i in 0..<3 { rule(cardX+43,cardY+97+CGFloat(i)*8,cardX+124,cardY+97+CGFloat(i)*8,mist) }
        text("订单列表 › 来源",cardX+177,cardY+103,22,mist)
    } else {
        text(current == 0 ? "目标和交付要求" : current == 2 ? "订单来源 · 字段核对" : "排查后交回复核",
             cardX+29,cardY+106,24,mist)
    }
}

func spinningFlow(_ t: CGFloat, _ p: CGFloat, _ length: CGFloat) {
    box(0,0,1280,720,ink)
    let ids = ["mill","carding","fibers","roving"]
    let tags = ["拌棉", "梳棉", "并条", "粗纱"]
    let sequence = bound((p-0.10)/0.88)
    let index = min(3,Int(sequence*4.0))
    segmentPhoto(ids[index],p,704,0,576,527)
    box(0,0,738,546,ink)
    rule(736,0,736,527,fade(blue,0.34),2)
    badge("AI 画面 · 色纺流程示意")
    title("前纺条件合得上，才能合排")
    for i in 0..<4 { smallKey(i,82+CGFloat(i)*52,207,39) }
    text("同色只是线索",305,233,28,brass,strong)
    text("核配比、原料及批次、工艺与粗纱规格",80,300,26,white)
    text("再核交期和机台，保留各单来源",80,338,25,mist)
    for i in 0..<4 {
        let x = 80 + CGFloat(i)*157
        box(x,395,128,65,i == index ? color(193,223,235) : slate,7)
        text(tags[i],x+64,438,32,white,strong,center:true)
        if i < 3 { arrow(x+132,428,x+150,428,brass,2) }
    }
    let caption = ["核单后安排共用", "现代梳棉机情境", "并条棉条情境", "同规格粗纱卷装"]
    box(778,472,433,64,fade(ink,0.96),6)
    text(caption[index],800,513,27,white,strong)
    note("示意仅列关键工序　相同颜色仍需核对条件")
}

func constructionCut(_ p: CGFloat, _ t: CGFloat, close: Bool) {
    photo(close ? "handoff" : "construction",p,0.012)
    badge("AI 画面 · 工地比喻")
    if close {
        box(66,420,528,98,fade(ink,0.95),7)
        text("图纸版本还没对齐",91,461,29,white,strong)
        text("材料推车等在交接线外",91,499,25,mist)
    }
}

func openingQuestion(_ p: CGFloat, _ t: CGFloat) {
    scene("meeting",p, crop: 0.018)
    badge("AI 画面 · 管理核对情境")
    box(70,152,647,245,fade(ink,0.96),10)
    text("先从企业的具体问题出发",101,220,37,white,strong)
    let stages = ["核对订单", "发现卡点", "再选信息技术"]
    for (i,item) in stages.enumerated() {
        enter(t,0.35+CGFloat(i)*0.62) {
            let x = 104+CGFloat(i)*196
            text(item,x,320,26,brass,strong)
            if i < 2 { arrow(x+114,310,x+173,310,brass,2) }
        }
    }
}

func retrospective(_ p: CGFloat, _ t: CGFloat, _ mode: String) {
    if mode == "review-wide" {
        photo("review",p,0.016)
        badge("AI 画面 · 复盘情境")
        return
    }
    if mode == "review-detail" {
        photo("meeting",p,0.030,-0.65)
        badge("AI 画面 · 复盘情境")
        box(76,431,600,84,fade(ink,0.95),8)
        text("从同一只蓝箱，追到原订单",100,484,30,white,strong)
        return
    }
    box(0,0,1280,720,ink)
    segmentPhoto("review",p,0,0,655,720)
    badge("AI 画面 · 复盘示意")
    box(521,125,690,399,fade(color(33,62,75),0.96),15)
    box(533,137,666,375,color(244,249,250),11)
    text("采购流程核对",569,184,32,white,strong)
    text("示意记录 · 待验证",947,184,24,brass)
    let rows = [("原选择", "复制收货流程后改退货方向"),
                ("改动", "逐项核对同一条业务规则"),
                ("待验", "收货和退货都按预期处理了吗？")]
    for (i,row) in rows.enumerated() {
        let y = 233+CGFloat(i)*83
        let active = min(2,Int(p*3.12)) == i
        box(560,y,611,66,active ? color(208,232,241) : color(233,241,244),6)
        text(row.0,580,y+42,28,brass,strong)
        text(row.1,710,y+42,24,white)
    }
}

func concludingWitness(_ mode: String, _ p: CGFloat, _ t: CGFloat) {
    let selected = ["outro-orders":"mill", "outro-plan":"meeting",
                    "outro-team":"office","outro-desk":"screen","outro-pause":"office"]
    photo(selected[mode]!,p,mode == "outro-pause" ? 0.015 : 0.028,-0.30)
    badge("AI 画面 · 情境示意")
    if mode == "outro-plan" {
        box(71,382,535,140,fade(ink,0.96),8)
        text("这批订单，先核条件再排产",92,429,29,white,strong)
        for i in 0..<4 { smallKey(i,92+CGFloat(i)*55,459,34) }
        arrow(314,475,363,475,brass,2)
        text("保留来源",393,485,26,mist)
    } else if mode == "outro-team" {
        box(71,374,546,147,fade(ink,0.96),8)
        text("带队做软件，任务交回后要核对",92,420,30,white,strong)
        for (i,name) in ["安排任务","返还产物","核对结果"].enumerated() {
            let x = 93+CGFloat(i)*170
            enter(t,0.24+CGFloat(i)*0.60) {
                text(name,x,481,24,brass,strong)
                if i < 2 { arrow(x+116,472,x+157,472,brass,2) }
            }
        }
    }
}
