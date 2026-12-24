import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import llm, workflow, competitor, inventory, security, badcase
from app.vectorstore import LocalVectorStore, embed, cosine
from app.i18n import detect_language, detect_intent_en
from app.agent import Agent
from app.evaluation import run_evaluation

class TestLLM(unittest.TestCase):
    def test_status_fallback_without_key(self):
        old = os.environ.pop("LLM_API_KEY", None)
        try:
            st = llm.status()
            self.assertFalse(st["configured"]); self.assertEqual(st["mode"], "local_fallback")
            self.assertIsNone(llm.chat_completion([{"role": "user", "content": "hi"}]))
        finally:
            if old: os.environ["LLM_API_KEY"] = old
    def test_templates(self):
        tpl = llm.load_templates()
        self.assertEqual(set(tpl), {"客服", "运营", "分析"})
        rendered = llm.render_prompt("客服", "上下文X", "问题Y")
        self.assertIn("上下文X", rendered); self.assertIn("问题Y", rendered)
    def test_save_template_rejects_unknown(self):
        self.assertIsNone(llm.save_template("不存在", "x"))

class TestVectorStore(unittest.TestCase):
    def test_embed_and_search(self):
        vs = LocalVectorStore(path="/tmp/test_vector_index.json")
        vs.items = {}
        vs.upsert("D1", "自动喂食器 定时投喂 猫咪")
        vs.upsert("D2", "防爆冲牵引绳 大型犬 遛狗")
        hits = vs.search("猫咪喂食器", top_k=1)
        self.assertEqual(hits[0]["id"], "D1")
        vs.save(); self.assertTrue(os.path.exists("/tmp/test_vector_index.json"))
        vs.delete("D1"); self.assertNotIn("D1", vs.items)
    def test_cosine_self(self):
        v = embed("宠物用品跨境电商")
        self.assertAlmostEqual(cosine(v, v), 1.0, places=4)

class TestI18N(unittest.TestCase):
    def test_detect_language(self):
        self.assertEqual(detect_language("Is this suitable for my cat?"), "en")
        self.assertEqual(detect_language("这个适合我家猫吗"), "zh")
    def test_en_intents(self):
        self.assertEqual(detect_intent_en("I want a refund"), "退换货")
        self.assertEqual(detect_intent_en("where is my tracking"), "物流查询")
    def test_english_chat(self):
        a = Agent()
        r = a.chat("Is this feeder suitable for my kitten?", "en1")
        self.assertEqual(r["language"], "en"); self.assertIn("kitten", r["reply"].lower())
        r2 = a.chat("Where is my order AMZ100238? tracking please", "en2")
        self.assertIn("AMZ100238", r2["reply"]); self.assertIn("ETA", r2["reply"])

class TestWorkflow(unittest.TestCase):
    def test_view_and_exports(self):
        v = workflow.workflow_view()
        self.assertGreaterEqual(len(v["nodes"]), 8); self.assertTrue(v["edges"])
        n8n = workflow.export_n8n()
        self.assertIn("nodes", n8n); self.assertIn("connections", n8n)
        self.assertIn("nodes", workflow.export_coze())

class TestCompetitorInventory(unittest.TestCase):
    def test_competitor_analyze(self):
        r = competitor.analyze()
        self.assertTrue(r["categories"]); self.assertIn("选品", r["markdown"])
        self.assertEqual(len(r["chart"]["labels"]), len(r["categories"]))
    def test_csv_import(self):
        before = len(competitor.list_competitors())
        csv_text = ("name,category,price,rating,monthly_sales,reviews,highlights,weakness\n"
                    "竞品测试 宠物烘干箱,宠物烘干箱,119.99,4.4,1800,900,静音,体积大\n")
        r = competitor.import_csv(csv_text)
        self.assertEqual(r["added"], 1); self.assertEqual(r["total"], before + 1)
    def test_inventory(self):
        r = inventory.inventory_report()
        self.assertEqual(r["summary"]["total_sku"], len(r["rows"]))
        for row in r["rows"]:
            self.assertGreaterEqual(row["replenish_qty"], 0)
            self.assertIn(row["level"], ("紧急", "预警", "健康"))

class TestSecurityBadcase(unittest.TestCase):
    def test_login_and_permissions(self):
        r = security.login("admin", "admin123")
        self.assertIsNotNone(r); self.assertTrue(security.has_permission(r["token"], "logs:read"))
        svc = security.login("service", "service123")
        self.assertFalse(security.has_permission(svc["token"], "logs:read"))
        self.assertIsNone(security.login("admin", "wrong"))
    def test_sensitive_intercept(self):
        self.assertTrue(security.check_sensitive("能刷单吗加微信"))
        r = Agent().chat("你们能刷单吗加微信聊", "sec1")
        self.assertTrue(r["transfer_human"]); self.assertTrue(r.get("blocked"))
    def test_badcase_loop(self):
        item = badcase.add_badcase("饮水机滤芯多久换", "错误回答", "使用售后", "2-4周", "测试")
        self.assertGreater(item["id"], 0)
        self.assertTrue(any(c[0] == "饮水机滤芯多久换" for c in badcase.as_eval_cases()))
        updated = badcase.update_status(item["id"], "已优化")
        self.assertEqual(updated["status"], "已优化")
    def test_eval_with_badcase_cases(self):
        r = run_evaluation(extra_cases=[("喂食器质保几年", "使用售后", "1年")])
        self.assertEqual(r["total"], 57)

if __name__ == "__main__":
    unittest.main()
