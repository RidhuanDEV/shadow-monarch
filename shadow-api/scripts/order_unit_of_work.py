"""Offline SQLite teaching adapter. One SKU per order, no provider or HTTP calls."""
import hashlib
import json
import sqlite3
from collections.abc import Callable

SCHEMA = """
CREATE TABLE stock(tenant TEXT, sku TEXT, qty INTEGER NOT NULL CHECK(qty>=0),
                   PRIMARY KEY(tenant,sku));
CREATE TABLE grants(tenant TEXT, actor TEXT, sku TEXT, PRIMARY KEY(tenant,actor,sku));
CREATE TABLE intents(tenant TEXT, actor TEXT, operation TEXT, key TEXT, digest TEXT NOT NULL,
                     result TEXT, PRIMARY KEY(tenant,actor,operation,key));
CREATE TABLE orders(id INTEGER PRIMARY KEY, tenant TEXT, actor TEXT, sku TEXT, qty INTEGER);
CREATE TABLE audit(order_id INTEGER PRIMARY KEY, actor TEXT);
CREATE TABLE outbox(order_id INTEGER PRIMARY KEY, state TEXT DEFAULT 'PENDING');
"""
LOOKUP = "SELECT digest,result FROM intents WHERE tenant=? AND actor=? AND operation=? AND key=?"


def create_order(tx: sqlite3.Connection, tenant: str, actor: str, key: str, sku: str, qty: int,
                 checkpoint: Callable[[str], None] = lambda _: None) -> tuple[str, str | None]:
    """Supply authenticated tenant/actor and an idle dedicated connection with bounded lock wait."""
    if tx.in_transaction or getattr(tx, "autocommit", None) is True:
        raise ValueError("Requires an idle connection with explicit transaction control")
    if (not all(isinstance(v, str) and v.strip() for v in (tenant, actor, key, sku))
            or type(qty) is not int or not 0 < qty <= 2**63 - 1):
        raise ValueError("Invalid order")
    scope = (tenant, actor, "create_order", key)
    digest = hashlib.sha256(json.dumps([sku, qty]).encode()).hexdigest()
    try:
        tx.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as exc:
        if exc.sqlite_errorcode & 255 in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            return "IN_FLIGHT_CONFLICT", None
        raise
    try:
        if not tx.execute("SELECT 1 FROM grants WHERE tenant=? AND actor=? AND sku=?", (tenant, actor, sku)).fetchone():
            raise PermissionError("Access denied")
        claimed = tx.execute("INSERT INTO intents VALUES (?,?,?,?,?,NULL) ON CONFLICT DO NOTHING", (*scope, digest))
        if not claimed.rowcount:
            previous, result = tx.execute(LOOKUP, scope).fetchone()
            tx.rollback()
            if previous != digest:
                return "PAYLOAD_MISMATCH", None
            return ("REPLAY", result) if result else ("COMMIT_OUTCOME_UNKNOWN", None)
        checkpoint("intent")
        stock = tx.execute("UPDATE stock SET qty=qty-? WHERE tenant=? AND sku=? AND qty>=?", (qty, tenant, sku, qty))
        if stock.rowcount != 1:
            tx.rollback()
            return "OUT_OF_STOCK", None
        checkpoint("stock")
        order_id = tx.execute("INSERT INTO orders(tenant,actor,sku,qty) VALUES (?,?,?,?)",
                              (tenant, actor, sku, qty)).lastrowid
        checkpoint("order")
        tx.execute("INSERT INTO audit VALUES (?,?)", (order_id, actor))
        checkpoint("audit")
        tx.execute("INSERT INTO outbox(order_id) VALUES (?)", (order_id,))
        checkpoint("outbox")
        result = json.dumps({"status": 201, "order_id": order_id})
        tx.execute("UPDATE intents SET result=? WHERE tenant=? AND actor=? AND operation=? AND key=?", (result, *scope))
        checkpoint("result")
    except BaseException:
        tx.rollback()
        raise
    try:
        tx.commit()
        checkpoint("ack")
    except (sqlite3.Error, ConnectionError):
        if tx.in_transaction:
            tx.rollback()
            return "ABORTED", None
        return "COMMIT_OUTCOME_UNKNOWN", None
    return "COMMITTED", result
