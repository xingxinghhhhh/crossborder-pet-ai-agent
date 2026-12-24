# -*- coding: utf-8 -*-
"""Agent 工作流编排定义：节点/连线可视化数据 + 可导入 n8n/Coze 思路的 workflow.json 导出。
n8n 导出采用其 nodes/connections 结构骨架（HTTP/IF/Code 节点占位，导入后替换凭据与URL）；
Coze 侧以节点清单+变量映射形式给出，便于在扣子工作流画布按图搭建。"""
import json

NODES = [
    dict(id="start", name="用户消息入口", type="trigger", desc="多渠道接入：独立站/亚马逊/TikTok/邮件消息统一入口"),
    dict(id="security", name="安全治理拦截", type="guard", desc="敏感词与越界问题拦截，命中直接转人工"),
    dict(id="lang", name="语言识别", type="router", desc="中英文自动识别，决定回复语言与知识库"),
    dict(id="intent", name="意图识别", type="classifier", desc="8类意图：售前/适配/售后/订单/物流/退换货/投诉/转人工"),
    dict(id="rag", name="知识检索(RAG)", type="retrieval", desc="TF-IDF+向量混合检索知识库，返回引用与置信度"),
    dict(id="tools", name="工具调用", type="tool", desc="订单查询/物流查询/工单创建（模拟ERP·CRM接口）"),
    dict(id="judge", name="转人工判断", type="decision", desc="低置信度/投诉/敏感问题转人工，其余自动回复"),
    dict(id="llm", name="回复生成", type="llm", desc="提示词模板+大模型生成（无Key回退本地模板）"),
    dict(id="eval", name="效果评估与Badcase", type="eval", desc="评测集回归、badcase标记回流优化"),
]
EDGES = [("start","security"),("security","lang"),("lang","intent"),("intent","rag"),
         ("intent","tools"),("rag","judge"),("tools","judge"),("judge","llm"),("llm","eval")]

def workflow_view():
    return dict(nodes=NODES, edges=[dict(source=a, target=b) for a, b in EDGES],
                note="模拟演示工作流；节点与线上Agent代码一一对应")

def export_n8n():
    nodes, x = [], 240
    for n in NODES:
        nodes.append(dict(id=n["id"], name=n["name"],
            type="n8n-nodes-base.httpRequest" if n["type"] in ("tool","retrieval","llm")
                 else "n8n-nodes-base.if" if n["type"] in ("decision","guard","router")
                 else "n8n-nodes-base.code",
            typeVersion=1, position=[x, 300],
            parameters=dict(notes=n["desc"] + "（导入后替换为实际API地址/凭据）")))
        x += 220
    connections = {}
    name_of = {n["id"]: n["name"] for n in NODES}
    for a, b in EDGES:
        connections.setdefault(name_of[a], {"main": [[]]})["main"][0].append(
            dict(node=name_of[b], type="main", index=0))
    return dict(name="crossborder-pet-ai-agent", nodes=nodes, connections=connections,
                meta=dict(source="模拟导出骨架，导入n8n后需配置节点参数与凭据"))

def export_coze():
    return dict(platform="Coze/扣子（搭建清单）",
        variables=dict(message="用户消息", intent="意图", citations="知识引用", order_id="订单号"),
        nodes=[dict(name=n["name"], type=n["type"], description=n["desc"]) for n in NODES],
        edges=[dict(source=a, target=b) for a, b in EDGES],
        note="按节点清单在扣子工作流画布搭建，知识库节点绑定宠物用品知识库，插件节点对接订单/物流API")
