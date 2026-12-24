# -*- coding: utf-8 -*-
"""运营自动化：评论批量分析（情感/问题分类）+ 运营日报自动生成。"""
from collections import Counter
from .data import REVIEWS, ORDERS

POS = ["好", "清晰", "强", "方便", "满意", "完美", "快", "干净", "省心", "划算", "安心", "实用", "贴合", "灵敏", "静音", "准确"]
NEG = ["差", "麻烦", "故障", "不录制", "变弱", "松动", "色差", "翘边", "噪音", "发热", "误报", "堪忧", "折腾", "慢"]
ISSUE_RULES = [
    ("质量问题", ["卡粮", "不出水", "松动", "质量", "离线", "坏"]),
    ("物流问题", ["物流", "等了", "才到", "发货慢"]),
    ("适配问题", ["适配", "发错", "尺寸", "尺码", "进不去", "色差", "偏小"]),
    ("价格问题", ["贵", "价格", "划算"]),
    ("服务问题", ["客服", "回复慢", "说明书"]),
    ("功能体验", ["纸屑", "异味", "滤芯", "清理", "紧"]),
]

def analyze_reviews(reviews=REVIEWS):
    sentiment, issues, by_product = Counter(), Counter(), {}
    for product, stars, text, date in reviews:
        if stars >= 4: sentiment["正面"] += 1
        elif stars == 3: sentiment["中性"] += 1
        else: sentiment["负面"] += 1
        for cat, kws in ISSUE_RULES:
            if any(k in text for k in kws):
                issues[cat] += 1
        p = by_product.setdefault(product, {"count": 0, "stars": 0})
        p["count"] += 1; p["stars"] += stars
    for p in by_product.values():
        p["avg_stars"] = round(p["stars"] / p["count"], 2)
    total = len(reviews)
    return dict(total=total, sentiment=dict(sentiment),
                positive_rate=round(sentiment["正面"] / total, 4) if total else 0,
                issues=dict(issues.most_common()), by_product=by_product,
                reviews=[dict(product=p, stars=s, text=t, date=d) for p, s, t, d in reviews])

def daily_report():
    rev = analyze_reviews()
    orders = list(ORDERS.values())
    status = Counter(o["status"] for o in orders)
    channel = Counter(o["channel"] for o in orders)
    revenue = {}
    for o in orders:
        if o["status"] != "已取消":
            revenue[o["currency"]] = round(revenue.get(o["currency"], 0) + o["amount"], 2)
    top_issue = next(iter(rev["issues"].items()), ("无", 0))
    md = f"""# 跨境电商运营日报（模拟数据）

## 订单概览
- 订单总数：{len(orders)}，状态分布：{dict(status)}
- 渠道分布：{dict(channel)}
- 销售额（不含已取消）：{revenue}

## 评论与口碑
- 评论总数：{rev['total']}，正面占比：{rev['positive_rate']:.0%}
- 情感分布：{rev['sentiment']}
- 高频问题分类：{rev['issues']}
- 首要改进项：{top_issue[0]}（{top_issue[1]} 次提及）

## 产品评分
""" + "\n".join(f"- {k}：{v['avg_stars']} 分（{v['count']} 条）" for k, v in sorted(rev["by_product"].items(), key=lambda x: -x[1]["avg_stars"])) + """

## 建议动作
- 针对高频问题更新知识库话术与商品详情页说明；
- 低分产品安排质检抽查，必要时下架整改；
- 将评论中的适配疑问沉淀为宠物种类/体型/年龄适配表。
"""
    return dict(markdown=md, orders=dict(total=len(orders), status=dict(status),
                channel=dict(channel), revenue=revenue), reviews={k: rev[k] for k in
                ("total", "sentiment", "positive_rate", "issues", "by_product")})
