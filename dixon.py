"""Online goal strengths, Dixon-Coles low-score correction and calibration."""
from collections import Counter, defaultdict
from math import exp, log
from random import Random


def bound(x,low,high):
    return min(high,max(low,x))


def distribution(x,y,rho):
    def mass(rate):
        values=[exp(-rate)]
        for k in range(1,21):
            values.append(values[-1]*rate/k)
        return values
    factors={(0,0):1-x*y*rho,(0,1):1+x*rho,(1,0):1+y*rho,(1,1):1-rho}
    if min(factors.values())<=0:
        raise ValueError("Non-positive Dixon-Coles factor")
    a,b=mass(x),mass(y)
    grid=[u*v*factors.get((i,j),1) for i,u in enumerate(a) for j,v in enumerate(b)]
    total=sum(grid)
    return [v/total for v in grid]


def result(n):
    i,j=divmod(n,21)
    return 0 if i>j else 1 if i==j else 2


def simulate(params,seed,n=100_000):
    grid=distribution(*params)
    counts=Counter(Random(seed).choices(range(len(grid)),weights=grid,k=n))
    outcomes=[0,0,0]
    for cell,count in counts.items():
        outcomes[result(cell)]+=count
    return dict(n=n,prob=[v/n for v in outcomes],scores=[
        [*divmod(cell,21),count/n] for cell,count in counts.most_common(5)])


class Dixon:
    def __init__(self):
        self.attack=defaultdict(float)
        self.defence=defaultdict(float)
        self.home=log(1.55/1.25)
        self.base=log(1.25)
        self.rho=-.05
        self.power=1.

    def predict(self,h,a):
        def rate(t,o,adv):
            return bound(exp(self.base+adv+self.attack[t]-self.defence[o]),.18,4.5)
        x,y=rate(h,a,self.home),rate(a,h,0)
        rho=bound(self.rho,-.9/max(x,y),.9/(x*y))
        p=[0.,0.,0.]
        for k,v in enumerate(distribution(x,y,rho)):
            p[result(k)]+=v
        adjusted=[v**self.power for v in p]
        return dict(dc=p,cal=[v/sum(adjusted) for v in adjusted],params=[x,y,rho],
                    advantage=exp(self.home),power=self.power)

    def update(self,h,a,score,xg,estimate):
        x,y,rho=estimate["params"]
        # Expected goals and actual goals enter only after the match day.
        target=score if xg is None else [(g+q)/2 for g,q in zip(score,xg)]
        dh,da=target[0]-x,target[1]-y
        for t,attack,against in [(h,dh,da),(a,da,dh)]:
            self.attack[t]=bound(.987*self.attack[t]+.038*attack,-.8,.8)
            self.defence[t]=bound(.987*self.defence[t]-.038*against,-.8,.8)
        self.home=bound(self.home+.003*(dh-da),-.15,.55)
        self.base=bound(self.base+.002*(dh+da),-.2,.6)
        deriv={(0,0):-x*y,(0,1):x,(1,0):y,(1,1):-1}.get(tuple(score),0)
        self.rho=bound(.998*self.rho+.002*deriv/(1+rho*deriv),-.18,.12)
        i=0 if score[0]>score[1] else 1 if score[0]==score[1] else 2
        logs=list(map(log,estimate["dc"]))
        gradient=logs[i]-sum(p*l for p,l in zip(estimate["cal"],logs))
        self.power=bound(self.power+.012*gradient,.55,1.8)

