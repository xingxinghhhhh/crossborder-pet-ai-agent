# -*- coding: utf-8 -*-
"""大模型接入层：OpenAI 兼容 API 客户端（DeepSeek/通义千问/豆包/Kimi 等均提供兼容接口）。
通过环境变量配置：LLM_API_KEY / LLM_BASE_URL / LLM_MODEL。
无 Key 或调用失败时自动回退本地检索回答，保证零依赖可运行。"""
import json, os, urllib.request, urllib.error

DEFAULT_TEMPLATES = {
    "客服": "你是跨境电商宠物用品智能客服。仅依据【知识库】内容回答用户问题，"
            "不编造价格、政策与时效；不确定时建议转人工。语气友好简洁，必要时标注引用来源。\n"
            "【知识库】\n{context}\n【用户问题】{question}",
    "运营": "你是跨境电商运营分析师。基于【数据】输出结构化结论：核心指标、异常点、"
            "原因假设、建议动作（按优先级）。只用给定数据，不编造数字。\n【数据】\n{context}\n【任务】{question}",
    "分析": "你是数据分析助手。对【数据】做分类统计与归因，输出表格化结果与可执行建议，"
            "注明样本量与口径。\n【数据】\n{context}\n【问题】{question}",
}
PROMPT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "prompts.json")

def config():
    return dict(api_key=os.environ.get("LLM_API_KEY", ""),
                base_url=os.environ.get("LLM_BASE_URL", "https://api.deepseek.com/v1").rstrip("/"),
                model=os.environ.get("LLM_MODEL", "deepseek-chat"))

def status():
    c = config()
    return dict(configured=bool(c["api_key"]), model=c["model"], base_url=c["base_url"],
                mode="llm" if c["api_key"] else "local_fallback",
                note="已配置大模型API" if c["api_key"] else "未配置LLM_API_KEY，自动回退本地检索回答")

def load_templates():
    if os.path.exists(PROMPT_PATH):
        try:
            with open(PROMPT_PATH, encoding="utf-8") as f:
                saved = json.load(f)
            return {**DEFAULT_TEMPLATES, **saved}
        except Exception:
            pass
    return dict(DEFAULT_TEMPLATES)

def save_template(name, content):
    if name not in DEFAULT_TEMPLATES:
        return None
    templates = load_templates(); templates[name] = content
    os.makedirs(os.path.dirname(PROMPT_PATH), exist_ok=True)
    with open(PROMPT_PATH, "w", encoding="utf-8") as f:
        json.dump(templates, f, ensure_ascii=False, indent=2)
    return templates

def render_prompt(template_name, context, question):
    tpl = load_templates().get(template_name, DEFAULT_TEMPLATES["客服"])
    return tpl.replace("{context}", context).replace("{question}", question)

def chat_completion(messages, timeout=20):
    """OpenAI 兼容 /chat/completions 调用；失败返回 None 由上层回退。"""
    c = config()
    if not c["api_key"]:
        return None
    payload = json.dumps(dict(model=c["model"], messages=messages, temperature=0.3)).encode()
    req = urllib.request.Request(c["base_url"] + "/chat/completions", data=payload, method="POST",
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {c['api_key']}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode())
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None

def generate_with_llm(question, hits, template_name="客服"):
    """RAG 生成：知识片段作上下文调用大模型；无Key/失败返回 None。"""
    context = "\n".join(f"[{h['doc']['id']}] {h['doc']['content']}" for h in hits)
    prompt = render_prompt(template_name, context, question)
    return chat_completion([{"role": "user", "content": prompt}])
