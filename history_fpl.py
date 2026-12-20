"""FPL player snapshots. Match people by stable FPL code, not seasonal ID."""
import csv
import io
import json
from urllib.request import urlopen
from quality import load,store
from players import roster

BASE="https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/master/data/"


def parse(teams,players):
    def records(raw):
        return csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    info=dict(teams=[dict(id=int(r["id"]),name=r["name"]) for r in records(teams)],elements=[])
    for r in records(players):
        if r["element_type"] not in ("1","2","3","4"):
            continue
        for key in ("team","id","element_type","code"):
            r[key]=int(r[key])
        r.update(birth_date=None,removed=False,chance_of_playing_next_round=None,status="",team_join_date=None)
        info["elements"].append(r)
    people=roster(info,{})
    if len(set(i["code"] for i in people))!=len(people):
        raise ValueError("Duplicate FPL codes")
    return people


def historic_players(folder,year,refresh,notes):
    for y in range(year-2,year):
        path=folder/f"players-{y}.json"
        if path.exists() or not refresh:
            continue
        try:
            def download(name):
                with urlopen(f"{BASE}{y}-{(y+1)%100:02}/{name}.csv",timeout=12) as response:
                    return response.read(6_000_000)
            data=parse(download("teams"),download("players_raw"))
            store(path,json.dumps(dict(people=data,rounds={},moves=[],archive=True)).encode())
        except (ValueError,OSError,KeyError,TypeError) as exc:
            notes.append(f"FPL {y} · {exc}")


def combine(seasons):
    groups={}
    for y,people in seasons.items():
        for r in people:
            if r["minutes"]>0:
                groups.setdefault(r["code"],[]).append((y,r))
    out=[]
    for code,items in groups.items():
        items.sort(reverse=True,key=lambda v:v[0])
        latest=items[0][1]
        entry=dict(latest,id=code,years=[y for y,_ in items])
        for k in ("minutes","starts","goals","assists","xg","xa"):
            entry[k]=sum(r[k] for _,r in items)
        keys=set.intersection(*(set(r["extra"]) for _,r in items))
        entry["extra"]={k:sum(r["extra"][k] for _,r in items) for k in keys}
        out.append(entry)
    return out


def windows(folder,year,people):
    seasons={year:people}
    for y in (year-1,year-2):
        data=load(folder/f"players-{y}.json",{})
        if data.get("people"):
            seasons[y]=data["people"]
    return {str(y):[r for r in rows if r.get("code") and r["minutes"]>0] for y,rows in seasons.items()}
