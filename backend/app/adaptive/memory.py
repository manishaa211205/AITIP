import time
from app.intelligence.kb import conn
from app.core.utils import clamp

def add_feedback(scan_id,label,analyst=None,notes=None):
    with conn() as c:
        c.execute('INSERT INTO feedback(scan_id,verified_label,analyst,notes,created_at) VALUES(?,?,?,?,?)',(scan_id,label,analyst,notes,time.time()))

def historical_score(indicator_key):
    if not indicator_key: return 0.0, []
    with conn() as c:
        rows=c.execute("SELECT f.verified_label,s.risk,s.scan_id FROM feedback f JOIN scans s ON f.scan_id=s.scan_id WHERE s.indicator_key=? ORDER BY f.created_at DESC LIMIT 20",(indicator_key,)).fetchall()
    if not rows: return 0.0, []
    vals=[]
    for r in rows:
        vals.append(1.0 if r['verified_label']=='malicious' else (0.55 if r['verified_label']=='suspicious' else 0.0))
    return round(clamp(sum(vals)/len(vals)),4), [dict(r) for r in rows]
