"""Optional offline model comparison and independent 100-match score audit."""
from collections import defaultdict
from datetime import datetime
from itertools import groupby
from pathlib import Path
from statistics import mean
from random import Random
from quality import reference,code,load,store
from review import evaluate,truth
import argparse
import json


def dataset(folder,year):
    history=defaultdict(list)
    ratings=defaultdict(lambda:1500.)
    audit=[]
    samples=[]
    rng=Random(317)
    for season in range(year-10,year):
        rows=load(folder/f"quality-{season}.json",{})["records"]
        ref=reference((folder/(code(season)+".open.json")).read_bytes())
        if len(rows)!=380 or any(r["status"]=="Conflict" for r in rows):
            raise ValueError(f"Unresolved season {season}")
        for r in rng.sample(rows,10):
            day,_,score=ref[r["home"],r["away"]]
            audit.append(dict(date=day,home=r["home"],away=r["away"],score=r["score"],reference=score,
                              ok=score==r["score"] and day==r["dt"][:10]))
        for day,group in groupby(rows,lambda r:r["dt"][:10]):
            batch=list(group)
            for r in batch:
                h,a=r["home"],r["away"]
                features=[ratings[h]-ratings[a]]
                rates=[]
                for team in (h,a):
                    for n in (5,20):
                        recent=history[team][-n:]
                        for j in range(5):
                            base=[1.4,1.4,1.4,1.4,1.35][j]
                            features.append((base*4+sum(row[j] for row in recent))/(len(recent)+4))
                    rates.append((7+sum(t[0] for t in history[team][-20:]))/(5+len(history[team][-20:])))
                samples.append((season,features,truth(r["score"]),rates))
            for r in batch:
                h,a=r["home"],r["away"]
                score=r["score"]
                delta=22*(1-truth(score)/2-1/(1+10**((ratings[a]-ratings[h]-55)/400)))
                ratings[h]+=delta
                ratings[a]-=delta
                for i,t in enumerate((h,a)):
                    g,c=score[::1-2*i]
                    history[t].append([g,c,*(r["xg"] or score)[::1-2*i],3 if g>c else int(g==c)])
    if not all(r["ok"] for r in audit):
        raise ValueError("Audit mismatch")
    return samples,audit


def experiment(folder,year):
    import numpy as np
    from sklearn.ensemble import RandomForestClassifier
    from lightgbm import LGBMClassifier
    from xgboost import XGBClassifier
    from models import poisson
    from importlib.metadata import version
    samples,audit=dataset(folder,year)
    train=[s for s in samples if s[0]<year-2]
    test=[s for s in samples if s[0]>=year-2]
    x=np.array([s[1] for s in train])
    y=np.array([s[2] for s in train])
    xt=np.array([s[1] for s in test])
    models={"Random Forest":RandomForestClassifier(n_estimators=150,min_samples_leaf=40,random_state=17,n_jobs=2),
            "LightGBM":LGBMClassifier(n_estimators=60,num_leaves=7,learning_rate=.04,n_jobs=2,random_state=17,verbosity=-1),
            "XGBoost":XGBClassifier(n_estimators=60,max_depth=3,learning_rate=.05,n_jobs=2,random_state=17)}
    pred={k:m.fit(x,y).predict_proba(xt) for k,m in models.items()}
    pred["Ansamblu"]=np.mean(list(pred.values()),axis=0)
    pred["Poisson cu prior Gamma"]=[poisson(1.09*s[3][0],.91*s[3][1]) for s in test]
    pred["Elo secvențial"]=[]
    for _,features,_,_ in test:
        ratio=10**((features[0]+55)/400)
        p=[ratio,.66*ratio**.5,1]
        pred["Elo secvențial"].append([v/sum(p) for v in p])
    scores={k:evaluate([(list(map(float,p)),s[2]) for p,s in zip(v,test)]) for k,v in pred.items()}
    result=dict(year=year,train=len(train),audit=audit,metrics=scores,versions={m:version(m) for m in ("scikit-learn","lightgbm","xgboost","numpy")})
    store(folder/f"research-{year}.json",json.dumps(result,indent=2).encode())
    print(scores)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--season",type=int,default=2026)
    cli.add_argument("--data",type=Path,default=Path("data"))
    args=cli.parse_args()
    experiment(args.data,args.season)
