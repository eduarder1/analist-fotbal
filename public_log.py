"""Standalone public forecasts. No reads from the private data directory."""
import argparse
import json
from datetime import datetime,timezone
from itertools import groupby
from pathlib import Path
from urllib.request import urlopen
from dixon import Dixon
from quality import FD,code,read,pairs


def update(entries,games,fixtures,now):
    model=Dixon()
    for _,day in groupby(pairs(games),key=lambda r:r[0].date()):
        batch=[(h,a,s,model.predict(h,a)) for dt,h,a,s,_ in day if (now-dt).total_seconds()>=10800]
        for h,a,s,p in batch:
            model.update(h,a,s,None,p)
    for (h,a),r in games.items():
        key=h+" vs "+a
        if key in entries and entries[key]["kickoff"]==r["dt"].isoformat() and (now-r["dt"]).total_seconds()>=10800:
            entries[key].setdefault("score",r["score"])
    for dt,h,a,_,_ in pairs(fixtures):
        if (h,a) in games or dt<=now:
            continue
        key=h+" vs "+a
        if key in entries:
            if dt.isoformat()!=entries[key]["kickoff"]:
                entries[key]["changed"]=True
            continue
        entries[key]=dict(created=now.isoformat(),kickoff=dt.isoformat(),
                          probabilities=model.predict(h,a)["cal"])
    return entries


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--season",type=int,default=2026)
    args=parser.parse_args()
    year=args.season
    def download(name):
        with urlopen(FD+name,timeout=20) as response:
            return response.read(5000000)
    raw=download(f"mmz4281/{code(year)}/E0.csv")
    schedule=download("fixtures.csv")
    now=datetime.now(timezone.utc)
    games=read(raw,year,now)
    fixtures=read(schedule,year,now,fixtures=True)
    file=Path(f"public-{year}.json")
    entries=json.loads(file.read_bytes()) if file.exists() else {}
    update(entries,games,fixtures,now)
    file.write_text(json.dumps(entries,indent=2,sort_keys=True)+"\n",encoding="utf8")
    lines=[f"# Premier League · {year}/{year+1}","",
        "Public experiment using Dixon–Coles with season scores only. The local dashboard uses additional inputs. Times are UTC. Git history records publication. Exclude rescheduled matches and any entry first published after kickoff.",
        "", "Data source [Football-Data](https://www.football-data.co.uk/).","","| Match | First estimate | Kickoff | Home | Draw | Away | Result |","|---|---|---|---:|---:|---:|---|"]
    for key,r in sorted(entries.items(),key=lambda x:x[1]["kickoff"]):
        def stamp(field):
            return datetime.fromisoformat(r[field]).astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M")
        score="Rescheduled" if r.get("changed") else "–".join(map(str,r.get("score",[]))) or "Pending"
        lines.append("| "+" | ".join([key,stamp("created"),stamp("kickoff"),*[f"{v:.1%}" for v in r["probabilities"]],score])+" |")
    Path("PREDICTIONS.md").write_text("\n".join(lines)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
