# -*- coding: utf-8 -*-
"""权限与安全治理（模拟）：角色登录（管理员/运营/客服）、操作日志、敏感词拦截。
模拟账号见 README；生产环境应接企业SSO/OA账号体系。"""
import datetime, hashlib, json, os, secrets

USERS = {  # 模拟账号：用户名 -> (密码, 角色, 姓名)
    "admin": ("admin123", "管理员", "管理员(模拟)"),
    "ops": ("ops123", "运营", "运营专员(模拟)"),
    "service": ("service123", "客服", "客服专员(模拟)"),
}
ROLE_PERMISSIONS = {
    "管理员": ["chat", "knowledge:write", "prompts:write", "logs:read", "badcase:write", "eval:run", "ops:write"],
    "运营": ["chat", "knowledge:write", "badcase:write", "eval:run", "ops:write"],
    "客服": ["chat", "badcase:write"],
}
SENSITIVE_WORDS = ["刷单", "好评返现", "加微信", "私下交易", "绕过平台", "假货", "仿牌",
                   "fake review", "pay outside", "whatsapp me"]
LOG_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "audit_log.json")
_tokens = {}

def login(username, password):
    rec = USERS.get(username)
    if not rec or rec[0] != password:
        return None
    token = secrets.token_hex(16)
    _tokens[token] = dict(username=username, role=rec[1], name=rec[2])
    audit(username, rec[1], "登录", "成功")
    return dict(token=token, username=username, role=rec[1], name=rec[2],
                permissions=ROLE_PERMISSIONS[rec[1]])

def current_user(token):
    return _tokens.get(token or "")

def has_permission(token, perm):
    user = current_user(token)
    return bool(user and perm in ROLE_PERMISSIONS.get(user["role"], []))

def check_sensitive(text):
    t = (text or "").lower()
    return [w for w in SENSITIVE_WORDS if w.lower() in t]

def audit(username, role, action, detail=""):
    entry = dict(time=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                 username=username, role=role, action=action, detail=str(detail)[:200])
    logs = list_logs(limit=500)
    logs.insert(0, entry)
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(logs[:500], f, ensure_ascii=False, indent=2)
    return entry

def list_logs(limit=100):
    if os.path.exists(LOG_PATH):
        try:
            with open(LOG_PATH, encoding="utf-8") as f:
                return json.load(f)[:limit]
        except Exception:
            return []
    return []
