"""SQLite persistence for the synthetic FIDERVUE demo. All identifiers are fictitious."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.environ.get("FIDERVUE_DB", ROOT / "database" / "fidervue.sqlite3"))

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS customers(
 id TEXT PRIMARY KEY, name TEXT NOT NULL, baseline REAL NOT NULL, city TEXT NOT NULL,
 trusted_until TEXT, trusted_device TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS instruments(
 id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id),
 channel TEXT NOT NULL, label TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'Active'
);
CREATE TABLE IF NOT EXISTS recipients(
 id TEXT PRIMARY KEY, name TEXT NOT NULL, coverage TEXT NOT NULL, age_days INTEGER,
 inbound_ratio REAL, sender_count INTEGER, onward_ratio REAL, linked_risk INTEGER,
 reported INTEGER, notes TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS transactions(
 id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id),
 instrument_id TEXT NOT NULL REFERENCES instruments(id), recipient_id TEXT NOT NULL REFERENCES recipients(id),
 amount REAL NOT NULL CHECK(amount>0), device_known INTEGER NOT NULL, auth_failures INTEGER NOT NULL,
 created_at TEXT NOT NULL, scores TEXT NOT NULL, status TEXT NOT NULL, verification TEXT NOT NULL,
 response TEXT NOT NULL, reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS alerts(
 id TEXT PRIMARY KEY, transaction_id TEXT UNIQUE NOT NULL REFERENCES transactions(id),
 status TEXT NOT NULL DEFAULT 'Open', created_at TEXT NOT NULL, note TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS cases(
 id TEXT PRIMARY KEY, alert_id TEXT UNIQUE NOT NULL REFERENCES alerts(id),
 title TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Open', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS case_notes(
 id INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT NOT NULL REFERENCES cases(id),
 note TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS security_requests(
 id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id),
 instrument_ids TEXT NOT NULL, action TEXT NOT NULL, status TEXT NOT NULL,
 reason TEXT NOT NULL, verified INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL,
 reviewed_at TEXT, review_note TEXT
);
CREATE TABLE IF NOT EXISTS audit(
 id INTEGER PRIMARY KEY AUTOINCREMENT, actor TEXT NOT NULL, action TEXT NOT NULL,
 entity TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS simulation_runs(
 id TEXT PRIMARY KEY, scenario TEXT NOT NULL, result TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS model_evaluations(
 id TEXT PRIMARY KEY, result TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS connectors(
 id TEXT PRIMARY KEY, channel TEXT UNIQUE NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, checked_at TEXT
);
CREATE INDEX IF NOT EXISTS tx_customer_time ON transactions(customer_id,created_at);
CREATE INDEX IF NOT EXISTS alert_status ON alerts(status);
"""

def now():
 return datetime.now(timezone.utc).isoformat()

def uid(prefix):
 import uuid
 return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"

@contextmanager
def db():
 DB_PATH.parent.mkdir(parents=True,exist_ok=True)
 con=sqlite3.connect(DB_PATH,timeout=15)
 con.row_factory=sqlite3.Row
 con.execute("PRAGMA foreign_keys=ON")
 try:
  yield con
  con.commit()
 except BaseException:
  con.rollback()
  raise
 finally:
  con.close()

def rows(con,sql,params=()):
 return [dict(r) for r in con.execute(sql,params).fetchall()]

def one(con,sql,params=()):
 r=con.execute(sql,params).fetchone()
 return dict(r) if r else None

def audit(con,actor,action,entity,detail):
 con.execute("INSERT INTO audit(actor,action,entity,detail,created_at) VALUES(?,?,?,?,?)",(actor,action,entity,detail,now()))

CONNECTORS=[("UPI","UPI"),("DEBIT","Debit card"),("CREDIT","Credit card"),("BANK","Bank transfer"),("WALLET","Wallet"),("NET","Internet banking")]
def initialize_connectors(con):
 con.executemany("INSERT OR IGNORE INTO connectors(id,channel,enabled) VALUES(?,?,1)",CONNECTORS)

def init():
 with db() as con:
  con.executescript(SCHEMA)
  initialize_connectors(con)
  if not one(con,"SELECT id FROM customers LIMIT 1"):
   from .seed import seed
   seed(con)

def reset():
 with db() as con:
  for t in ["case_notes","cases","alerts","security_requests","transactions","instruments","recipients","customers","audit","simulation_runs","model_evaluations","connectors"]:
   con.execute(f"DELETE FROM {t}")
  from .seed import seed
  seed(con)
  initialize_connectors(con)
