from pathlib import Path
import re, joblib
from app.config import settings
from app.core.utils import clamp, extract_urls
from app.core.xai import explain_message_model

URGENT=["urgent","immediately","act now","verify now","suspended","blocked","limited time","final warning"]
CREDENTIAL=["password","otp","pin","login","credential","verify account","confirm account"]
MONEY=["refund","prize","reward","bonus","payment","invoice","bank","wallet","crypto"]

class MessageAnalyzer:
    def __init__(self):
        p=Path(settings.AITIP_MODEL_DIR)/"message_model.joblib"
        self.model=joblib.load(p) if p.exists() else None
    def analyze(self,text):
        low=text.lower(); urls=extract_urls(text)
        f={"length":len(text),"url_count":len(urls),"urgent_terms":sum(x in low for x in URGENT),"credential_terms":sum(x in low for x in CREDENTIAL),"money_terms":sum(x in low for x in MONEY),"exclamation":text.count('!'),"all_caps_words":len(re.findall(r'\b[A-Z]{4,}\b',text))}
        model_explanation=[]
        if self.model is not None:
            try: score=float(self.model.predict_proba([text])[0][1]); mode="trained-message-model"
            except Exception: score=self._heuristic(f); mode="heuristic-fallback"
        else: score=self._heuristic(f); mode="heuristic-baseline"
        reasons=[]
        for k in ["urgent_terms","credential_terms","money_terms","url_count"]:
            if f[k]: reasons.append({"feature":k,"impact":"risk+","detail":f"{k.replace('_',' ')}: {f[k]}"})
        if f["all_caps_words"]>=2: reasons.append({"feature":"all_caps_words","impact":"risk+","detail":"Multiple all-caps words may indicate pressure/attention tactics"})
        if mode == "trained-message-model":
            model_explanation=explain_message_model(self.model,text,settings.AITIP_EXPLANATION_MAX_FEATURES)
        return {"score":round(clamp(score),4),"features":f,"reasons":reasons + model_explanation,"urls":urls,"model_mode":mode}
    def _heuristic(self,f):
        s=0.04+min(0.25,.10*f['urgent_terms'])+min(.25,.10*f['credential_terms'])+min(.18,.07*f['money_terms'])
        s+=min(.18,.08*f['url_count'])+.06*(f['all_caps_words']>=2)+.04*(f['exclamation']>=3)
        return clamp(s)
