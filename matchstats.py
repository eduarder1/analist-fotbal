"""Descriptive statistics only. Never used as pre-match inputs."""
import csv
import io
import json
import zipfile
from collections import defaultdict
from datetime import datetime
from urllib.request import urlopen
from quality import club, UK, load, store, numeric, XGT


def shot_index(raw,year):
    goals=defaultdict(list)
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        if r["competition"]!="epl" or int(r["season"])!=year:
            raise ValueError("Wrong competition")
        match=goals[r["fixture_id"]]
        if r["result"] in ("Goal","OwnGoal"):
            if r["side"] not in ("h","a"):
                raise ValueError("Invalid side")
            side=int(r["side"]=="a") ^ int(r["result"]=="OwnGoal")
            match.append((side,int(r["minute"]),r["situation"]))
    if len(goals)!=380:
        raise ValueError("Incomplete shot data")
    return goals


def historic(folder,year,refresh,notes):
    out={}
    path=folder/"metrics.zip"
    if path.exists():
        try:
            with zipfile.ZipFile(path) as z, z.open("understat_match_1524.csv") as f:
                for r in csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig")):
                    if r["league"]!="EPL":
                        continue
                    key=int(r["season"]),club(r["team_h"]),club(r["team_a"])
                    score=[int(r["h_goals"]),int(r["a_goals"])]
                    if r["h_ppda"] and r["a_ppda"]:
                        out[key]=(score,dict(PPDA=numeric([r["h_ppda"],r["a_ppda"]],0,500)))
        except (ValueError,KeyError,OSError,zipfile.BadZipFile) as exc:
            notes.append(f"PPDA · {exc}")
    for y in (2024,2025):
        fixtures=folder/f"xg-{y}.csv"
        if y>year or not fixtures.exists():
            continue
        path=folder/f"shots-{y}.csv"
        try:
            if refresh and not path.exists():
                with urlopen(XGT.format(y).replace("fixtures.csv","shots.csv"),timeout=20) as response:
                    raw=response.read(6_000_000)
                shot_index(raw,y)
                store(path,raw)
            if not path.exists():
                continue
            goals=shot_index(path.read_bytes(),y)
            with fixtures.open(encoding="utf-8-sig") as f:
                for r in csv.DictReader(f):
                    g=goals[r["fixture_id"]]
                    score=list(map(int,r["score"].split("-")))
                    if [sum(s==i for s,_,_ in g) for i in (0,1)]!=score:
                        continue
                    dead={"SetPiece","FromCorner","DirectFreekick","Penalty"}
                    late=[sum(s==i and minute>=75 for s,minute,_ in g) for i in (0,1)]
                    fixed=[sum(s==i and kind in dead for s,_,kind in g) for i in (0,1)]
                    out[y,club(r["home"]),club(r["away"])]=(score,dict(Late=late,Fixed=fixed))
        except (ValueError,KeyError,OSError) as exc:
            notes.append(f"xGTables {y} · {exc}")
    return out


def espn_details(raw,h,a,dt,score):
    match=json.loads(raw)
    game=match["header"]["competitions"][0]
    if game["status"]["type"]["name"]!="STATUS_FULL_TIME":
        raise ValueError("Not FT")
    if datetime.fromisoformat(game["date"]).astimezone(UK)!=dt:
        raise ValueError("Kickoff mismatch")
    sides=("home","away")
    teams={r["homeAway"]:r for r in game["competitors"]}
    if [int(teams[t]["score"]) for t in sides]!=score:
        raise ValueError("Score mismatch")
    box={r["homeAway"]:r for r in match["boxscore"]["teams"]}
    for group in (teams,box):
        if [club(group[t]["team"]["displayName"]) for t in sides]!=[h,a]:
            raise ValueError("Club mismatch")
    data=[{s["name"]:s["displayValue"] for s in box[t]["statistics"]} for t in sides]
    stats={}
    for k,name in dict(C="wonCorners",S="totalShots",ST="shotsOnTarget",F="foulsCommitted",
                       Y="yellowCards",R="redCards",Poss="possessionPct").items():
        if all(name in x for x in data):
            stats[k]=numeric([x[name].rstrip("%") for x in data],0,100)
    if "Poss" in stats and abs(sum(stats["Poss"])-100)>1:
        del stats["Poss"]
    if "ST" in stats and ("S" not in stats or any(x>y for x,y in zip(stats["ST"],stats["S"]))):
        del stats["ST"]
    events=[e for e in match.get("keyEvents",[]) if e.get("scoringPlay")]
    if len(events)==sum(score):
        goals=[[e for e in events if e.get("team",{}).get("id")==teams[t]["team"]["id"]] for t in sides]
        if list(map(len,goals))==score:
            stats["HT"]=[sum(e["period"]["number"]==1 for e in g) for g in goals]
            stats["Late"]=[sum(e["clock"]["value"]>=4500 for e in g) for g in goals]
    return stats


def enrich_games(folder,archive,year,refresh,report):
    notes=report["warnings"]
    supplement=historic(folder,year,refresh,notes)
    cache=folder/"details.json"
    saved=load(cache,{})
    for y,season in archive.items():
        for (h,a),r in season.items():
            if r["issues"]:
                continue
            item=supplement.get((y,h,a))
            if item and item[0]==r["score"]:
                r["stats"].update(item[1])
            for link in r.get("links",[]):
                if not link.startswith("https://www.espn.com/soccer/match/_/gameId/"):
                    continue
                try:
                    event=int(link.split("/")[-1])
                    if refresh and link not in saved:
                        with urlopen(f"https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/summary?event={event}",timeout=10) as response:
                            stats=espn_details(response.read(4_000_000),h,a,r["dt"],r["score"])
                        saved[link]=dict(teams=[h,a],score=r["score"],stats=stats,date=r["dt"].isoformat())
                    x=saved.get(link)
                    if x and x["teams"]==[h,a] and x["score"]==r["score"] and x["date"]==r["dt"].isoformat():
                        for k,v in x["stats"].items():
                            r["stats"].setdefault(k,v)
                except (ValueError,KeyError,OSError,TypeError,IndexError) as exc:
                    notes.append(f"ESPN {h} – {a} · {exc}")
            if "HT" in r["stats"]:
                r["stats"]["SH"]=[g-c for g,c in zip(r["score"],r["stats"]["HT"])]
    if saved!=load(cache,{}):
        store(cache,json.dumps(saved).encode())
