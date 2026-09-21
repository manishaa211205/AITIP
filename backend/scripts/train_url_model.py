import sys, joblib, pandas as pd, json, time
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, precision_recall_fscore_support, roc_auc_score, average_precision_score, confusion_matrix
from app.analyzers.url_analyzer import URLAnalyzer
from app.config import settings

if len(sys.argv)<2: raise SystemExit('Usage: python scripts/train_url_model.py path/to/urls.csv')
df=pd.read_csv(sys.argv[1]).dropna(subset=['url','label'])
a=URLAnalyzer(); X=pd.DataFrame([a.features(x) for x in df.url.astype(str)]); y=df.label.astype(int)
Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.2,random_state=42,stratify=y)
model=RandomForestClassifier(n_estimators=300,random_state=42,class_weight='balanced',n_jobs=-1)
model.fit(Xtr,ytr); pred=model.predict(Xte); proba=model.predict_proba(Xte)[:,1]
print(classification_report(yte,pred,digits=4))
Path(settings.AITIP_MODEL_DIR).mkdir(parents=True,exist_ok=True); joblib.dump(model,Path(settings.AITIP_MODEL_DIR)/'url_model.joblib')
precision,recall,f1,_=precision_recall_fscore_support(yte,pred,average='binary',zero_division=0)
tn,fp,fn,tp=confusion_matrix(yte,pred,labels=[0,1]).ravel()
metrics={"model":"RandomForestClassifier","dataset":sys.argv[1],"samples":len(df),"seed":42,"features":list(X.columns),"precision":precision,"recall":recall,"f1":f1,"roc_auc":roc_auc_score(yte,proba),"pr_auc":average_precision_score(yte,proba),"false_positive_rate":fp/max(fp+tn,1),"trained_at":time.time()}
(Path(settings.AITIP_MODEL_DIR)/'url_model.metrics.json').write_text(json.dumps(metrics,indent=2))
pd.DataFrame({"row_id":yte.index,"ground_truth":yte,"prediction":pred,"probability":proba,"split":"test"}).to_csv(Path(settings.AITIP_MODEL_DIR)/'url_model.test_predictions.csv',index=False)
print('Saved URL model.')
