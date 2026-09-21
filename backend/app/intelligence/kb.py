import sqlite3, time
from app.config import settings
from app.core.utils import clamp

SCHEMA="""
CREATE TABLE IF NOT EXISTS indicators(id INTEGER PRIMARY KEY AUTOINCREMENT, indicator_type TEXT, value TEXT, label TEXT, confidence REAL, source TEXT, created_at REAL, verification_status TEXT DEFAULT 'unverified', verified_by TEXT, expires_at REAL, UNIQUE(indicator_type,value,source));
CREATE TABLE IF NOT EXISTS scans(scan_id TEXT PRIMARY KEY, artifact_type TEXT, indicator_key TEXT, risk REAL, classification TEXT, created_at REAL);
CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY AUTOINCREMENT, scan_id TEXT, verified_label TEXT, analyst TEXT, notes TEXT, created_at REAL);
"""

def conn():
    c=sqlite3.connect(settings.AITIP_DB_PATH); c.row_factory=sqlite3.Row; c.executescript(SCHEMA)
    columns={r[1] for r in c.execute('PRAGMA table_info(indicators)').fetchall()}
    for name, definition in [('verification_status', "TEXT DEFAULT 'unverified'"), ('verified_by', 'TEXT'), ('expires_at', 'REAL')]:
        if name not in columns: c.execute(f'ALTER TABLE indicators ADD COLUMN {name} {definition}')
    return c

def add_indicator(indicator_type,value,label,confidence,source='manual',verification_status='unverified',verified_by=None,expires_at=None):
    with conn() as c:
        c.execute('INSERT OR REPLACE INTO indicators(indicator_type,value,label,confidence,source,created_at,verification_status,verified_by,expires_at) VALUES(?,?,?,?,?,?,?,?,?)',(indicator_type,value.lower(),label,float(confidence),source,time.time(),verification_status,verified_by,expires_at))

def lookup(indicator_type,value):
    with conn() as c:
        rows=c.execute("SELECT * FROM indicators WHERE indicator_type=? AND value=? AND verification_status='verified' AND (expires_at IS NULL OR expires_at>?)",(indicator_type,value.lower(),time.time())).fetchall()
    if not rows: return {"score":0.0,"matches":[]}
    vals=[]
    for r in rows:
        sign=1.0 if r['label']=='malicious' else (0.55 if r['label']=='suspicious' else 0.0)
        vals.append(r['confidence']*sign)
    return {"score":round(clamp(max(vals)),4),"matches":[dict(r) for r in rows]}

def record_scan(scan_id,artifact_type,indicator_key,risk,classification):
    with conn() as c:
        c.execute('INSERT OR REPLACE INTO scans VALUES(?,?,?,?,?,?)',(scan_id,artifact_type,indicator_key,float(risk),classification,time.time()))

def list_recent(limit=100):
    with conn() as c:
        return [dict(r) for r in c.execute('SELECT * FROM scans ORDER BY created_at DESC LIMIT ?',(int(limit),)).fetchall()]
