"""Premier League data checks, evidence and local fallbacks."""
import csv
import io
import json
import math
import re
import zipfile
from collections import defaultdict, Counter
from datetime import datetime, timezone, timedelta
from urllib.parse import urlparse
from urllib.request import urlopen
from zoneinfo import ZoneInfo

UK = ZoneInfo("Europe/London")
FD = "https://www.football-data.co.uk/"
OPEN = "https://raw.githubusercontent.com/openfootball/football.json/master/"
METRICS = "https://www.kaggle.com/api/v1/datasets/download/yarknyorulmaz/understat-match-team-metrics-dataset-epl-v16-v24"
XGT = "https://www.xgtables.io/history/epl/{}/fixtures.csv"
FPL = "https://fantasy.premierleague.com/api/"
ALIASES = {"Man City":"Manchester City", "Man United":"Manchester United|Man Utd",
 "Newcastle":"Newcastle United", "Nott'm Forest":"Nottingham Forest|Nottingham|Nottm Forest",
 "Brighton":"Brighton & Hove Albion|Brighton and Hove Albion", "Wolves":"Wolverhampton Wanderers",
 "Tottenham":"Tottenham Hotspur|Spurs", "Sheffield United":"Sheffield|Sheffield Utd",
 "West Ham":"West Ham United","West Brom":"West Bromwich Albion","Leeds":"Leeds United"}
for name in "Cardiff Coventry Hull Ipswich Leicester Luton Norwich Stoke Swansea Huddersfield".split():
    ALIASES[name] = name+(" Town" if name in ("Ipswich","Huddersfield","Luton") else " City")
LOOKUP = {s.casefold():key for key,v in ALIASES.items() for s in [key,*v.split("|")]}


def club(s):
    s = " ".join(s.replace("’","'").split()).removeprefix("AFC ").removesuffix(" AFC").removesuffix(" FC")
    if not re.fullmatch(r"[A-Za-z& .'\-]{2,50}|[AB]",s):
        raise ValueError(f"Invalid club {s!r}")
    return LOOKUP.get(s.casefold(),s)


def code(year):
    return f"{year%100:02}{(year+1)%100:02}"


def instant(day,time):
    dt = datetime.fromisoformat(day+"T"+time).replace(tzinfo=UK)
    if dt.astimezone(timezone.utc).astimezone(UK)!=dt or dt.utcoffset()!=dt.replace(fold=1).utcoffset():
        raise ValueError("Invalid or ambiguous London time")
    return dt


def valid(score):
    return isinstance(score,list) and len(score)==2 and all(type(g) is int and 0<=g<=30 for g in score)


def compare(score):
    return "H" if score[0]>score[1] else "A" if score[0]<score[1] else "D"


def reference(raw):
    result = {}
    for item in json.loads(raw)["matches"]:
        key = club(item["team1"]),club(item["team2"])
        value = item.get("score",{})
        ft = value.get("ft") if isinstance(value,dict) else value
        if key in result or key[0]==key[1] or (ft is not None and not valid(ft)):
            raise ValueError("Bad reference "+str(key))
        result[key] = (item["date"],item.get("time"),ft)
    if not result or len(result)>380:
        raise ValueError("Bad reference size")
    return result


def numeric(values,low=0,high=30):
    numbers = list(map(float,values))
    if not all(math.isfinite(x) and low<=x<=high for x in numbers):
        raise ValueError("Invalid values")
    return numbers


def archive_xg(data,year):
    out={}
    if not year:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            name="understat_match_1524.csv"
            if z.getinfo(name).file_size>8_000_000:
                raise ValueError("Oversized CSV")
            data=z.read(name)
    for r in csv.DictReader(io.StringIO(data.decode("utf-8-sig"))):
        if year:
            if r["competition"]!="epl" or int(r["season"])!=year:
                raise ValueError("Wrong xG season")
            if r["totals_unreliable"]!="false":
                continue
            h,a=r["home"],r["away"]
            score=list(map(int,r["score"].split("-")))
            xg=numeric([r["home_xg"],r["away_xg"]])
        else:
            if r["league"]!="EPL":
                raise ValueError("Wrong league")
            h,a=r["team_h"],r["team_a"]
            score=[int(r["h_goals"]),int(r["a_goals"])]
            xg=numeric([r["h_xg"],r["a_xg"]])
        key=r["date"][:10],club(h),club(a)
        if key in out or not valid(score):
            raise ValueError("Invalid xG match")
        out[key]=(score,xg,"Understat / "+("xGTables" if year else "Kaggle"),r["date"].endswith(" 00:00:00"))
    if len(out)<(370 if year else 3420):
        raise ValueError("Incomplete xG archive")
    return out


def details(r,score):
    result = {}
    for stat in ("S","ST","F","C","Y","R","HT"):
        keys = ("HTHG","HTAG") if stat=="HT" else ("H"+stat,"A"+stat)
        try:
            pair = [int(r[k]) for k in keys]
            if min(pair)<0 or max(pair)>150:
                continue
            if stat=="HT" and (any(i>j for i,j in zip(pair,score)) or r.get("HTR") not in (None,"",compare(pair))):
                continue
            if stat=="ST" and ("S" not in result or any(i>j for i,j in zip(pair,result["S"]))):
                continue
            result[stat]=pair
        except (ValueError,TypeError,KeyError):
            continue
    return result


def read(raw,year,now,fixtures=False,ref=None,extra=None,strict=True):
    ref = ref or {}
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig",errors="replace")))
    required = {"Div","HomeTeam","AwayTeam","Date"} | ({"Time"} if fixtures else {"FTHG","FTAG"})
    if not required.issubset(reader.fieldnames or []):
        raise ValueError("Incomplete header")
    rows = {}
    for r in reader:
        if r["Div"]!="E0":
            if not fixtures and r["Div"]:
                raise ValueError("Wrong competition")
            continue
        h,a = key = club(r["HomeTeam"]),club(r["AwayTeam"])
        if h==a or key in rows:
            raise ValueError(f"Duplicate or self-match {key}")
        day = datetime.strptime(r["Date"],"%d/%m/%y" if len(r["Date"].split("/")[-1])==2 else "%d/%m/%Y").date()
        if day.year-(day.month<7)!=year and not (year==2019 and day.isoformat()<="2020-07-26" and day.year==2020):
            if fixtures:
                continue
            raise ValueError(f"Wrong season {day}")
        day = day.isoformat()
        rd,rt,rs = ref.get(key,(None,None,None))
        time = r.get("Time") or (rt if rd==day else None)
        if not time:
            raise ValueError(f"Missing kickoff {key} {day}")
        dt = instant(day,time)
        odds = []
        for side in "HDA":
            try:
                odds.extend(numeric([r.get("Avg"+side,r.get("BbAv"+side))],1.00001,999))
            except (TypeError,ValueError):
                odds.append(0)
        s = None if fixtures else [int(r["FTHG"]),int(r["FTAG"])]
        if fixtures and (r.get("FTHG") or r.get("FTAG")):
            raise ValueError("Score in schedule")
        if s is not None and (not valid(s) or r.get("FTR") not in (None,"",compare(s)) or dt+timedelta(minutes=90)>now):
            raise ValueError(f"Invalid or premature result {key}")
        sources = ["Football-Data"]
        issues = []
        if rs is not None and not fixtures:
            if rs!=s or rd!=day:
                issues.append("conflict")
            else:
                sources.append("OpenFootball")
        stats = details(r,s) if s else {}
        xg,provider = None,None
        if s and (r.get("HxG") or r.get("AxG")):
            xg,provider = numeric([r["HxG"],r["AxG"]]),"Football-Data"
        elif s:
            record=(extra or {}).get((day,h,a))
            if record and record[0]==s:
                xg,provider=record[1:3]
            elif not record and year in (2015,2016) and dt.hour>=19:
                candidate=(extra or {}).get(((dt.date()+timedelta(days=1)).isoformat(),h,a))
                if candidate and candidate[3] and candidate[0]==s:
                    xg,provider=candidate[1],candidate[2]+" (+1 day at midnight)"
        rows[key] = dict(dt=dt,score=s,odds=odds,sources=sources,issues=issues,referee=(r.get('Referee') or '').strip(),stats=stats,xg=xg,provider=provider)
    if not fixtures:
        clubs = {t for pair in rows for t in pair}
        if not rows or len(clubs)>20 or (strict and len(rows)>=30 and len(clubs)!=20) or (strict and year<now.year-(now.month<7) and (len(rows)!=380 or len(clubs)!=20)):
            raise ValueError(f"Invalid season {year}, {len(rows)} games")
    return rows

def store(path,data):
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_bytes(data)
    temp.replace(path)


def load(path,default):
    return json.loads(path.read_bytes()) if path.exists() else default


def update(path,url,check,refresh,notes,required=True,immutable=False):
    if refresh and immutable and path.exists():
        try:
            return check(path.read_bytes())
        except (ValueError,TypeError,KeyError,AttributeError,zipfile.BadZipFile):
            notes.append(f"{path.name} · copie deteriorată, reîncerc descărcarea")
    if refresh:
        try:
            with urlopen(url,timeout=18) as response:
                raw=response.read(12_000_001)
            if len(raw)>12_000_000:
                raise ValueError("File too large")
            parsed=check(raw)
            store(path,raw)
            return parsed
        except (OSError,ValueError,TypeError,KeyError,AttributeError,zipfile.BadZipFile) as exc:
            notes.append(f"{path.name} · actualizare respinsă ({exc}). Verifică sursa.")
    if path.exists():
        try:
            return check(path.read_bytes())
        except (ValueError,TypeError,KeyError,AttributeError,zipfile.BadZipFile):
            if required:
                raise
            notes.append(f"{path.name} · copie locală invalidă")
    if required:
        raise ValueError(f"No valid data for {path.name}")
    notes.append(f"{path.name} · indisponibil")
    return {}


def supplements(folder,refresh,notes):
    out={}
    for year in (0,2024,2025):
        path=folder/(f"xg-{year}.csv" if year else "metrics.zip")
        url=XGT.format(year) if year else METRICS
        out.update(update(path,url,lambda raw:archive_xg(raw,year),refresh,notes,False,True))
    return out


def personal(folder,year,now,refresh,notes,games,fixtures,ref):
    path=folder/f"fpl-{year}.json"
    data=load(path,[])
    if refresh:
        try:
            def fetch(name):
                with urlopen(FPL+name+"/",timeout=15) as response:
                    return json.loads(response.read(5_000_000))
            info=fetch("bootstrap-static")
            teams={r["id"]:club(r["name"]) for r in info["teams"]}
            clean={}
            for r in fetch("fixtures"):
                key=teams[r["team_h"]],teams[r["team_a"]]
                if key[0]==key[1] or key in clean or (ref and key not in ref):
                    raise ValueError("Unexpected FPL match")
                start=r["kickoff_time"]
                score=[r["team_h_score"],r["team_a_score"]] if r["finished"] is True else None
                if start:
                    dt=datetime.fromisoformat(start).astimezone(UK)
                    if dt.year-(dt.month<7)!=year:
                        raise ValueError("Wrong FPL season")
                if score is not None and (not start or not valid(score) or dt+timedelta(minutes=90)>now):
                    raise ValueError("Invalid FPL final")
                clean[key]=[*key,start,score,bool(r["provisional_start_time"]) or r["event"] is None]
            if len(clean)!=380 or len(teams)!=20 or any(clean[h,a][3] is None for h,a,_,s,_ in data if s):
                raise ValueError("Incomplete FPL data")
            data=list(clean.values())
            store(path,json.dumps(data).encode())
            from players import collect
            try:
                collect(folder,year,info,fetch,notes)
            except (ValueError,TypeError,KeyError,OSError) as exc:
                notes.append(f"Loturi FPL · {exc}")
        except (ValueError,TypeError,KeyError,OSError) as exc:
            notes.append(f"FPL · actualizare respinsă ({exc})")
    finals=[]
    for h,a,start,score,provisional in data:
        key=h,a
        if not start or (provisional and score is None):
            if key in fixtures:
                fixtures[key]["issues"].append("amânat sau provizoriu")
            continue
        dt=datetime.fromisoformat(start).astimezone(UK)
        if score is not None:
            finals.append(dict(home=h,away=a,score=score,kickoff=start,url=FPL+"fixtures/"))
        elif key in fixtures:
            if dt!=fixtures[key]["dt"]:
                fixtures[key]["issues"].append("conflict")
                notes.append(f"{h} – {a} · ore diferite, exclus")
            else:
                fixtures[key]["sources"].append("FPL")
        elif key not in games and now<dt<now+timedelta(days=7) and now.timestamp()-path.stat().st_mtime<86400:
            fixtures[key]=dict(dt=dt,score=None,odds=[0]*3,sources=["FPL"],issues=[])
    if data:
        notes.append(f"FPL · {len(finals)} rezultate finale")
    return finals


def season(folder,year,now,refresh,extra,notes,strict=True):
    name=code(year)
    path=folder/(name+".csv")
    past=year<now.year-(now.month<7)
    def check_ref(data):
        ref=reference(data)
        if len(ref)!=380 or len({c for k in ref for c in k})!=20:
            raise ValueError("Incomplete OpenFootball season")
        if any(not (f"{year}-07-01"<=day<f"{year+1}-08-01") for day,_,_ in ref.values()):
            raise ValueError("Reference season mismatch")
        try:
            old=reference(refpath.read_bytes()) if refpath.exists() else {}
        except (ValueError,TypeError,KeyError):
            old={}
        if any(s is not None and (key not in ref or ref[key][2] is None) for key,(_,_,s) in old.items()):
            raise ValueError("Lost reference scores")
        return ref
    refpath=folder/(name+".open.json")
    ref=update(refpath,OPEN+f"{year}-{(year+1)%100:02}/en.1.json",check_ref,refresh,notes,False,past)
    def check(data):
        games=read(data,year,now,ref=ref,extra=extra,strict=strict)
        if path.exists() and data!=path.read_bytes():
            try:
                old=read(path.read_bytes(),year,now,ref=ref,extra=extra,strict=strict)
            except (ValueError,TypeError,KeyError):
                old={}
            if old.keys()-games.keys():
                raise ValueError("Missing previous results")
            for key,prior in old.items():
                if prior["score"]!=games[key]["score"] and len(games[key]["sources"])<2:
                    raise ValueError(f"Unconfirmed correction {key}")
        if any("conflict" in row["issues"] for row in games.values()) and path.exists() and path.read_bytes()!=data:
            raise ValueError("Disputed score, retaining previous file")
        if ref and games.keys()-ref.keys():
            raise ValueError("Unknown clubs")
        return games
    games=update(path,FD+f"mmz4281/{name}/E0.csv",check,refresh,notes,True,past)
    return games,ref


def reconcile(games,fixtures,ref,manual,year,now,notes):
    # Secondary sources never overwrite a contradictory result.
    extra=[]
    for key,(day,time,s) in ref.items():
        if s is not None and time:
            extra.append((key,instant(day,time),s,"OpenFootball",None))
    for item in manual:
        dt=datetime.fromisoformat(item["kickoff"])
        if dt.tzinfo is None:
            raise ValueError("Kickoff needs UTC offset")
        dt=dt.astimezone(UK)
        if dt.year-(dt.month<7)!=year or item.get("status","FT")!="FT":
            continue
        key=club(item["home"]),club(item["away"])
        host=urlparse(item["url"]).hostname
        if not host or not item["url"].startswith("https://") or not valid(item["score"]):
            raise ValueError("Invalid manual result")
        host=host.removeprefix("www.")
        if host in ("football-data.co.uk","github.com","raw.githubusercontent.com"):
            continue
        extra.append((key,dt,item["score"],host,item["url"]))
    clubs={t for pair in games for t in pair}
    for key,dt,s,host,url in extra:
        if dt+timedelta(minutes=90)>now or key[0]==key[1] or not set(key)<=clubs:
            notes.append(f"{key} · rezultat prematur sau echipe necunoscute")
            continue
        if key not in games:
            if key not in fixtures and key not in ref and host!="fantasy.premierleague.com":
                notes.append(f"{key} · program neconfirmat")
                continue
            if key in fixtures and fixtures[key]["dt"]!=dt:
                notes.append(f"{key} · oră diferită, rezultat nepreluat")
                continue
            games[key]=dict(dt=dt,score=s,odds=[0]*3,sources=[],issues=[],stats={},xg=None,provider=None)
        r=games[key]
        if s!=r["score"] or dt.date()!=r["dt"].date():
            r["issues"].append("conflict")
            r.setdefault("alternatives",[]).append([host,dt.isoformat(),s])
        elif host not in r["sources"]:
            r["sources"].append(host)
        if url:
            r.setdefault("links",[]).append(url)


def audit(folder,year,games,fixtures,notes,now):
    records=[]
    for (h,a),r in sorted(games.items(),key=lambda x:x[1]["dt"]):
        missing=[s for s in ("HT","S","ST","C","F","Y","R") if s not in r["stats"]]
        if r["xg"] is None:
            missing.append("xG")
        state=("Conflict" if "conflict" in r["issues"] else
               "Neverificat" if len(r["sources"])<2 else "Parțial" if missing else "Verificat")
        records.append(dict(r,home=h,away=a,dt=r["dt"].isoformat(),missing=missing,status=state))
    for (h,a),r in fixtures.items():
        if (h,a) not in games:
            records.append(dict(home=h,away=a,dt=r["dt"].isoformat(),status="Conflict" if "conflict" in r["issues"] else "Indisponibil",score=None,
                                sources=r["sources"],missing=["FT"]))
    counts=Counter(r["status"] for r in records)
    files={}
    for name in (code(year)+".csv",code(year)+".open.json","fixtures.csv","verified.json","espn.json","metrics.zip","details.json","shots-2024.csv","shots-2025.csv","xg-2024.csv","xg-2025.csv",f"fpl-{year}.json"):
        path=folder/name
        if path.exists():
            stamp=datetime.fromtimestamp(path.stat().st_mtime,timezone.utc)
            files[name]=stamp.isoformat()
            if name in (code(year)+".csv",code(year)+".open.json","fixtures.csv",f"fpl-{year}.json") and now-stamp>timedelta(hours=24) and year==now.year-(now.month<7):
                notes.append(name+" · copie mai veche de 24 h")
    data=dict(year=year,generated=datetime.now(timezone.utc).isoformat(),files=files,warnings=notes,counts=counts,records=records)
    store(folder/f"quality-{year}.json",json.dumps(data,ensure_ascii=False,indent=2).encode())
    return data


def espn(raw,day):
    entries=[]
    for event in json.loads(raw)["events"]:
        if event["status"]["type"]["name"]!="STATUS_FULL_TIME":
            continue
        dt=datetime.fromisoformat(event["date"]).astimezone(UK)
        sides={c["homeAway"]:c for c in event["competitions"][0]["competitors"]}
        if dt.date()!=day or set(sides)!={"home","away"}:
            raise ValueError("Invalid ESPN event")
        score=[int(sides[k]["score"]) for k in ("home","away")]
        if not valid(score):
            raise ValueError("Invalid ESPN score")
        entries.append(dict(kickoff=dt.isoformat(),score=score,status="FT",
            url="https://www.espn.com/soccer/match/_/gameId/"+str(int(event["id"])),
            **{k:club(v["team"]["displayName"]) for k,v in sides.items()}))
    return entries


def recent(folder,now,fixtures,refresh,notes):
    path=folder/"espn.json"
    saved=load(path,{})
    days={r["dt"].date() for r in fixtures.values() if timedelta(minutes=90)<=now-r["dt"]<=timedelta(days=7)}
    if refresh:
        for day in sorted(days):
            try:
                url="https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?dates="+day.strftime("%Y%m%d")
                with urlopen(url,timeout=10) as response:
                    entries=espn(response.read(4_000_000),day)
                for entry in entries:
                    saved[entry["url"]]=entry
            except (OSError,ValueError,TypeError,KeyError,IndexError) as exc:
                notes.append(f"ESPN {day} · {exc}")
        if saved and saved!=load(path,{}):
            store(path,json.dumps(saved).encode())
    return list(saved.values())


def prepare(folder,year,now,refresh,history=1,archives=False,strict=True,fpl=False):
    notes=[]
    extra=supplements(folder,archives and refresh,notes)
    seasons={}
    for y in range(year-history,year+1):
        games,ref=season(folder,y,now,refresh,extra,notes,strict)
        seasons[y]=games

    path=folder/"fixtures.csv"
    def schedule(raw):
        rows=read(raw,year,now,fixtures=True)
        if ref and rows.keys()-ref.keys():
            raise ValueError("Unknown fixtures")
        if any(key in games and r["dt"]>now for key,r in rows.items()):
            raise ValueError("Future fixture already played")
        if path.exists() and raw!=path.read_bytes():
            try:
                prior=read(path.read_bytes(),year,now,True)
            except (ValueError,TypeError,KeyError):
                prior={}
            if any(r["dt"]>now and k not in rows for k,r in prior.items()):
                raise ValueError("Lost future fixtures")
        return rows
    fixtures=update(path,FD+"fixtures.csv",schedule,refresh,notes,False)
    finals=personal(folder,year,now,refresh and fpl,notes,games,fixtures,ref)
    finals.extend(recent(folder,now,fixtures,refresh,notes))
    reconcile(games,fixtures,ref,finals+load(folder/"verified.json",[]),year,now,notes)
    if len({c for pair in games for c in pair})>20:
        raise ValueError("Too many clubs after reconciliation")
    if games:
        latest=max(r["dt"] for r in games.values())
        if now-latest>timedelta(days=7) and year==now.year-(now.month<7):
            notes.append("Atenție · ultimul rezultat are peste 7 zile.")
    if ref:
        last=max((day for day,_,s in ref.values() if s is not None),default="—")
        notes.append(f"OpenFootball · ultimul scor disponibil {last}")
    if not any(r["dt"]>now and not r['issues'] for r in fixtures.values()):
        notes.append("Nu există program viitor confirmat în fișier.")
    for key,r in games.items():
        if "conflict" in r["issues"]:
            notes.append(f"{key} · conflict de rezultat, exclus")
    from matchstats import enrich_games
    enrich_games(folder,seasons,year,refresh and archives,dict(warnings=notes))
    for y,prior in seasons.items():
        if y!=year:
            audit(folder,y,prior,{},[],now)
    from history_fpl import historic_players
    historic_players(folder,year,refresh and fpl,notes)
    from context_epl import context
    context(folder,year,now,fixtures,games,refresh and fpl,notes)
    if refresh:
        from scout import live
        live(folder,now,notes)
        from briefing import check
        check(folder,now,fixtures,notes)
    report=audit(folder,year,games,fixtures,notes,now)
    return seasons,fixtures,report


def pairs(games):
    return sorted((r["dt"],h,a,r["score"],r["odds"]) for (h,a),r in games.items() if not r["issues"])
