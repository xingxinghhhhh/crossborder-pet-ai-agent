# -*- coding: utf-8 -*-
"""多语言客服：中英文自动识别，英文问题走英文意图规则 + 英文知识条目/模板回复。"""
import re

def detect_language(text):
    letters = len(re.findall(r"[A-Za-z]", text or ""))
    cjk = len(re.findall(r"[一-鿿]", text or ""))
    return "en" if letters > cjk else "zh"

EN_INTENT_RULES = [
    ("转人工", ["human", "agent please", "real person", "customer service phone"]),
    ("投诉", ["complaint", "terrible", "awful", "scam", "angry", "disappointed"]),
    ("退换货", ["return", "refund", "exchange", "send it back"]),
    ("物流查询", ["where is my", "tracking", "delivery status", "shipped", "arrive"]),
    ("订单查询", ["my order", "order status", "check order"]),
    ("适配咨询", ["suitable", "fit for", "my cat", "my dog", "kitten", "puppy", "size"]),
    ("使用售后", ["install", "clean", "warranty", "not working", "stuck", "setup"]),
]

def detect_intent_en(text):
    t = (text or "").lower()
    for intent, kws in EN_INTENT_RULES:
        if any(k in t for k in kws):
            return intent
    return "售前咨询"

EN_TEMPLATES = {
    "转人工": "Sure, connecting you to a human agent (simulated). Please leave your order ID and question.",
    "投诉": "We're very sorry for the experience. A complaint ticket #{ticket_id} has been created and a specialist will contact you within 24 hours. Connecting you to a human agent as well.",
    "退换货_ask": "We can help with returns/exchanges. Please provide your order ID (e.g. AMZ100241). Policy: unused items returnable within 30 days; quality issues get free replacement within 90 days.",
    "退换货_done": "Order {order_id} verified ({product}, status: {status}). Return/exchange ticket #{ticket_id} created. Unused items: 30-day returns; quality issues: free replacement within 90 days with prepaid label.",
    "物流_ask": "Please provide your order ID (e.g. AMZ100238) and I'll check the delivery status.",
    "物流_done": "Order {order_id}: {status} via {carrier}, tracking {tracking_no}, ETA {eta}. Latest update: {event}.",
    "订单_ask": "Please provide your order ID (e.g. TK200517) and I'll look it up.",
    "订单_done": "Order {order_id} ({channel}): {product}, {amount} {currency}, status: {status}, placed on {created}.",
    "not_found": "We couldn't find order {order_id}. Please double-check the ID or ask for a human agent.",
    "low_confidence": "I'm not fully sure about this one, so I'm connecting you to a human agent (simulated) to avoid giving wrong information.",
}
