# -*- coding: utf-8 -*-
"""竞品与选品分析：模拟竞品数据 + CSV 导入，输出选品报告与图表数据。
对应JD：竞品/市场数据采集分析、选品开发调研。CSV为采集结果的导入通道
（生产环境可由爬虫/API定时采集后写入同一格式）。"""
import csv, io
from collections import defaultdict
from .data import COMPETITORS

_store = list(COMPETITORS)

def list_competitors():
    return list(_store)

def import_csv(text):
    """CSV表头: name,category,price,rating,monthly_sales,reviews,highlights,weakness"""
    rows = list(csv.DictReader(io.StringIO(text)))
    added = 0
    for r in rows:
        try:
            _store.append(dict(name=r["name"], category=r["category"], price=float(r["price"]),
                rating=float(r["rating"]), monthly_sales=int(float(r["monthly_sales"])),
                reviews=int(float(r.get("reviews") or 0)),
                highlights=r.get("highlights", ""), weakness=r.get("weakness", "")))
            added += 1
        except Exception:
            continue
    return dict(added=added, total=len(_store))

def analyze(items=None):
    items = items or _store
    by_cat = defaultdict(list)
    for it in items:
        by_cat[it["category"]].append(it)
    categories = []
    for cat, lst in by_cat.items():
        avg_price = round(sum(x["price"] for x in lst) / len(lst), 2)
        total_sales = sum(x["monthly_sales"] for x in lst)
        ours = [x for x in lst if x["name"].startswith("本店")]
        share = round(ours[0]["monthly_sales"] / total_sales, 4) if ours and total_sales else None
        categories.append(dict(category=cat, competitors=len(lst), avg_price=avg_price,
            total_monthly_sales=total_sales, our_share=share,
            top_seller=max(lst, key=lambda x: x["monthly_sales"])["name"]))
    categories.sort(key=lambda c: -c["total_monthly_sales"])
    # 选品机会评分：市场规模 × 评分空间（均分越低改进空间越大），模拟口径
    opportunities = []
    for cat, lst in by_cat.items():
        if any(x["name"].startswith("本店") for x in lst):
            continue
        avg_rating = sum(x["rating"] for x in lst) / len(lst)
        sales = sum(x["monthly_sales"] for x in lst)
        opportunities.append(dict(category=cat, monthly_sales=sales, avg_rating=round(avg_rating, 2),
            score=round(sales * (5 - avg_rating) / 1000, 2),
            reason="本店未覆盖品类，存在进入机会（模拟口径）"))
    opportunities.sort(key=lambda o: -o["score"])
    chart = dict(labels=[c["category"] for c in categories],
                 monthly_sales=[c["total_monthly_sales"] for c in categories],
                 avg_price=[c["avg_price"] for c in categories])
    md = "# 竞品与选品分析报告（模拟数据）\n\n## 品类格局\n" + "\n".join(
        f"- {c['category']}：月销合计 {c['total_monthly_sales']}，均价 ${c['avg_price']}，"
        f"本店份额 {c['our_share'] if c['our_share'] is not None else '未进入'}，头部 {c['top_seller']}"
        for c in categories)
    md += "\n\n## 选品机会（未覆盖品类）\n" + ("\n".join(
        f"- {o['category']}：机会分 {o['score']}，月销 {o['monthly_sales']}，竞品均分 {o['avg_rating']}"
        for o in opportunities) or "- 无")
    md += "\n\n## 建议\n- 高份额品类守住评分与售后口碑；低份额品类对标头部竞品卖点补齐短板；\n- 新品类先小批量测款验证转化，再放大备货。\n"
    return dict(total=len(items), categories=categories, opportunities=opportunities,
                chart=chart, markdown=md, items=items)
