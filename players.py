"""FPL season and completed-round snapshots, for local use."""
from datetime import datetime, timezone
from quality import club, load, store, numeric
import json

ROLES={1:"Portar",2:"Fundaș",3:"Mijlocaș",4:"Atacant"}
STATE={"a":"Disponibil","u":"Indisponibil","i":"Accidentat","s":"Suspendat",
       "d":"Incert","n":"Inapt","l":"Împrumutat"}


def roster(info,rounds):
    teams={t["id"]:club(t["name"]) for t in info["teams"]}
    if len(set(teams.values()))!=20:
        raise ValueError("Invalid FPL clubs")
    people=[]
    seen=set()
    for r in info["elements"]:
        if r.get("removed") or r["element_type"] not in ROLES:
            continue
        pid=r["id"]
        if pid in seen:
            raise ValueError("Duplicate FPL player")
        seen.add(pid)
        samples=[v[pid] for v in rounds.values() if pid in v]
        mins,starts,g,a,xg,xa=numeric([r[k] for k in ("minutes","starts","goals_scored","assists","expected_goals","expected_assists")],0,5000)
        chance=r["chance_of_playing_next_round"]
        if chance is not None:
            numeric([chance],0,100)
        u21=None
        if r.get("birth_date"):
            birth=datetime.fromisoformat(r["birth_date"]).date()
            now=datetime.now(timezone.utc).date()
            u21=now.year-birth.year-((now.month,now.day)<(birth.month,birth.day))<21
        people.append(dict(u21=u21,id=pid,code=int(r['code']),name=(r["first_name"]+" "+r["second_name"]).strip(),
            short=r["web_name"],team=teams[r["team"]],role=ROLES[r["element_type"]],
            state=STATE.get(r["status"],"Necunoscut"),chance=chance,
            extra={key:float(r[key]) for key in ("yellow_cards","red_cards","saves","clean_sheets","tackles","recoveries","defensive_contribution","expected_goals_conceded","total_points","penalties_saved","penalties_missed","own_goals","goals_conceded","clearances_blocks_interceptions","bonus") if r.get(key) not in (None,'','None')},
            minutes=mins,starts=starts,goals=g,assists=a,xg=xg,xa=xa,
            last=sum(v[0] for v in samples),recentStarts=sum(v[1] for v in samples),
            points=sum(v[2] for v in samples),coverage=len(samples),joined=r.get("team_join_date")))
    if len(people)<300:
        raise ValueError("Incomplete FPL roster")
    return sorted(people,key=lambda v:-v["minutes"])


def collect(folder,year,info,fetch,notes):
    path=folder/f"players-{year}.json"
    finished=[r["id"] for r in info["events"] if r["finished"]][-5:]
    old=load(path,{})
    rounds={}
    for n in finished:
        try:
            if str(n) in old.get("rounds",{}):
                rounds[n]={int(k):v for k,v in old["rounds"][str(n)].items()}
                continue
            events=fetch(f"event/{n}/live")["elements"]
            if len(events)<300:
                raise ValueError("Incomplete round")
            rounds[n]={r["id"]:[*numeric([r["stats"]["minutes"],r["stats"]["starts"]],0,300),
                                 int(r["stats"]["total_points"])] for r in events}
        except (ValueError,TypeError,KeyError,OSError) as exc:
            notes.append(f"FPL etapa {n} · {exc}")
    players=roster(info,rounds)
    moves=old.get("moves",[])
    former={r["id"]:r["team"] for r in old.get("people",[])}
    now=datetime.now(timezone.utc).isoformat()
    for r in players:
        if former.get(r["id"],r["team"])!=r["team"]:
            moves.append([now,r["name"],former[r["id"]],r["team"]])
    data=dict(time=now,people=players,rounds=rounds,moves=moves,
              nextRound=next((r["id"] for r in info["events"] if r["is_next"]),None))
    store(path,json.dumps(data).encode())


def display(folder,year):
    data=load(folder/f"players-{year}.json",{})
    if data:
        data["rounds"]=list(data["rounds"])
    return data
