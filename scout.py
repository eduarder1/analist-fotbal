"""Local-only personalization, aggregate shot zones and match-day snapshots."""
from collections import defaultdict
from datetime import datetime
import csv
import json
from quality import club,load,store
from context_epl import ESPN,fetch
from briefing import RO


def zones(folder,year):
    result={}
    for season in range(year-2,year):
        fixtures=folder/f"xg-{season}.csv"
        shots=folder/f"shots-{season}.csv"
        if not (shots.exists() and fixtures.exists()):
            continue
        def read(path):
            with path.open(encoding="utf-8-sig") as f:
                yield from csv.DictReader(f)
        teams={r["fixture_id"]:[club(r["home"]),club(r["away"])] for r in read(fixtures)}
        by_team=defaultdict(list)
        for r in read(shots):
            if r["fixture_id"] not in teams or r["side"] not in ("h","a"):
                continue
            x,y=float(r["x"]),float(r["y"])
            if not (0<=x<=1 and 0<=y<=1):
                continue
            i=int(r["side"]=="a")
            pair=teams[r["fixture_id"]]
            by_team[pair[i]].append([round(x,3),round(y,3),r["player"],r["situation"],
                int(r["result"]=="Goal"),round(float(r["understat_xg"]),3),r["assisted_by"],pair[1-i]])
        result[str(season)]=by_team
    return result


def live(folder,now,notes):
    day=now.astimezone(RO).strftime("%Y%m%d")
    try:
        games=[]
        for event in fetch(ESPN+"eng.1/scoreboard?dates="+day)["events"]:
            c=event["competitions"][0]
            teams={r["homeAway"]:r for r in c["competitors"]}
            status=event["status"]
            phase=status["type"]["state"]
            match=dict(teams=[club(teams[k]["team"]["displayName"]) for k in ("home","away")],
                       score=[int(teams[k]["score"]) for k in ("home","away")] if phase!="pre" else None,
                       phase=phase,clock=status["type"]["shortDetail"],events=[],stats=[])
            games.append(match)
            if phase!="in":
                continue
            try:
                summary=fetch(ESPN+"eng.1/summary?event="+str(int(event["id"])))
                match["events"]=[[r.get("clock",{}).get("displayValue",""),r.get("shortText") or r.get("text","")]
                                  for r in summary.get("keyEvents",[]) if not r.get("shootout")]
                stats={v["homeAway"]:{r["name"]:r["displayValue"] for r in v["statistics"]}
                       for v in summary["boxscore"]["teams"]}
                for key,label in (("possessionPct","Posesie"),("totalShots","Șuturi"),("shotsOnTarget","Pe poartă"),("wonCorners","Cornere")):
                    if all(key in stats[k] for k in ("home","away")):
                        match["stats"].append([label,stats["home"][key],stats["away"][key]])
            except (OSError,ValueError,TypeError,KeyError,IndexError):
                notes.append("ESPN · detalii live indisponibile")
        store(folder/"live.json",json.dumps(dict(time=now.isoformat(),games=games)).encode())
    except (OSError,ValueError,TypeError,KeyError,IndexError):
        notes.append("ESPN live · ultima copie poate fi veche")


def integrate(folder,year,data):
    data.update(prefs=load(folder/"preferences.json",{}),live=load(folder/"live.json",{}),
                research=load(folder/f"research-{year}.json",{}),zones=zones(folder,year))
    p=data["prefs"]
    if not p:
        return
    with (folder/"buletin.md").open("a",encoding="utf8") as f:
        f.write("\n\n## Favorite personale\n")
        for m in data["next"]:
            if p.get("club") in m["match"].split(" vs "):
                f.write(f"- {m['time']} · {m['match']}\n")
        for r in data["players"].get("people",[]):
            if r.get("code") in [p.get("favorite"),*p.get("watch",[])]:
                f.write(f"- {r['name']} · {r['state']} · {r['minutes']:.0f} min · xG {r['xg']:.2f} · xA {r['xa']:.2f}\n")
