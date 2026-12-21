"""Bucharest matchday report. Experimental screening, separate from the ledger."""
from datetime import datetime, timedelta
from math import isfinite
from zoneinfo import ZoneInfo
import json
from quality import store, code
from performance import outlook

RO = ZoneInfo("Europe/Bucharest")


def recent(profile):
    games = profile.get("games", [])[-5:]
    return dict(n=len(games), form="".join({0:"Î",1:"E",3:"V"}[g["pts"]] for g in games),
                scored=sum(g["goals"] for g in games), conceded=sum(g["against"] for g in games))


def screen(game, teams, audit, now):
    if any(t["n"] < 5 for t in teams):
        return [], "Mai puțin de cinci rezultate pentru o echipă."
    if audit["counts"].get("Conflict"):
        return [], "Conflict în datele sezonului."
    files = audit["files"]
    for key in ("fixtures.csv",code(audit["year"])+".csv",f'fpl-{audit["year"]}.json'):
        if not files.get(key) or not -300 <= (now-datetime.fromisoformat(files[key])).total_seconds() <= (900 if key=='fixtures.csv' else 21600):
            return [], "Cote mai vechi de 15 minute, alte date peste șase ore sau surse lipsă."
    h,a = game["match"].split(" vs ")
    if not any(r["home"]==h and r["away"]==a and r["dt"]==game["kickoff"] and
               {"FPL","Football-Data"}.issubset(r["sources"]) for r in audit["records"]):
        return [], "Program neconfirmat în ambele surse."
    odds = game.get("odds") or []
    if len(odds)!=3 or not all(isinstance(v,(float,int)) and 1<v<1000 for v in odds):
        return [], "Cote 1/X/2 incomplete."
    models = [game[k] for k in ("prob","dc","cal")]
    if any(len(p)!=3 or not all(isfinite(x) and 0<=x<=1 for x in p) or abs(sum(p)-1)>.001 for p in models):
        return [], "Probabilități invalide."
    picks=[]
    for i,price in enumerate(odds):
        values=[p[i] for p in models]
        low,high=min(values),max(values)
        if high-low<=.08 and low-1/price>=.03:
            picks.append(dict(match=game["match"],kickoff=game["kickoff"],outcome=["1","X","2"][i],
                              label=[h,"Egal",a][i],odds=price,low=low,high=high,
                              gap=low-1/price,read=files["fixtures.csv"]))
    return picks, "" if picks else "Diferență insuficientă față de cotă sau modele divergente."


def three_way(game,audit,now):
    """Use one calibrated distribution. Never infer missing bookmaker prices."""
    p=game.get("cal") or []
    if len(p)!=3 or not all(isinstance(v,(float,int)) and isfinite(v) and 0<v<1 for v in p) or abs(sum(p)-1)>1e-6:
        return None
    h,a=game["match"].split(" vs ")
    stamp=audit["files"].get("fixtures.csv")
    odds=game.get("odds") or []
    confirmed=any(r["home"]==h and r["away"]==a and r["dt"]==game["kickoff"] and
                  "Football-Data" in r["sources"] and r.get("status")!="Conflict"
                  for r in audit["records"])
    fresh=stamp and -300 <= (now-datetime.fromisoformat(stamp)).total_seconds() <= 900
    rows=[]
    for i,(tag,label) in enumerate(zip(("1","X","2"),(h,"Egal",a))):
        price=odds[i] if fresh and confirmed and len(odds)==3 else None
        if not isinstance(price,(int,float)) or not 1<price<1000:
            price=None
        rows.append(dict(outcome=tag,label=label,probability=p[i],fair=1/p[i],market=price))
    return dict(model="Dixon–Coles calibrat",read=stamp if fresh and confirmed else None,rows=rows)


def build(data,now):
    day=now.astimezone(RO).date()
    report=dict(date=day.isoformat(),generated=now.isoformat(),today=[],preview=[],pick=None)
    choices=[]
    eligible=[]
    for g in data["next"]:
        start=datetime.fromisoformat(g["kickoff"]).astimezone(RO)
        delta=(start.date()-day).days
        if start<=now or delta not in (0,1,2):
            continue
        teams=[dict(name=t,**recent(data["profiles"].get(t,{}))) for t in g["match"].split(" vs ")]
        item=dict(match=g["match"],kickoff=g["kickoff"],
                  alert=(start-timedelta(minutes=45)).isoformat(),
                  threeWay=three_way(g,data["audit"],now),time=start.strftime("%d.%m %H:%M"),days=delta,teams=teams)
        if item["threeWay"]:
            item["outlook"]=outlook(g)
        if delta==0:
            candidates,item["reason"]=screen(g,teams,data["audit"],now)
            choices.extend(candidates)
            if item["threeWay"] and not data["audit"]["counts"].get("Conflict"):
                eligible.append(g)
            report["today"].append(item)
        else:
            report["preview"].append(item)
    from daily_three import shortlist
    report["scenarios"]=shortlist(eligible)
    report["pick"]=max(choices,key=lambda p:p["gap"],default=None)
    return report


def publish(folder,data,now):
    data["matchday"]=build(data,now)
    store(folder/"ziua.json",json.dumps(data["matchday"],ensure_ascii=False,indent=2).encode())
