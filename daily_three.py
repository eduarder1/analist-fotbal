"""Three descriptive forecasts per matchday, independent of price screens."""
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo
from dixon import distribution,result

RO=ZoneInfo("Europe/Bucharest")


def scenarios(g):
    if not g.get("params"):
        return []
    p=g["cal"]
    if len(p)!=3 or not all(0<x<1 for x in p) or abs(sum(p)-1)>1e-6:
        return []
    grid=distribution(*g["params"])
    mass=[0.,0.,0.]
    for k,x in enumerate(grid):
        mass[result(k)]+=x
    over=both=0.
    for k,x in enumerate(grid):
        h,a=divmod(k,21)
        i=result(k)
        weight=x*p[i]/mass[i]
        if h+a>=3:
            over+=weight
        if h and a:
            both+=weight
    name=g["match"]
    h,a=name.split(" vs ")
    options=[]
    for kind,values,labels in [
        ("1X2",p,[h+" câștigă","Egal",a+" câștigă"]),
        ("total",[1-over,over],["Sub 2,5 goluri","Peste 2,5 goluri"]),
        ("both",[1-both,both],["Cel puțin o echipă nu marchează","Ambele marchează"])]:
        i=max(range(len(values)),key=values.__getitem__)
        if sum(abs(v-values[i])<1e-10 for v in values)>1:
            continue
        options.append(dict(match=name,kickoff=g["kickoff"],kind=kind,index=i,label=labels[i],
                            probability=values[i],fair=1/values[i]))
    return options


def shortlist(games):
    options={}
    for g in games:
        for s in scenarios(g):
            options.setdefault((s["match"],s["kind"]),s)
    ordered=sorted(options.values(),key=lambda s:(-s["probability"],s["kickoff"],s["match"]))
    chosen=[]
    used=set()
    for s in ordered:
        if s["match"] not in used:
            used.add(s["match"])
            chosen.append(s)
            if len(chosen)==3:
                return chosen
    return (chosen+[s for s in ordered if s not in chosen])[:3]


def replay(rows):
    days=defaultdict(list)
    scores={}
    for r in rows:
        day=datetime.fromisoformat(r["kickoff"]).astimezone(RO).date()
        name=r["home"]+" vs "+r["away"]
        days[day].append(dict(match=name,kickoff=r["kickoff"],cal=r["cal"],params=r["params"]))
        scores[day,name]=r["score"]
    stats=defaultdict(lambda:dict(n=0,hits=0,expected=0.))
    perfect=full=0
    for day,games in days.items():
        selections=shortlist(games)
        correct=0
        for s in selections:
            h,a=scores[day,s["match"]]
            observed={"1X2":0 if h>a else 1 if h==a else 2,"total":int(h+a>2),"both":int(h>0 and a>0)}
            correct+=int(observed[s["kind"]]==s["index"])
            for key in ("all",s["kind"]):
                stats[key]["n"]+=1
                stats[key]["hits"]+=int(observed[s["kind"]]==s["index"])
                stats[key]["expected"]+=s["probability"]
        full+=int(len(selections)==3)
        perfect+=int(correct==3)
    return dict(full=full,perfect=perfect,days=len(days),matches=len(rows),stats=stats)
