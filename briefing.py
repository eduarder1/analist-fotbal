"""Local alerts, fixture briefings and confirmed lineups."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from collections import defaultdict
import json
from quality import club,load,store
from context_epl import fetch,ESPN
from review import evaluate,truth

RO=ZoneInfo("Europe/Bucharest")


def lineup(payload,h,a,kick):
    comp=payload["header"]["competitions"][0]
    if datetime.fromisoformat(comp["date"])!=kick:
        raise ValueError("Kickoff changed")
    result={}
    for side in payload.get("rosters",[]):
        name=club(side["team"]["displayName"])
        xi=sorted((r for r in side["roster"] if r.get("starter") is True),
                  key=lambda r:int(r.get("formationPlace") or 99))
        if len(xi)!=11 or len({r["athlete"]["id"] for r in xi})!=11:
            continue
        result[name]=dict(formation=side.get("formation"),names=[
            r["athlete"].get("shortName") or r["athlete"]["displayName"] for r in xi])
    return result if set(result)=={h,a} else {}


def check(folder,now,fixtures,notes):
    path=folder/"lineups.json"
    saved=load(path,{})
    days={}
    for (h,a),row in fixtures.items():
        kick=row["dt"]
        key=kick.isoformat()+" "+h+" vs "+a
        if row["issues"] or key in saved or not -timedelta(minutes=20)<=kick-now<=timedelta(minutes=80):
            continue
        try:
            day=kick.strftime("%Y%m%d")
            if day not in days:
                days[day]=fetch(ESPN+"eng.1/scoreboard?dates="+day)["events"]
            for event in days[day]:
                teams={club(c["team"]["displayName"]) for c in event["competitions"][0]["competitors"]}
                if teams!={h,a}:
                    continue
                link=ESPN+"eng.1/summary?event="+str(int(event["id"]))
                sides=lineup(fetch(link),h,a,kick)
                if sides:
                    saved[key]=dict(teams=sides,url=link,time=now.isoformat())
        except (ValueError,TypeError,KeyError,OSError,IndexError) as exc:
            notes.append(f"Formații {h} – {a} · {exc}")
    if saved!=load(path,{}):
        store(path,json.dumps(saved).encode())


def monthly(book):
    groups=defaultdict(list)
    for r in book.values():
        start=datetime.fromisoformat(r["kickoff"])
        if r.get("score") and not r.get("rescheduled") and datetime.fromisoformat(r["created"])<start:
            groups[start.astimezone(RO).strftime("%Y-%m")].append((r["prob"],truth(r["score"])))
    return {k:evaluate(v) for k,v in sorted(groups.items())}


def build(folder,now,year,data):
    path=folder/f"bulletin-{year}.json"
    old=load(path,{})
    players=data["players"]
    states={str(r["code"]):r["state"] for r in players.get("people",[]) if r.get("code")}
    alerts=list(old.get("alerts",[]))
    for r in players.get("people",[]):
        prior=old.get("states",{}).get(str(r.get("code")))
        if prior and prior!=r["state"] and r["recentStarts"]>=1:
            alerts.append([now.isoformat(),r["team"],r["short"],prior,r["state"]])
    alerts=[a for a in alerts if now-datetime.fromisoformat(a[0])<timedelta(days=3)]
    result=dict(states=states or old.get("states",{}),alerts=alerts,months=monthly(data["book"]))
    store(path,json.dumps(result).encode())
    lines=["# Analist fotbal · "+data["stamp"],"","## Înaintea etapei",""]
    confirmed=load(folder/"lineups.json",{})
    for game in data["next"]:
        h,a=game["match"].split(" vs ")
        lines.append("- "+game["time"]+" · "+game["match"])
        game["xi"]=confirmed.get(game["kickoff"]+" "+game["match"])
        for team in (h,a):
            if game["xi"]:
                lines.append("  - "+team+" · "+", ".join(game["xi"]["teams"][team]["names"]))
            flags=[r["short"]+" ("+r["state"]+")" for r in players.get("people",[])
                   if r["team"]==team and r["state"]!="Disponibil" and r["recentStarts"]]
            if flags:
                lines.append("  - Semnale FPL · "+team+" · "+", ".join(flags))
    lines+=["","## Schimbări FPL în ultimele 72 de ore",""]
    lines.extend("- "+" · ".join(a) for a in alerts)
    if not alerts:
        lines.append("Nicio schimbare detectată față de importul precedent.")
    lines+=["","## Ultimele șapte zile",""]
    recent=[r for r in data["rows"] if 0<=(now.astimezone(RO).date()-datetime.fromisoformat(r["date"]).date()).days<7]
    lines.extend(f"- {r['date']} · {r['home']} {r['score'][0]}–{r['score'][1]} {r['away']} · {r['status']}" for r in recent)
    lines+=["","## Bilanț lunar · estimări salvate înainte de start",""]
    lines.extend(f"- {k} · {r['n']} meciuri · {r['accuracy']:.1%} corecte · Brier {r['brier']:.4f}" for k,r in result["months"].items())
    if not result["months"]:
        lines.append("Încă nu există estimări cu rezultat final.")
    lines+=["","## Starea surselor","",*data["audit"]["warnings"]]
    store(folder/"buletin.md","\n".join(lines).encode())
    return result

