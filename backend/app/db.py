"""SQLite storage: customers, versioned measurement sets and orders.

Measurements are never overwritten. Every fitting creates a new measurement set,
so a tailor can see how a regular customer's size changed over time.
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import date, datetime
from typing import Any, Iterator

from .config import get_settings
from .nlu.dates import IST
from .nlu.translit import display_name, name_key, name_similarity

SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    name_spoken TEXT,
    name_key TEXT NOT NULL,
    phone TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_customers_key ON customers(name_key);
CREATE TABLE IF NOT EXISTS measurement_sets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    garment TEXT NOT NULL,
    values_json TEXT NOT NULL,
    unit TEXT NOT NULL DEFAULT 'in',
    source TEXT NOT NULL DEFAULT 'voice',
    transcript_json TEXT,
    taken_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_sets_customer ON measurement_sets(customer_id, garment, taken_at);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    measurement_set_id INTEGER REFERENCES measurement_sets(id),
    garment TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'measured',
    delivery_date TEXT,
    price REAL,
    advance REAL,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_orders_due ON orders(status, delivery_date);
"""

STATUSES = ("measured", "cutting", "stitching", "ready", "delivered")
_lock = threading.Lock()


def now_iso() -> str:
    return datetime.now(IST).replace(microsecond=0).isoformat()


def _path() -> str:
    return get_settings().database_path


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(_path(), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    os.makedirs(os.path.dirname(_path()) or ".", exist_ok=True)
    with _lock, connect() as conn:
        conn.executescript(SCHEMA)


# ----------------------------------------------------------------- customers
def _customer_row(row: sqlite3.Row) -> dict[str, Any]:
    return {"id": row["id"], "name": row["name"], "name_spoken": row["name_spoken"], "phone": row["phone"],
            "created_at": row["created_at"]}


def create_customer(name: str, phone: str | None = None, spoken: str | None = None) -> dict[str, Any]:
    spoken = (spoken or name).strip()
    shown = display_name(name.strip()) if name.strip() else display_name(spoken)
    with _lock, connect() as conn:
        cur = conn.execute(
            "INSERT INTO customers(name, name_spoken, name_key, phone, created_at) VALUES (?,?,?,?,?)",
            (shown, spoken, name_key(shown), phone, now_iso()),
        )
        row = conn.execute("SELECT * FROM customers WHERE id=?", (cur.lastrowid,)).fetchone()
    return _customer_row(row)


def update_customer_phone(customer_id: int, phone: str) -> None:
    with _lock, connect() as conn:
        conn.execute("UPDATE customers SET phone=? WHERE id=?", (phone, customer_id))


def get_customer(customer_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM customers WHERE id=?", (customer_id,)).fetchone()
    return _customer_row(row) if row else None


def find_customers(query: str, limit: int = 5) -> list[dict[str, Any]]:
    """Match a spoken or typed name in either script, or a phone number."""
    query = (query or "").strip()
    with connect() as conn:
        rows = conn.execute("SELECT * FROM customers").fetchall()
    digits = "".join(ch for ch in query if ch.isdigit())
    scored = []
    for row in rows:
        if digits and len(digits) >= 4 and row["phone"] and digits in row["phone"]:
            score = 1.0
        elif query:
            score = max(name_similarity(query, row["name"]), name_similarity(query, row["name_spoken"] or row["name"]))
        else:
            score = 0.5
        scored.append((score, row))
    scored.sort(key=lambda x: (-x[0], x[1]["name"]))
    out = []
    for score, row in scored[:limit]:
        if query and score < 0.6:
            continue
        item = _customer_row(row)
        item["score"] = score
        out.append(item)
    return out


def list_customers() -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            """SELECT c.*, (SELECT MAX(taken_at) FROM measurement_sets m WHERE m.customer_id=c.id) AS last_measured,
                      (SELECT COUNT(*) FROM orders o WHERE o.customer_id=c.id) AS order_count
               FROM customers c ORDER BY COALESCE(last_measured, c.created_at) DESC"""
        ).fetchall()
    out = []
    for row in rows:
        item = _customer_row(row)
        item["last_measured"] = row["last_measured"]
        item["order_count"] = row["order_count"]
        out.append(item)
    return out


# -------------------------------------------------------------- measurements
def _set_row(row: sqlite3.Row) -> dict[str, Any]:
    return {"id": row["id"], "customer_id": row["customer_id"], "garment": row["garment"],
            "values": json.loads(row["values_json"]), "unit": row["unit"], "source": row["source"],
            "transcript": json.loads(row["transcript_json"] or "[]"), "taken_at": row["taken_at"]}


def add_measurement_set(customer_id: int, garment: str, values: dict[str, float], source: str = "voice",
                        transcript: list[dict] | None = None, taken_at: str | None = None,
                        conn: sqlite3.Connection | None = None) -> dict[str, Any]:
    params = (customer_id, garment, json.dumps(values), "in", source, json.dumps(transcript or [],
              ensure_ascii=False), taken_at or now_iso())
    sql = ("INSERT INTO measurement_sets(customer_id, garment, values_json, unit, source, transcript_json, taken_at)"
           " VALUES (?,?,?,?,?,?,?)")
    if conn is not None:
        cur = conn.execute(sql, params)
        return _set_row(conn.execute("SELECT * FROM measurement_sets WHERE id=?", (cur.lastrowid,)).fetchone())
    with _lock, connect() as c:
        cur = c.execute(sql, params)
        return _set_row(c.execute("SELECT * FROM measurement_sets WHERE id=?", (cur.lastrowid,)).fetchone())


def measurement_history(customer_id: int, garment: str | None = None) -> list[dict[str, Any]]:
    sql = "SELECT * FROM measurement_sets WHERE customer_id=?"
    params: list[Any] = [customer_id]
    if garment:
        sql += " AND garment=?"
        params.append(garment)
    sql += " ORDER BY taken_at DESC, id DESC"
    with connect() as conn:
        return [_set_row(r) for r in conn.execute(sql, params).fetchall()]


def latest_values(customer_id: int, garment: str) -> tuple[dict[str, float], str] | None:
    """Most recent value of each field for this garment, with the date of the latest set."""
    sets = measurement_history(customer_id, garment)
    if not sets:
        return None
    merged: dict[str, float] = {}
    for s in reversed(sets):  # oldest first, newer values win
        merged.update(s["values"])
    return merged, sets[0]["taken_at"][:10]


# -------------------------------------------------------------------- orders
def _order_row(row: sqlite3.Row) -> dict[str, Any]:
    keys = row.keys()
    out = {k: row[k] for k in ("id", "code", "customer_id", "measurement_set_id", "garment", "status",
                               "delivery_date", "price", "advance", "notes", "created_at", "updated_at")}
    if "customer_name" in keys:
        out["customer_name"] = row["customer_name"]
        out["customer_phone"] = row["customer_phone"]
        out["customer_spoken"] = row["customer_spoken"]
    return out


def _next_code(conn: sqlite3.Connection) -> str:
    row = conn.execute("SELECT COUNT(*) AS n FROM orders").fetchone()
    return f"N-{1001 + row['n']}"


def create_order(customer_id: int, garment: str, values: dict[str, float], *, delivery_date: str | None,
                 price: float | None, advance: float | None, notes: str | None, source: str,
                 transcript: list[dict] | None, created_at: str | None = None, status: str = "measured") -> dict:
    with _lock, connect() as conn:
        mset = add_measurement_set(customer_id, garment, values, source, transcript, created_at, conn=conn)
        ts = created_at or now_iso()
        code = _next_code(conn)
        cur = conn.execute(
            """INSERT INTO orders(code, customer_id, measurement_set_id, garment, status, delivery_date, price,
                                  advance, notes, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (code, customer_id, mset["id"], garment, status, delivery_date, price, advance, notes, ts, ts),
        )
        order_id = cur.lastrowid
    order = get_order(order_id)
    assert order is not None
    return order


_ORDER_SELECT = """SELECT o.*, c.name AS customer_name, c.phone AS customer_phone, c.name_spoken AS customer_spoken
                   FROM orders o JOIN customers c ON c.id = o.customer_id"""


def get_order(order_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute(_ORDER_SELECT + " WHERE o.id=?", (order_id,)).fetchone()
        if not row:
            return None
        order = _order_row(row)
        if row["measurement_set_id"]:
            mrow = conn.execute("SELECT * FROM measurement_sets WHERE id=?", (row["measurement_set_id"],)).fetchone()
            order["measurements"] = _set_row(mrow) if mrow else None
    return order


def list_orders(status: str | None = None, customer_id: int | None = None) -> list[dict[str, Any]]:
    sql = _ORDER_SELECT + " WHERE 1=1"
    params: list[Any] = []
    if status:
        sql += " AND o.status=?"
        params.append(status)
    if customer_id:
        sql += " AND o.customer_id=?"
        params.append(customer_id)
    sql += " ORDER BY CASE WHEN o.status='delivered' THEN 1 ELSE 0 END, COALESCE(o.delivery_date, '9999'), o.id DESC"
    with connect() as conn:
        return [_order_row(r) for r in conn.execute(sql, params).fetchall()]


def update_order(order_id: int, fields: dict[str, Any]) -> dict[str, Any] | None:
    allowed = {k: v for k, v in fields.items() if k in ("status", "delivery_date", "price", "advance", "notes")}
    if not allowed:
        return get_order(order_id)
    allowed["updated_at"] = now_iso()
    cols = ", ".join(f"{k}=?" for k in allowed)
    with _lock, connect() as conn:
        conn.execute(f"UPDATE orders SET {cols} WHERE id=?", (*allowed.values(), order_id))
    return get_order(order_id)


def summary(today: date) -> dict[str, Any]:
    t = today.isoformat()
    with connect() as conn:
        rows = conn.execute(_ORDER_SELECT + " WHERE o.status != 'delivered'").fetchall()
        delivered_today = conn.execute(
            "SELECT COUNT(*) AS n FROM orders WHERE status='delivered' AND substr(updated_at,1,10)=?", (t,)
        ).fetchone()["n"]
        customers = conn.execute("SELECT COUNT(*) AS n FROM customers").fetchone()["n"]
    open_orders = [_order_row(r) for r in rows]
    by_status = {s: 0 for s in STATUSES if s != "delivered"}
    for o in open_orders:
        by_status[o["status"]] = by_status.get(o["status"], 0) + 1
    overdue = [o for o in open_orders if o["delivery_date"] and o["delivery_date"] < t]
    due_today = [o for o in open_orders if o["delivery_date"] == t]
    return {"open": len(open_orders), "by_status": by_status, "overdue": len(overdue), "due_today": len(due_today),
            "delivered_today": delivered_today, "customers": customers}
