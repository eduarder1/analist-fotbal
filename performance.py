"""Compare 1/X/2 forecasts on identical matches. No retrospective betting decisions."""
from collections import defaultdict
from datetime import datetime
from statistics import mean
from review import evaluate, truth


def normalized(odds):
    if not odds or len(odds)!=3 or not all(isinstance(x,(int,float)) and 1<x<1000 for x in odds):
        return None
    weights=[1/x for x in odds]
    return [x/sum(weights) for x in weights]


def leader(p):
    ordered=sorted(range(3),key=lambda i:-p[i])
    first,second=ordered[:2]
    gap=p[first]-p[second]
    return (first if gap>1e-10 else None),gap


def outlook(g):
    probs=g["cal"]
    top,gap=leader(probs)
    teams=g["match"].split(" vs ")
    labels=[teams[0],"Egal",teams[1]]
    leaders=[leader(g[k])[0] for k in ("cal","dc","prob")]
    return dict(label=labels[top] if top is not None else "La egalitate",gap=gap,
                agreement=top is not None and len(set(leaders))==1,
                alternatives=[labels[i] if i is not None else "La egalitate" for i in leaders],
                teams=[dict(name=labels[i],win=probs[i],draw=probs[1],lose=probs[2-i]) for i in (0,2)])


def compare(rows):
    groups=defaultdict(list)
    bins=defaultdict(list)
    splits=defaultdict(list)
    paired=[]
    for r in rows:
        market=normalized(r.get("marketOdds"))
        if market is None or r.get("status")=="Conflict":
            continue
        actual=truth(r["score"])
        p=r["cal"]
        blend=[(x+y)/2 for x,y in zip(p,market)]
        for key,v in (("cal",p),("dc",r["dc"]),("prob",r["prob"]),("market",market),("blend",blend)):
            groups[key].append((v,actual))
        for i,v in enumerate(p):
            bins[min(9,int(v*10))].append((v,int(i==actual)))
        winners=[leader(v)[0] for v in (p,market,blend)]
        if None not in winners:
            paired.append([i==actual for i in winners])
        top,gap=leader(p)
        if top is not None and leader(market)[0] is not None:
            splits["same" if top==leader(market)[0] else "different"].append((top==actual,leader(market)[0]==actual))
            splits["close" if gap<.1 else "clear"].append((top==actual,leader(market)[0]==actual))
    metrics={}
    for k,pairs in groups.items():
        untied=[(leader(v)[0],act) for v,act in pairs if leader(v)[0] is not None]
        metrics[k]=dict(evaluate(pairs),hits=sum(i==j for i,j in untied),decisions=len(untied),
                        accuracy=mean(i==j for i,j in untied) if untied else None)
    return dict(paired=[len(paired),*[sum(x) for x in zip(*paired)]],total=len(rows),used=len(groups.get("cal",[])),metrics=metrics,
                bins=[[i,len(b),mean(x for x,_ in b),mean(y for _,y in b)] for i,b in sorted(bins.items())],
                splits={k:[len(b),sum(x for x,_ in b),sum(y for _,y in b)] for k,b in splits.items()})


def journal(book):
    entries=[]
    for name,r in book.items():
        start=datetime.fromisoformat(r["kickoff"])
        if r.get("rescheduled") or datetime.fromisoformat(r["created"])>=start:
            continue
        quotes=sorted([(stamp,values) for stamp,values in r.get("quotes",[])
                       if datetime.fromisoformat(stamp)<start and normalized(values)],
                      key=lambda q:datetime.fromisoformat(q[0]))
        entries.append(dict(match=name,created=r["created"],kickoff=r["kickoff"],quotes=quotes,
                            frozen=r.get("experimental",{}).get("cal"),score=r.get("score")))
    return sorted(entries,key=lambda r:r["kickoff"],reverse=True)
