import argparse, pandas as pd, numpy as np, json
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import precision_recall_fscore_support, roc_auc_score, average_precision_score, confusion_matrix

p=argparse.ArgumentParser(); p.add_argument('--train',required=True); p.add_argument('--test',required=True); p.add_argument('--column',default='url'); p.add_argument('--output',default='results/cross_dataset'); args=p.parse_args()
tr=pd.read_csv(args.train).dropna(subset=[args.column,'label']); te=pd.read_csv(args.test).dropna(subset=[args.column,'label'])
model=Pipeline([('tfidf',TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2,max_features=100000)),('clf',LogisticRegression(max_iter=1500,class_weight='balanced'))])
model.fit(tr[args.column].astype(str),tr.label.astype(int)); pred=model.predict(te[args.column].astype(str)); proba=model.predict_proba(te[args.column].astype(str))[:,1]; y=te.label.astype(int)
pv,rv,f1,_=precision_recall_fscore_support(y,pred,average='binary',zero_division=0); cm=confusion_matrix(y,pred,labels=[0,1]); tn,fp,fn,tp=cm.ravel(); fpr=fp/max(fp+tn,1)
metrics={'precision':pv,'recall':rv,'f1':f1,'roc_auc':roc_auc_score(y,proba),'pr_auc':average_precision_score(y,proba),'false_positive_rate':fpr,'confusion_matrix':cm.tolist(),'train':args.train,'test':args.test,'column':args.column,'train_samples':len(tr),'test_samples':len(te)}
out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True)
out.with_suffix('.metrics.json').write_text(json.dumps(metrics,indent=2))
pd.DataFrame({'row_id':te.index,'ground_truth':y,'prediction':pred,'probability':proba}).to_csv(out.with_suffix('.predictions.csv'),index=False)
print(metrics)
