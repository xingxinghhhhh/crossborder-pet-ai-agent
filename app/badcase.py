# -*- coding: utf-8 -*-
"""Badcase 闭环：对话标记 → 期望回答沉淀 → 纳入评测集回归。
对应JD：分析AI错误回答/答非所问/信息遗漏，定位问题并持续优化。"""
import datetime, json, os

PATH = os.path.join(os.path.dirname(__file__), "..", "data", "badcases.json")

def _load():
    if os.path.exists(PATH):
        try:
            with open(PATH, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def _save(items):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

def add_badcase(question, actual_reply, expected_intent, expected_keyword, note=""):
    items = _load()
    item = dict(id=(max([i["id"] for i in items], default=0) + 1), question=question,
                actual_reply=actual_reply, expected_intent=expected_intent,
                expected_keyword=expected_keyword, note=note, status="待优化",
                created_at=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    items.append(item); _save(items)
    return item

def list_badcases():
    return _load()

def update_status(badcase_id, status):
    items = _load()
    for it in items:
        if it["id"] == badcase_id:
            it["status"] = status
            _save(items)
            return it
    return None

def as_eval_cases():
    """转为评测集格式 (question, expected_intent, expected_keyword)。"""
    return [(i["question"], i["expected_intent"], i["expected_keyword"]) for i in _load()]
