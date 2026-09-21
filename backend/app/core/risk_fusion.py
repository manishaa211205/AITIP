from .utils import clamp
from app.config import settings

DEFAULT_WEIGHTS = {
    "url": 0.22,
    "message": 0.22,
    "file": 0.22,
    "qr": 0.08,
    "threat_intel": 0.12,
    "graph": 0.08,
    "history": 0.06,
}

def fuse(modality_scores, context_scores, weights=None):
    weights = weights or settings.fusion_weights or DEFAULT_WEIGHTS
    evidence={**modality_scores, **context_scores}
    active={k:v for k,v in evidence.items() if v is not None and k in weights}
    if not active:
        score=0.0
    else:
        denom=sum(weights[k] for k in active)
        score=sum(weights[k]*float(v) for k,v in active.items())/max(denom,1e-9)
    # Evidence synergy: multiple independent high-risk signals should raise confidence.
    strong=sum(1 for v in active.values() if float(v)>=0.75)
    if strong>=2:
        score=clamp(score + min(0.12, 0.04*(strong-1)))
    score=clamp(score)
    if score>=settings.AITIP_MALICIOUS_THRESHOLD: label="malicious"
    elif score>=settings.AITIP_BENIGN_THRESHOLD: label="suspicious"
    else: label="benign"
    # This is decision-margin certainty, not a calibrated probability.
    distance=min(abs(score-settings.AITIP_BENIGN_THRESHOLD), abs(score-settings.AITIP_MALICIOUS_THRESHOLD))
    confidence=clamp(0.55 + distance*1.3)
    contributions=[]
    denom=sum(weights[k] for k in active) or 1.0
    for k,v in sorted(active.items(), key=lambda kv: weights[kv[0]]*float(kv[1]), reverse=True):
        contributions.append({"evidence":k,"value":round(float(v),4),"weighted_contribution":round(weights[k]*float(v)/denom,4)})
    return round(score,4), round(confidence,4), label, contributions
