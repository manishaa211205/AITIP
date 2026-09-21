"""Evaluate fusion ablations from a held-out evidence table; never creates placeholder metrics."""
import argparse
from pathlib import Path
import pandas as pd
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, roc_auc_score, average_precision_score, confusion_matrix

WEIGHTS={"url":.22,"message":.22,"file":.22,"qr":.08,"threat_intel":.12,"graph":.08,"history":.06}
CONFIGS={"unimodal":{"threat_intel","graph","history"},"multimodal":{"threat_intel","graph","history"},"+threat_intelligence":{"graph","history"},"+graph":{"history"},"full_AITIP":set(),"full_without_threat_intelligence":{"threat_intel"},"full_without_graph":{"graph"},"full_without_adaptive_memory":{"history"}}

def score(frame, disabled):
    active=[k for k in WEIGHTS if k in frame and k not in disabled]
    if not active: return pd.Series(0.0,index=frame.index)
    denom=sum(WEIGHTS[k] for k in active)
    value=sum(WEIGHTS[k]*frame[k].fillna(0).clip(0,1) for k in active)/denom
    strong=sum((frame[k].fillna(0)>=.75).astype(int) for k in active)
    return (value+(strong.sub(1).clip(lower=0)*.04).clip(upper=.12)).clip(0,1)

p=argparse.ArgumentParser(); p.add_argument('--evidence',required=True,help='CSV with label and score columns url/message/file/qr/threat_intel/graph/history'); p.add_argument('--output',default='results/ablation_results.csv'); args=p.parse_args()
df=pd.read_csv(args.evidence)
if 'label' not in df: raise SystemExit('Evidence CSV requires binary label column.')
y=df.label.astype(int); rows=[]
for name,disabled in CONFIGS.items():
    prob=score(df,disabled); pred=(prob>=.70).astype(int)
    precision,recall,f1,_=precision_recall_fscore_support(y,pred,average='binary',zero_division=0); tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    rows.append({"configuration":name,"samples":len(df),"accuracy":accuracy_score(y,pred),"precision":precision,"recall":recall,"f1":f1,"roc_auc":roc_auc_score(y,prob),"pr_auc":average_precision_score(y,prob),"false_positive_rate":fp/max(fp+tn,1)})
out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True); pd.DataFrame(rows).to_csv(out,index=False)
print(f'Wrote measured ablation metrics to {out}')
