"""Evaluate forecasts without modifying historical probabilities."""
from collections import defaultdict
from datetime import datetime
from math import log
from statistics import mean


def truth(score):
    return 0 if score[0]>score[1] else 1 if score[0]==score[1] else 2


def evaluate(pairs):
    if not pairs:
        return None
    return dict(n=len(pairs),accuracy=mean(p.index(max(p))==i for p,i in pairs),
        brier=mean(sum((v-(j==i))**2 for j,v in enumerate(p)) for p,i in pairs),
        loss=mean(-log(max(1e-12,p[i])) for p,i in pairs))


def prospective(book):
    settled=[]
    for name,r in book.items():
        if not r.get("score") or r.get("rescheduled"):
            continue
        if datetime.fromisoformat(r["created"])>=datetime.fromisoformat(r["kickoff"]):
            continue
        settled.append((r["kickoff"],name,r,truth(r["score"])))
    settled.sort(key=lambda t:t[0])
    common=[(r,i) for _,_,r,i in settled if "cal" in r.get("experimental",{})]
    original=evaluate([(r["prob"],i) for r,i in common])
    candidate=evaluate([(r["experimental"]["cal"],i) for r,i in common])
    passed=bool(original and original["n"]>=100 and candidate["brier"]<original["brier"]
                and candidate["loss"]<original["loss"])
    return dict(all=evaluate([(r["prob"],i) for _,_,r,i in settled]),
                original=original,candidate=candidate,passed=passed,
                journal=[[date[:10],name,r["pick"],"1X2"[i]] for date,name,r,i in settled])


def review(rows,book):
    bias=defaultdict(list)
    by_week=defaultdict(list)
    for r in rows:
        i=truth(r["score"])
        p=r["prob"]
        by_week[datetime.fromisoformat(r["date"]).strftime("%G-W%V")].append((p,i))
        bias[r["home"]].append((p[0],int(i==0)))
        bias[r["away"]].append((p[2],int(i==2)))
    clubs=[]
    for club,v in bias.items():
        expected=sum(p for p,_ in v)
        actual=sum(i for _,i in v)
        clubs.append([club,len(v),expected,actual,expected-actual])
    return dict(prospective=prospective(book),bias=sorted(clubs,key=lambda r:-abs(r[-1])),
        weeks=[[w,evaluate(v)] for w,v in sorted(by_week.items())],
        draws=[sum(r["prob"][1] for r in rows),sum(truth(r["score"])==1 for r in rows)])
