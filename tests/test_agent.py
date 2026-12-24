import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.rag import KnowledgeBase, chunk_text
from app.data import KNOWLEDGE_DOCS
from app.agent import Agent, detect_intent, extract_order_id
from app import tools, ops
from app.evaluation import run_evaluation, EVAL_CASES

class TestRAG(unittest.TestCase):
    def setUp(self): self.kb = KnowledgeBase(KNOWLEDGE_DOCS)
    def test_knowledge_count(self): self.assertGreaterEqual(len(KNOWLEDGE_DOCS), 30)
    def test_chunking(self):
        self.assertEqual(chunk_text("短文本"), ["短文本"])
        self.assertGreater(len(chunk_text("字" * 300)), 1)
    def test_search_fitment(self):
        hits = self.kb.search("我家猫能用自动喂食器吗")
        self.assertTrue(hits); self.assertIn("喂食器", hits[0]["doc"]["content"])
    def test_search_warranty(self):
        hits = self.kb.search("喂食器质保几年")
        self.assertIn("质保", hits[0]["doc"]["title"] + hits[0]["doc"]["content"])
    def test_add_doc(self):
        kb = KnowledgeBase(KNOWLEDGE_DOCS[:5])
        kb.add_doc(dict(id="KBX", category="测试", title="宠物烘干箱", content="宠物烘干箱容量60L", keywords="烘干箱"))
        self.assertIn("烘干箱", kb.search("宠物烘干箱容量")[0]["doc"]["content"])

class TestIntent(unittest.TestCase):
    def test_intents(self):
        self.assertEqual(detect_intent("转人工客服"), "转人工")
        self.assertEqual(detect_intent("我要投诉太差了"), "投诉")
        self.assertEqual(detect_intent("订单想退货"), "退换货")
        self.assertEqual(detect_intent("物流到哪了"), "物流查询")
        self.assertEqual(detect_intent("我家猫适配吗"), "适配咨询")
        self.assertEqual(detect_intent("喂食器怎么安装"), "使用售后")
    def test_extract_order(self):
        self.assertEqual(extract_order_id("查AMZ100238"), "AMZ100238")
        self.assertIsNone(extract_order_id("你好"))

class TestTools(unittest.TestCase):
    def test_query_order(self):
        self.assertTrue(tools.query_order("AMZ100238")["found"])
        self.assertFalse(tools.query_order("AMZ999999")["found"])
    def test_query_logistics(self):
        self.assertEqual(tools.query_logistics("AMZ100241")["logistics"]["status"], "已签收")
    def test_create_ticket(self):
        t = tools.create_ticket("AMZ100241", "退换货", "测试工单")
        self.assertGreater(t["ticket_id"], 0)
        self.assertTrue(any(x["id"] == t["ticket_id"] for x in tools.list_tickets()))

class TestAgentFlow(unittest.TestCase):
    def setUp(self): self.agent = Agent()
    def test_rag_answer_with_citation(self):
        r = self.agent.chat("喂食器质保几年", "t1")
        self.assertTrue(r["citations"]); self.assertFalse(r["transfer_human"])
    def test_low_confidence_transfer(self):
        r = self.agent.chat("量子纠缠实验怎么做", "t2")
        self.assertTrue(r["transfer_human"])
    def test_order_then_logistics_context(self):
        self.agent.chat("查一下订单AMZ100238", "t3")
        r = self.agent.chat("那物流到哪了", "t3")
        self.assertEqual(r["intent"], "物流查询"); self.assertIn("运输中", r["reply"])
    def test_return_creates_ticket(self):
        r = self.agent.chat("订单AMZ100241想退货", "t4")
        self.assertTrue(any(c["tool"] == "create_ticket" for c in r["tool_calls"]))

class TestOpsAndEval(unittest.TestCase):
    def test_reviews(self):
        r = ops.analyze_reviews()
        self.assertEqual(r["total"], 40); self.assertTrue(r["issues"])
    def test_daily_report(self):
        self.assertIn("运营日报", ops.daily_report()["markdown"])
    def test_eval(self):
        self.assertGreaterEqual(len(EVAL_CASES), 50)
        r = run_evaluation()
        self.assertEqual(r["total"], len(EVAL_CASES))
        self.assertGreaterEqual(r["intent_accuracy"], 0.9)
        self.assertGreaterEqual(r["knowledge_hit_rate"], 0.9)

if __name__ == "__main__":
    unittest.main()
