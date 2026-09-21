from urllib.parse import urlparse
from pathlib import Path
import ipaddress, re, joblib
from app.config import settings
from app.core.utils import clamp, domain_from_url
from app.core.xai import explain_url_model

SUSPICIOUS_TOKENS={"login","verify","secure","account","update","bank","password","confirm","wallet","invoice","reward","bonus","urgent"}
SHORTENERS={"bit.ly","tinyurl.com","t.co","is.gd","ow.ly","buff.ly"}

class URLAnalyzer:
    def __init__(self):
        self.model_path=Path(settings.AITIP_MODEL_DIR)/"url_model.joblib"
        self.model=joblib.load(self.model_path) if self.model_path.exists() else None

    def features(self,url):
        val=url if '://' in url else 'http://'+url
        p=urlparse(val); host=(p.hostname or '').lower(); path=(p.path or '')+(('?'+p.query) if p.query else '')
        try: ipaddress.ip_address(host); is_ip=1
        except Exception: is_ip=0
        return {
            "length":len(url), "dots":host.count('.'), "hyphens":host.count('-'), "digits":sum(c.isdigit() for c in url),
            "at_symbol":int('@' in url), "is_ip_host":is_ip, "https":int(p.scheme.lower()=='https'),
            "path_depth":len([x for x in p.path.split('/') if x]), "query_params":p.query.count('&')+(1 if p.query else 0),
            "suspicious_tokens":sum(tok in url.lower() for tok in SUSPICIOUS_TOKENS), "shortener":int(host in SHORTENERS),
        }

    def analyze(self,url):
        f=self.features(url); reasons=[]
        model_explanation=[]
        if self.model is not None:
            try:
                import pandas as pd
                X=pd.DataFrame([f]); score=float(self.model.predict_proba(X)[0][1]); mode="trained-url-model"
                model_explanation=explain_url_model(self.model,X,settings.AITIP_EXPLANATION_MAX_FEATURES)
            except Exception:
                score=self._heuristic(f); mode="heuristic-fallback"
        else:
            score=self._heuristic(f); mode="heuristic-baseline"
        for key,msg in [
            ("is_ip_host","URL uses a raw IP address as host"),("at_symbol","URL contains @, which can obscure the real destination"),
            ("shortener","URL uses a known shortening service")]:
            if f[key]: reasons.append({"feature":key,"impact":"risk+","detail":msg})
        if f["suspicious_tokens"]: reasons.append({"feature":"suspicious_tokens","impact":"risk+","detail":f"Contains {f['suspicious_tokens']} security/urgency token(s)"})
        if f["https"]: reasons.append({"feature":"https","impact":"risk-","detail":"HTTPS is present (not proof of legitimacy)"})
        return {"score":round(clamp(score),4),"features":f,"reasons":reasons + model_explanation,"domain":domain_from_url(url),"model_mode":mode}

    def _heuristic(self,f):
        s=0.06
        s+=0.24*f["is_ip_host"]+0.16*f["at_symbol"]+0.12*f["shortener"]
        s+=min(0.28,0.07*f["suspicious_tokens"])
        s+=0.08 if f["length"]>90 else 0
        s+=0.07 if f["hyphens"]>=3 else 0
        s+=0.05 if f["digits"]>=8 else 0
        s-=0.04*f["https"]
        return clamp(s)
