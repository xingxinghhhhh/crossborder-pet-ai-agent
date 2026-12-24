# -*- coding: utf-8 -*-
"""Agent 工具调用层：模拟订单/物流 API + 退换货工单（SQLite 落盘）。"""
import os, sqlite3, datetime
from .data import ORDERS, LOGISTICS

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "tickets.db")

def _conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS tickets(
        id INTEGER PRIMARY KEY AUTOINCREMENT, order_id TEXT, type TEXT,
        description TEXT, status TEXT, created_at TEXT)""")
    return conn

def query_order(order_id):
    o = ORDERS.get((order_id or "").upper())
    return dict(found=bool(o), order=o)

def query_logistics(order_id):
    oid = (order_id or "").upper()
    lg = LOGISTICS.get(oid)
    return dict(found=bool(lg), order_id=oid, logistics=lg)

def create_ticket(order_id, ticket_type, description):
    conn = _conn()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur = conn.execute(
        "INSERT INTO tickets(order_id,type,description,status,created_at) VALUES(?,?,?,?,?)",
        ((order_id or "").upper(), ticket_type, description, "待处理", now))
    conn.commit()
    tid = cur.lastrowid
    conn.close()
    return dict(ticket_id=tid, order_id=(order_id or "").upper(), type=ticket_type,
                description=description, status="待处理", created_at=now)

def list_tickets(limit=50):
    conn = _conn()
    rows = conn.execute("SELECT * FROM tickets ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]
