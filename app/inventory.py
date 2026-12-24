# -*- coding: utf-8 -*-
"""库存与备货建议：模拟SKU库存/销量，库存预警 + 补货量计算。
补货量 = 日均销量×(补货周期+安全天数) − 现有库存（向上取整，不小于0）。"""
import math
from .data import INVENTORY

def inventory_report(items=None):
    rows = []
    for it in (items or INVENTORY):
        cover_days = round(it["stock"] / it["daily_sales"], 1) if it["daily_sales"] else 999
        target = it["daily_sales"] * (it["lead_days"] + it["safety_days"])
        replenish = max(0, math.ceil(target - it["stock"]))
        if cover_days < it["lead_days"]:
            level = "紧急"
        elif cover_days < it["lead_days"] + it["safety_days"]:
            level = "预警"
        else:
            level = "健康"
        rows.append({**it, "cover_days": cover_days, "replenish_qty": replenish, "level": level})
    rows.sort(key=lambda r: r["cover_days"])
    summary = dict(total_sku=len(rows),
                   urgent=sum(1 for r in rows if r["level"] == "紧急"),
                   warning=sum(1 for r in rows if r["level"] == "预警"),
                   healthy=sum(1 for r in rows if r["level"] == "健康"))
    md = "# 库存与备货建议报表（模拟数据）\n\n" + "\n".join(
        f"- [{r['level']}] {r['product']}（{r['warehouse']}）：库存 {r['stock']}，日均销 {r['daily_sales']}，"
        f"可售 {r['cover_days']} 天，补货周期 {r['lead_days']} 天，建议补货 {r['replenish_qty']} 件"
        for r in rows)
    return dict(summary=summary, rows=rows, markdown=md)
