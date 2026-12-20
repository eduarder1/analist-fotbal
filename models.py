from collections import defaultdict
from math import exp, log
from statistics import mean
import csv


def xg_map(files):
    out = {}
    for path in files:
        with path.open(encoding="utf-8-sig",errors="replace") as stream:
            for row in csv.DictReader(stream):
                if row.get("HxG") and row.get("AxG"):
                    out[row["Date"],row["HomeTeam"],row["AwayTeam"]] = [float(row[k]) for k in ("HxG","AxG")]
    return out


def poisson(h,a):
    def masses(rate):
        p = [exp(-rate)]
        for n in range(1,21):
            p.append(p[-1]*rate/n)
        return p
    weights = [0.,0.,0.]
    for i,x in enumerate(masses(h)):
        for j,y in enumerate(masses(a)):
            weights[0 if i>j else 1 if i==j else 2] += x*y
    return [v/sum(weights) for v in weights]


class Form:
    def __init__(self):
        self.games = defaultdict(list)

    def update(self,h,a,score,xg):
        for i,club in enumerate((h,a)):
            self.games[club].append((i,*[score[k] if not xg else (score[k]+xg[k])/2 for k in (i,1-i)]))

    def rates(self,h,a):
        def strength(team,venue,index,prior):
            rows = self.games[team][-10:]
            weights = [1 if v==venue else .55 for v,*_ in rows]
            return (prior*3+sum(w*r[index] for w,r in zip(weights,rows)))/(3+sum(weights))
        home = strength(h,0,1,1.55)*strength(a,1,2,1.55)/1.55
        away = strength(a,1,1,1.25)*strength(h,0,2,1.25)/1.25
        return min(home,5),min(away,5)


def metrics(rows):
    if not rows:
        return {}
    result = {}
    for key in ["elo","poisson","mix","prob"]:
        pairs = [(r[key],0 if r["score"][0]>r["score"][1] else 1 if r["score"][0]==r["score"][1] else 2) for r in rows]
        result[key] = dict(n=len(rows),accuracy=mean(p.index(max(p))==i for p,i in pairs),
            draws=sum(p.index(max(p))==1 for p,i in pairs),
            expected=sum(p[1] for p,i in pairs),actual=sum(i==1 for p,i in pairs),
            brier=mean(sum((v-(j==i))**2 for j,v in enumerate(p)) for p,i in pairs),
            loss=mean(-log(p[i]) for p,i in pairs))
    return result


def blend(elo,goals):
    return [.5*(x+y) for x,y in zip(elo,goals)]


class Adaptive:
    """Online multinomial regression with Elo as a fixed offset."""
    def __init__(self):
        self.weights = [[0.]*4 for _ in range(3)]

    def predict(self,elo,goals,rates):
        self.features = [1.,elo[0]-elo[2],goals[0]-goals[2],(sum(rates)-2.8)/2]
        raw = [v*exp(sum(w*x for w,x in zip(row,self.features))) for v,row in zip(elo,self.weights)]
        self.last = [v/sum(raw) for v in raw]
        return self.last

    def observe(self,index):
        for i,row in enumerate(self.weights):
            for j,x in enumerate(self.features):
                row[j] += .022*(((i==index)-self.last[i])*x-.025*row[j])
