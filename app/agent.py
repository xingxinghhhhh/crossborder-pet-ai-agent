# -*- coding: utf-8 -*-
"""Agent 工作流：意图识别 → 工具调用/RAG检索 → 回答生成 → 低置信转人工。
多轮上下文：会话保存最近订单号与意图，支持「那物流呢」这类追问。"""
import re
from .data import KNOWLEDGE_DOCS
from .rag import KnowledgeBase
from . import tools, llm, security
from .i18n import detect_language, detect_intent_en, EN_TEMPLATES

CONFIDENCE_THRESHOLD = 0.12  # RAG 最高分低于此值转人工

INTENT_RULES = [
    ("转人工", ["转人工", "人工客服", "找人工", "真人", "客服电话"]),
    ("投诉", ["投诉", "差评", "太差", "骗人", "举报", "不满意", "生气", "维权"]),
    ("退换货", ["退货", "换货", "退换", "退款", "退掉", "换一个", "申请售后"]),
    ("物流查询", ["物流", "快递到哪", "到哪了", "派送", "签收", "运单", "什么时候到", "还没收到", "没收到货"]),
    ("订单查询", ["查订单", "查一下订单", "订单状态", "买了什么", "订单号是", "我的订单"]),
    ("适配咨询", ["适配", "适合", "能用吗", "我家猫", "我家狗", "幼猫", "幼犬", "大型犬", "小型犬", "什么尺寸", "尺寸是多少", "尺码", "背长", "胸围", "材质安全", "无毒"]),
    ("使用售后", ["安装", "怎么装", "配网", "清洗", "更换", "质保", "保修", "卡粮", "不出粮", "不出水", "异味", "松动", "排查", "发票", "佩戴", "穿着", "除臭"]),
    ("售前咨询", ["多少钱", "价格", "规格", "参数", "容量", "材质", "安全", "优惠", "包邮", "运费", "关税", "支付", "批发", "发货", "尺寸", "静音", "支持"]),
]

def detect_intent(text):
    for intent, kws in INTENT_RULES:
        if any(k in text for k in kws):
            return intent
    return "售前咨询"

def extract_order_id(text):
    m = re.search(r"(AMZ|TK)\s?\d{6}", text.upper())
    return m.group(0).replace(" ", "") if m else None

def generate_answer(query, hits):
    """回答生成：优先大模型（OpenAI兼容API，提示词模板约束仅依据知识库），
    无Key或调用失败自动回退本地检索原文。"""
    llm_reply = llm.generate_with_llm(query, hits)
    if llm_reply:
        return llm_reply
    return hits[0]["doc"]["content"]

class Agent:
    def __init__(self, kb=None):
        self.kb = kb or KnowledgeBase(KNOWLEDGE_DOCS)
        self.sessions = {}

    def chat(self, message, session_id="default"):
        ctx = self.sessions.setdefault(session_id, {"order_id": None, "history": []})
        text = (message or "").strip()
        lang = detect_language(text)
        intent = detect_intent_en(text) if lang == "en" else detect_intent(text)
        if intent == "售前咨询" and extract_order_id(text):
            intent = "订单查询"
        order_id = extract_order_id(text) or ctx["order_id"]
        if extract_order_id(text):
            ctx["order_id"] = extract_order_id(text)
        result = dict(intent=intent, reply="", citations=[], tool_calls=[],
                      transfer_human=False, confidence=None, session_id=session_id,
                      language=lang, model=llm.status()["mode"])
        sensitive = security.check_sensitive(text)
        if sensitive:
            result.update(reply=("该请求涉及平台违规内容，已拦截并转人工客服处理（模拟）。" if lang == "zh"
                                 else "This request involves prohibited content and has been blocked. Connecting you to a human agent (simulated)."),
                          transfer_human=True, blocked=True, sensitive_words=sensitive)
            ctx["history"].append(dict(user=text, intent=intent, reply=result["reply"]))
            return result

        if intent == "转人工":
            result.update(reply="好的，正在为您转接人工客服（模拟），请稍候。您也可以留下订单号和问题，人工客服会优先处理。",
                          transfer_human=True)
        elif intent == "投诉":
            t = tools.create_ticket(order_id or "", "投诉", text)
            result["tool_calls"].append(dict(tool="create_ticket", args=dict(order_id=order_id, type="投诉"), result=t))
            result.update(reply=f"非常抱歉给您带来不好的体验。已为您创建投诉工单 #{t['ticket_id']}，专员将在24小时内联系您处理；同时为您转接人工客服跟进。",
                          transfer_human=True)
        elif intent == "退换货":
            if not order_id:
                result["reply"] = "可以帮您办理退换货。请提供订单号（例如 AMZ100241），我先核对订单状态。政策参考：签收30天内未安装可退，质量问题90天内免费换新。"
            else:
                q = tools.query_order(order_id)
                result["tool_calls"].append(dict(tool="query_order", args=dict(order_id=order_id), result=q))
                if not q["found"]:
                    result["reply"] = f"没有查到订单 {order_id}，请核对订单号后再试，或转人工处理。"
                    result["transfer_human"] = True
                else:
                    t = tools.create_ticket(order_id, "退换货", text)
                    result["tool_calls"].append(dict(tool="create_ticket", args=dict(order_id=order_id, type="退换货"), result=t))
                    result["reply"] = (f"已核对订单 {order_id}（{q['order']['product']}，状态：{q['order']['status']}），"
                                       f"退换货工单 #{t['ticket_id']} 已创建。签收30天内未使用可退货，质量问题90天内免费换新并承担双向运费；"
                                       f"请保留完整包装，客服会发送回寄地址。")
        elif intent == "物流查询":
            if not order_id:
                result["reply"] = "请提供订单号（例如 AMZ100238），我帮您查询物流进度。"
            else:
                q = tools.query_logistics(order_id)
                result["tool_calls"].append(dict(tool="query_logistics", args=dict(order_id=order_id), result=q))
                if not q["found"]:
                    result["reply"] = f"订单 {order_id} 暂无物流信息（可能未发货或已取消），建议转人工核实。"
                    result["transfer_human"] = True
                else:
                    lg = q["logistics"]
                    result["reply"] = (f"订单 {order_id} 物流状态：{lg['status']}，承运商 {lg['carrier']}，"
                                       f"运单号 {lg['tracking_no']}，预计送达 {lg['eta']}。最新轨迹：{lg['events'][-1]}。")
        elif intent == "订单查询":
            if not order_id:
                result["reply"] = "请提供订单号（例如 TK200517），我帮您查询订单详情。"
            else:
                q = tools.query_order(order_id)
                result["tool_calls"].append(dict(tool="query_order", args=dict(order_id=order_id), result=q))
                if not q["found"]:
                    result["reply"] = f"没有查到订单 {order_id}，请核对后重试。"
                else:
                    o = q["order"]
                    result["reply"] = (f"订单 {o['order_id']}（{o['channel']}）：{o['product']}，金额 {o['amount']} {o['currency']}，"
                                       f"状态：{o['status']}，下单日期 {o['created']}。")
        else:  # 适配咨询 / 使用售后 / 售前咨询 → RAG
            hits = self.kb.search(text, top_k=3)
            result["confidence"] = hits[0]["score"] if hits else 0
            if not hits or hits[0]["score"] < CONFIDENCE_THRESHOLD:
                result.update(reply="这个问题我暂时没有把握，已为您转接人工客服（模拟）处理，避免给您错误信息。您也可以换个说法再问我。",
                              transfer_human=True)
            else:
                result["reply"] = generate_answer(text, hits)
                result["citations"] = [dict(id=h["doc"]["id"], title=h["doc"]["title"],
                                            category=h["doc"]["category"], score=h["score"]) for h in hits]
        if lang == "en":
            result["reply"] = self._english_reply(intent, result, order_id)
        ctx["history"].append(dict(user=text, intent=intent, reply=result["reply"]))
        return result

    def _english_reply(self, intent, result, order_id):
        """英文场景模板回复（售前/适配/售后走英文知识条目原文）。"""
        t = EN_TEMPLATES
        calls = {c["tool"]: c["result"] for c in result["tool_calls"]}
        if intent == "转人工":
            return t["转人工"]
        if intent == "投诉":
            ticket = calls.get("create_ticket", {})
            return t["投诉"].format(ticket_id=ticket.get("ticket_id", ""))
        if intent == "退换货":
            if not order_id:
                return t["退换货_ask"]
            q = calls.get("query_order", {})
            if not q.get("found"):
                return t["not_found"].format(order_id=order_id)
            ticket = calls.get("create_ticket", {})
            return t["退换货_done"].format(order_id=order_id, product=q["order"]["product"],
                    status=q["order"]["status"], ticket_id=ticket.get("ticket_id", ""))
        if intent == "物流查询":
            if not order_id:
                return t["物流_ask"]
            q = calls.get("query_logistics", {})
            if not q.get("found"):
                return t["not_found"].format(order_id=order_id)
            lg = q["logistics"]
            return t["物流_done"].format(order_id=order_id, status=lg["status"], carrier=lg["carrier"],
                    tracking_no=lg["tracking_no"], eta=lg["eta"], event=lg["events"][-1])
        if intent == "订单查询":
            if not order_id:
                return t["订单_ask"]
            q = calls.get("query_order", {})
            if not q.get("found"):
                return t["not_found"].format(order_id=order_id)
            o = q["order"]
            return t["订单_done"].format(**o)
        if result["transfer_human"]:
            return t["low_confidence"]
        return result["reply"]  # RAG 英文知识条目原文
