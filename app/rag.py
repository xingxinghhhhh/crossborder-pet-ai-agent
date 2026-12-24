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
    def __init__(self, docs, use_vector=True):
        self.docs = list(docs)
        self.use_vector = use_vector
        self.vector_store = None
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
        self._sync_vector()

    def add_doc(self, doc):
        self.docs.append(doc)
        self._rebuild()
        return doc

    def _sync_vector(self):
        """文档向量化并落盘本地向量索引（接口可替换 Milvus/Chroma）。"""
        if not self.use_vector:
            return
        from .vectorstore import LocalVectorStore
        self.vector_store = LocalVectorStore()
        self.vector_store.items = {}  # 全量重建，避免已删除文档残留
        for d in self.docs:
            self.vector_store.upsert(d["id"], f"{d['title']} {d.get('keywords','')} {d['content']}",
                                     dict(title=d["title"], category=d["category"]))
        self.vector_store.save()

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
        best = {}
        for score, doc, chunk in scored:
            if doc["id"] not in best:
                best[doc["id"]] = (score, doc, chunk)
        # 混合检索：TF-IDF 0.7 + 向量余弦 0.3（归一到0~1）
        vec_scores = {}
        if self.vector_store is not None:
            for hit in self.vector_store.search(query, top_k=len(self.docs)):
                vec_scores[hit["id"]] = max(hit["score"], 0.0)
        blended = []
        for doc_id, (score, doc, chunk) in best.items():
            final = 0.7 * score + 0.3 * vec_scores.get(doc_id, 0.0)
            blended.append((final, doc, chunk))
        blended.sort(key=lambda x: -x[0])
        return [dict(score=round(s, 4), doc=d, chunk=c) for s, d, c in blended[:top_k]]
