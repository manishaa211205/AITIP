import uuid
from app.analyzers.url_analyzer import URLAnalyzer
from app.analyzers.message_analyzer import MessageAnalyzer
from app.analyzers.file_analyzer import FileAnalyzer
from app.analyzers.qr_analyzer import QRAnalyzer
from app.intelligence.kb import lookup, record_scan
from app.intelligence.graph import ThreatGraph
from app.adaptive.memory import historical_score
from app.core.risk_fusion import fuse
from app.core.utils import domain_from_url

url_a=URLAnalyzer(); msg_a=MessageAnalyzer(); file_a=FileAnalyzer(); qr_a=QRAnalyzer(); graph=ThreatGraph()

def _finalize(artifact_type,summary,modality,indicators,base_explanation,model_mode,analysis=None):
    scan_id=str(uuid.uuid4())
    ti_candidates=[]
    for kind,val in indicators.items():
        if val and isinstance(val,str): ti_candidates.append((kind,lookup(kind,val)))
    ti=max([r['score'] for _,r in ti_candidates],default=0.0)
    g=graph.score(indicators)
    indicator_key='|'.join(f'{k}:{v}' for k,v in sorted(indicators.items()) if isinstance(v,str) and v)
    hist,hist_rows=historical_score(indicator_key)
    context={"threat_intel":ti,"graph":g['score'],"history":hist}
    risk,confidence,label,contrib=fuse(modality,context)
    explanation=list(base_explanation)
    explanation += [{"feature":"fusion:"+x['evidence'],"impact":"risk+" if x['value']>=.5 else "context","detail":f"score={x['value']}, weighted contribution={x['weighted_contribution']}"} for x in contrib[:5]]
    if g['evidence']: explanation.append({"feature":"graph_context","impact":"context","detail":g['evidence'][:3]})
    record_scan(scan_id,artifact_type,indicator_key,risk,label)
    graph.add_artifact(scan_id,indicators,risk)
    return {"scan_id":scan_id,"artifact_type":artifact_type,"artifact_summary":summary,"risk_score":risk,"confidence":confidence,"classification":label,"modality_scores":modality,"context_scores":context,"explanation":explanation,"indicators":indicators,"model_mode":model_mode,"analysis":analysis or {}}

def scan_url(url):
    r=url_a.analyze(url); inds={"domain":r['domain'],"url":url}
    return _finalize("url",url[:180],{"url":r['score']},inds,r['reasons'],r['model_mode'],{"features":r['features']})

def scan_message(text):
    r=msg_a.analyze(text); modality={"message":r['score']}; inds={}
    reasons=list(r['reasons']); modes=[r['model_mode']]
    if r['urls']:
        u=url_a.analyze(r['urls'][0]); modality['url']=u['score']; inds.update({"url":r['urls'][0],"domain":u['domain']}); reasons += u['reasons']; modes.append(u['model_mode'])
    return _finalize("message",text[:180],modality,inds,reasons,'+'.join(modes),{"features":r['features'],"urls":r['urls']})

def scan_file(data,filename):
    r=file_a.analyze(data,filename); inds={"sha256":r['sha256']}
    return _finalize("file",filename,{"file":r['score']},inds,r['reasons'],r['model_mode'],{"features":r['features'],"pe":r['pe']})

def scan_qr(data,filename):
    r=qr_a.analyze(data); modality={"qr":r['score']}; inds={}; reasons=list(r['reasons']); modes=[r['model_mode']]
    if r['decoded'].lower().startswith(('http://','https://','www.')):
        u=url_a.analyze(r['decoded']); modality['url']=u['score']; inds={"url":r['decoded'],"domain":u['domain']}; reasons+=u['reasons']; modes.append(u['model_mode'])
    return _finalize("qr",filename,modality,inds,reasons,'+'.join(modes),{"decoded":r['decoded']})
