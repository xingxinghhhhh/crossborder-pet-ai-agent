# -*- coding: utf-8 -*-
"""本地 RAG 检索：文档切分 + 字符 n-gram TF-IDF 余弦相似度。
无需外部 API Key 即可运行；如需接入大模型生成，可在 agent.py 的
generate_answer() 处替换为 LLM API 调用（见 README「可选 LLM 接入」）。"""
import math, re
from collections import Counter

def tokenize(text):
    text = text.lower()
    tokens = re.findall(r"[a-z0-9]+", text)
    cjk = re.findall(r"[一-鿿]", text)
    tokens += cjk
    tokens += ["".join(cjk[i:i+2]) for i in range(len(cjk)-1)]
    return tokens

def chunk_text(text, size=120, overlap=30):
    """文档切分：长文档按窗口切分并保留重叠。"""
    if len(text) <= size:
        return [text]
    chunks, i = [], 0
    while i < len(text):
        chunks.append(text[i:i+size])
        i += size - overlap
    return chunks

class KnowledgeBase:
    def __init__(self, docs):
        self.docs = list(docs)
        self._rebuild()

    def _rebuild(self):
        self.chunks = []  # (doc, chunk_text)
        for d in self.docs:
            body = f"{d['title']} {d.get('keywords','')} {d['content']}"
            for c in chunk_text(body):
                self.chunks.append((d, c))
        df = Counter()
        self.chunk_tf = []
        for _, c in self.chunks:
            tf = Counter(tokenize(c))
            self.chunk_tf.append(tf)
            for t in tf:
                df[t] += 1
        n = max(len(self.chunks), 1)
        self.idf = {t: math.log((n + 1) / (v + 1)) + 1 for t, v in df.items()}

    def add_doc(self, doc):
        self.docs.append(doc)
        self._rebuild()
        return doc

    def _vec(self, tf):
        return {t: (1 + math.log(c)) * self.idf.get(t, 1.0) for t, c in tf.items()}

    def search(self, query, top_k=3):
        q_tf = Counter(tokenize(query))
        if not q_tf:
            return []
        q_vec = self._vec(q_tf)
        q_norm = math.sqrt(sum(v*v for v in q_vec.values())) or 1.0
        scored = []
        for (doc, chunk), tf in zip(self.chunks, self.chunk_tf):
            vec = self._vec(tf)
            dot = sum(q_vec.get(t, 0) * v for t, v in vec.items())
            norm = math.sqrt(sum(v*v for v in vec.values())) or 1.0
            scored.append((dot / (q_norm * norm), doc, chunk))
        scored.sort(key=lambda x: -x[0])
        seen, results = set(), []
        for score, doc, chunk in scored:
            if doc["id"] in seen:
                continue
            seen.add(doc["id"])
            results.append(dict(score=round(score, 4), doc=doc, chunk=chunk))
            if len(results) >= top_k:
                break
        return results
