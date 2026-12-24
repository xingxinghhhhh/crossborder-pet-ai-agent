# -*- coding: utf-8 -*-
"""Web 服务：Python 标准库 http.server，零依赖启动。REST API + 静态单页应用。
权限：聊天/查询公开；知识写入、提示词编辑、日志查看、badcase写入、CSV导入需登录令牌
（Authorization: Bearer <token>），角色权限见 security.py。"""
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, unquote
from .agent import Agent
from .data import KNOWLEDGE_DOCS
from .rag import KnowledgeBase
from . import tools, ops, llm, workflow, competitor, inventory, security, badcase
from .evaluation import run_evaluation

ROOT = os.path.join(os.path.dirname(__file__), "..")
KB = KnowledgeBase(KNOWLEDGE_DOCS)
AGENT = Agent(KB)

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        raw = self.rfile.read(n).decode(errors="replace")
        try:
            return json.loads(raw)
        except Exception:
            return {"_raw": raw}

    def _token(self):
        auth = self.headers.get("Authorization", "")
        return auth[7:] if auth.startswith("Bearer ") else ""

    def _require(self, perm):
        """校验权限；通过返回用户，失败已发送401/403并返回None。"""
        user = security.current_user(self._token())
        if not user:
            self._send(401, dict(error="未登录，请先登录（模拟账号见README）"))
            return None
        if not security.has_permission(self._token(), perm):
            self._send(403, dict(error=f"角色「{user['role']}」无 {perm} 权限"))
            return None
        return user

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            with open(os.path.join(ROOT, "static", "index.html"), "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        if path == "/api/health":
            return self._send(200, dict(status="ok", knowledge_docs=len(KB.docs),
                                        llm=llm.status(),
                                        vector=KB.vector_store.stats() if KB.vector_store else None))
        if path == "/api/knowledge":
            return self._send(200, dict(docs=KB.docs, total=len(KB.docs)))
        if path == "/api/tickets":
            return self._send(200, dict(tickets=tools.list_tickets()))
        if path.startswith("/api/orders/"):
            return self._send(200, tools.query_order(unquote(path.split("/")[-1])))
        if path.startswith("/api/logistics/"):
            return self._send(200, tools.query_logistics(unquote(path.split("/")[-1])))
        if path == "/api/ops/reviews":
            return self._send(200, ops.analyze_reviews())
        if path == "/api/ops/report":
            return self._send(200, ops.daily_report())
        if path == "/api/eval/run":
            return self._send(200, run_evaluation(Agent(KB), badcase.as_eval_cases()))
        if path == "/api/llm/status":
            return self._send(200, llm.status())
        if path == "/api/prompts":
            return self._send(200, dict(templates=llm.load_templates()))
        if path == "/api/vector/stats":
            return self._send(200, KB.vector_store.stats() if KB.vector_store else dict(vectors=0))
        if path == "/api/workflow":
            return self._send(200, workflow.workflow_view())
        if path == "/api/workflow/export/n8n":
            return self._send(200, workflow.export_n8n())
        if path == "/api/workflow/export/coze":
            return self._send(200, workflow.export_coze())
        if path == "/api/competitor":
            return self._send(200, competitor.analyze())
        if path == "/api/inventory":
            return self._send(200, inventory.inventory_report())
        if path == "/api/badcases":
            return self._send(200, dict(badcases=badcase.list_badcases()))
        if path == "/api/logs":
            if not self._require("logs:read"):
                return
            return self._send(200, dict(logs=security.list_logs()))
        return self._send(404, dict(error="not found", path=path))

    def do_POST(self):
        path = urlparse(self.path).path
        body = self._body()
        if path == "/api/chat":
            return self._send(200, AGENT.chat(body.get("message", ""), body.get("session_id", "web")))
        if path == "/api/login":
            result = security.login(body.get("username", ""), body.get("password", ""))
            if not result:
                return self._send(401, dict(error="账号或密码错误（模拟账号见README）"))
            return self._send(200, result)
        if path == "/api/knowledge":
            user = self._require("knowledge:write")
            if not user:
                return
            doc = dict(id=f"KB{len(KB.docs)+1:03d}", category=body.get("category", "自定义"),
                       title=body.get("title", "未命名"), content=body.get("content", ""),
                       keywords=body.get("keywords", ""))
            if not doc["content"]:
                return self._send(400, dict(error="content 不能为空"))
            KB.add_doc(doc)
            security.audit(user["username"], user["role"], "新增知识", doc["title"])
            return self._send(201, dict(doc=doc, total=len(KB.docs)))
        if path == "/api/prompts":
            user = self._require("prompts:write")
            if not user:
                return
            saved = llm.save_template(body.get("name", ""), body.get("content", ""))
            if saved is None:
                return self._send(400, dict(error="模板名须为 客服/运营/分析"))
            security.audit(user["username"], user["role"], "编辑提示词模板", body.get("name"))
            return self._send(200, dict(templates=saved))
        if path == "/api/competitor/import":
            user = self._require("ops:write")
            if not user:
                return
            result = competitor.import_csv(body.get("csv", body.get("_raw", "")))
            security.audit(user["username"], user["role"], "导入竞品CSV", f"新增{result['added']}条")
            return self._send(200, result)
        if path == "/api/badcases":
            user = self._require("badcase:write")
            if not user:
                return
            if not body.get("question") or not body.get("expected_keyword"):
                return self._send(400, dict(error="question 与 expected_keyword 必填"))
            item = badcase.add_badcase(body["question"], body.get("actual_reply", ""),
                body.get("expected_intent", "售前咨询"), body["expected_keyword"], body.get("note", ""))
            security.audit(user["username"], user["role"], "标记Badcase", body["question"][:50])
            return self._send(201, dict(badcase=item))
        if path == "/api/badcases/status":
            user = self._require("badcase:write")
            if not user:
                return
            item = badcase.update_status(body.get("id"), body.get("status", "已优化"))
            return self._send(200 if item else 404, dict(badcase=item) if item else dict(error="not found"))
        if path == "/api/vector/rebuild":
            user = self._require("knowledge:write")
            if not user:
                return
            KB._sync_vector()
            security.audit(user["username"], user["role"], "重建向量索引", "")
            return self._send(200, KB.vector_store.stats())
        if path == "/api/eval/run":
            return self._send(200, run_evaluation(Agent(KB), badcase.as_eval_cases()))
        return self._send(404, dict(error="not found", path=path))

def main(port=8765):
    host = os.environ.get("HOST", "127.0.0.1")
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"跨境电商 AI Agent 平台已启动: http://{host}:{port}  (Ctrl+C 停止)")
    server.serve_forever()

if __name__ == "__main__":
    import sys
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8765)
