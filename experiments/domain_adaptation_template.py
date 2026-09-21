"""CORAL unsupervised domain-adaptation experiment for aligned numeric feature CSVs."""
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, roc_auc_score

def coral_transform(source_x, target_x, eps=1e-6):
    """Align source covariance to unlabeled target covariance (CORAL)."""
    source_mean=source_x.mean(axis=0); target_mean=target_x.mean(axis=0)
    s=source_x-source_mean; t=target_x-target_mean; dim=s.shape[1]
    cs=(s.T@s)/max(len(s)-1,1)+eps*np.eye(dim); ct=(t.T@t)/max(len(t)-1,1)+eps*np.eye(dim)
    es,us=np.linalg.eigh(cs); et,ut=np.linalg.eigh(ct)
    whiten=us@np.diag(1/np.sqrt(np.maximum(es,eps)))@us.T
    color=ut@np.diag(np.sqrt(np.maximum(et,eps)))@ut.T
    return s@whiten@color+target_mean

p=argparse.ArgumentParser(); p.add_argument('--source',required=True); p.add_argument('--target',required=True); p.add_argument('--label',default='label'); p.add_argument('--output',default='results/coral_metrics.json'); args=p.parse_args()
source=pd.read_csv(args.source); target=pd.read_csv(args.target)
features=[c for c in source.columns if c in target.columns and c!=args.label and pd.api.types.is_numeric_dtype(source[c])]
if not features or args.label not in source or args.label not in target: raise SystemExit('Both CSVs need a binary label and shared numeric features.')
sx=source[features].fillna(0).to_numpy(float); tx=target[features].fillna(0).to_numpy(float); sy=source[args.label].astype(int); ty=target[args.label].astype(int)
baseline=RandomForestClassifier(n_estimators=300,random_state=42,class_weight='balanced',n_jobs=-1).fit(sx,sy)
adapted=RandomForestClassifier(n_estimators=300,random_state=42,class_weight='balanced',n_jobs=-1).fit(coral_transform(sx,tx),sy)
def measure(model,x):
    prob=model.predict_proba(x)[:,1]; return {'f1':f1_score(ty,prob>=.5),'roc_auc':roc_auc_score(ty,prob)}
result={'method':'CORAL','features':features,'source_samples':len(source),'target_samples':len(target),'source_only_target_metrics':measure(baseline,tx),'coral_target_metrics':measure(adapted,tx)}
out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(result,indent=2)); print(result)
