# -*- coding: utf-8 -*-
"""Web 服务：Python 标准库 http.server，零依赖启动。REST API + 静态单页应用。"""
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, unquote
from .agent import Agent
from .data import KNOWLEDGE_DOCS
from .rag import KnowledgeBase
from . import tools, ops
from .evaluation import run_evaluation

ROOT = os.path.join(os.path.dirname(__file__), "..")
KB = KnowledgeBase(KNOWLEDGE_DOCS)
AGENT = Agent(KB)

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # 静默日志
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
        try:
            return json.loads(self.rfile.read(n).decode())
        except Exception:
            return {}

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            with open(os.path.join(ROOT, "static", "index.html"), "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        if path == "/api/health":
            return self._send(200, dict(status="ok", knowledge_docs=len(KB.docs)))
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
            return self._send(200, run_evaluation(Agent(KB)))
        return self._send(404, dict(error="not found", path=path))

    def do_POST(self):
        path = urlparse(self.path).path
        body = self._body()
        if path == "/api/chat":
            return self._send(200, AGENT.chat(body.get("message", ""), body.get("session_id", "web")))
        if path == "/api/knowledge":
            doc = dict(id=f"KB{len(KB.docs)+1:03d}", category=body.get("category", "自定义"),
                       title=body.get("title", "未命名"), content=body.get("content", ""),
                       keywords=body.get("keywords", ""))
            if not doc["content"]:
                return self._send(400, dict(error="content 不能为空"))
            KB.add_doc(doc)
            return self._send(201, dict(doc=doc, total=len(KB.docs)))
        if path == "/api/eval/run":
            return self._send(200, run_evaluation(Agent(KB)))
        return self._send(404, dict(error="not found", path=path))

def main(port=8765):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"跨境电商 AI Agent 平台已启动: http://127.0.0.1:{port}  (Ctrl+C 停止)")
    server.serve_forever()

if __name__ == "__main__":
    import sys
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8765)
