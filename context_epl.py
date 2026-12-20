"""Public team schedule and stadium forecast snapshots, separate from model inputs."""
from datetime import datetime,timezone,timedelta
from urllib.request import urlopen
import json
from quality import club,load,store,numeric

ESPN="https://site.api.espn.com/apis/site/v2/sports/soccer/"
STADIUM={"Arsenal":(51.555,-.108),"Aston Villa":(52.509,-1.885),"Bournemouth":(50.735,-1.838),
"Brentford":(51.49,-.289),"Brighton":(50.862,-.083),"Chelsea":(51.481,-.191),
"Coventry":(52.448,-1.495),"Crystal Palace":(51.398,-.085),"Everton":(53.425,-3.003),
"Fulham":(51.475,-.222),"Hull":(53.746,-.368),"Ipswich":(52.055,1.145),
"Leeds":(53.778,-1.572),"Liverpool":(53.431,-2.961),"Man City":(53.483,-2.2),
"Man United":(53.463,-2.291),"Newcastle":(54.975,-1.622),"Nott'm Forest":(52.94,-1.133),
"Sunderland":(54.914,-1.388),"Tottenham":(51.604,-.067)}
RIVALS=[{"Arsenal","Tottenham"},{"Man City","Man United"},{"Liverpool","Everton"},
        {"Newcastle","Sunderland"},{"Liverpool","Man United"},{"Chelsea","Fulham"},
        {"Brighton","Crystal Palace"},{"Leeds","Man United"}]


def fetch(url):
    with urlopen(url,timeout=8) as response:
        return json.loads(response.read(4_000_000))


def forecast(data,kickoff):
    hourly=data["hourly"]
    key=kickoff.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:00")
    i=hourly["time"].index(key)
    temp,rain,wind=[hourly[k][i] for k in ("temperature_2m","precipitation","wind_speed_10m")]
    numeric([temp],-60,60)
    numeric([rain,wind],0,350)
    return [temp,rain,wind]


def schedule(data,team):
    events=[]
    for event in data["events"]:
        comp=event["competitions"][0]
        if not comp["status"]["type"].get("completed"):
            continue
        if not any(str(c["team"]["id"])==str(team) for c in comp["competitors"]):
            continue
        events.append([datetime.fromisoformat(event["date"]).astimezone(timezone.utc).isoformat(),
                       event["league"]["name"],event["name"]])
    if not events:
        raise ValueError("No completed events")
    return events


def context(folder,year,now,fixtures,games,refresh,notes):
    path=folder/f"context-{year}.json"
    data=load(path,dict(schedule={},weather={}))
    targets=[(h,a,r["dt"]) for (h,a),r in fixtures.items() if not r["issues"]
             and (h,a) not in games and now<r["dt"]<=now+timedelta(days=8)]
    stamp=now.isoformat()
    errors=(ValueError,TypeError,KeyError,OSError,IndexError)
    if refresh and targets:
        try:
            teams=fetch(ESPN+"eng.1/teams")["sports"][0]["leagues"][0]["teams"]
            ids={club(t["team"]["displayName"]):int(t["team"]["id"]) for t in teams}
        except errors:
            ids={}
            notes.append("Program ESPN indisponibil")
        for t in sorted({c for h,a,_ in targets for c in (h,a)}):
            if t not in ids:
                continue
            try:
                url=ESPN+f"all/teams/{ids[t]}/schedule"
                data["schedule"][t]=dict(time=stamp,events=schedule(fetch(url),ids[t]))
            except errors:
                notes.append("Program incomplet · "+t)
        for h,a,kick in targets:
            if h not in STADIUM:
                continue
            lat,lon=STADIUM[h]
            url=f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&forecast_days=10&hourly=temperature_2m,precipitation,wind_speed_10m"
            try:
                data["weather"][kick.isoformat()+h]=dict(time=stamp,values=forecast(fetch(url),kick))
            except errors:
                notes.append("Prognoză indisponibilă · "+h)
    data["matches"]={}
    for h,a,kick in targets:
        weather=data["weather"].get(kick.isoformat()+h)
        if weather and now-datetime.fromisoformat(weather["time"])>timedelta(hours=12):
            weather=None
        teams=[]
        for t in (h,a):
            source=data["schedule"].get(t,{})
            recent={r["dt"].date().isoformat():(r["dt"],"Premier League",x+" – "+y)
                    for (x,y),r in games.items() if t in (x,y) and not r["issues"] and r["dt"]<now}
            for start,league,name in source.get("events",[]):
                dt=datetime.fromisoformat(start)
                if dt<now and (kick-dt).days<=40:
                    recent.setdefault(dt.date().isoformat(),(dt,league,name))
            ordered=sorted(recent.values(),reverse=True)
            teams.append(dict(team=t,events=[[d.isoformat(),l,n] for d,l,n in ordered[:5]],
                gap=round((kick-ordered[0][0]).total_seconds()/3600) if ordered else None,
                matches14=sum(now-d<=timedelta(days=14) for d,_,_ in ordered),checked=source.get("time")))
        data["matches"][h+" vs "+a]=dict(teams=teams,weather=weather,derby={h,a} in RIVALS)
    store(path,json.dumps(data).encode())

