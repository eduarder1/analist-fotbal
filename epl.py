"""Offline-first Premier League paper simulation."""
import argparse
from models import Adaptive, poisson, Form, metrics, blend, xg_map
import csv
import io
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen
from zoneinfo import ZoneInfo

LABELS = "1X2"
LONDON = ZoneInfo("Europe/London")


def parse(raw, fixtures=False):
    rows = []
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig", errors="replace"))):
        if r.get("Div") != "E0":
            continue
        dt = datetime.strptime(r["Date"]+" "+r["Time"], "%d/%m/%Y %H:%M").replace(tzinfo=LONDON)
        odds = [float(r.get("Avg"+side) or 0) for side in "HDA"]
        score = None if fixtures else [int(r["FTHG"]), int(r["FTAG"])]
        rows.append((dt, r["HomeTeam"], r["AwayTeam"], score, odds))
    if not rows and not fixtures:
        raise ValueError("No E0 results")
    return sorted(rows)


def forecast(ratings, home, away):
    # Elo with 55 points for home advantage and a separate draw weight.
    ratio = 10 ** ((ratings[home]-ratings[away]+55)/400)
    weights = [ratio, .66 * ratio**.5, 1]
    return [w/sum(weights) for w in weights]


def outcome(score):
    h, a = score
    return 0 if h > a else 1 if h == a else 2


def learn(ratings, home, away, score, p):
    delta = 24 * (1-outcome(score)/2-p[0]-p[1]/2)
    ratings[home] += delta
    ratings[away] -= delta


def ticket(p, odds):
    i = p.index(max(p))
    return dict(prob=p, pick=LABELS[i], odds=odds[i] if 1 < odds[i] < 1000 else None)


def summary(records):
    done = [r for r in records if r.get("score") is not None]
    paid = [r for r in done if r["odds"]]
    def hit(r):
        return r["pick"] == LABELS[outcome(r["score"])]
    net = sum(r["odds"]*hit(r)-1 for r in paid)
    roi = f"{net/len(paid):+.1%}" if paid else "—"
    return (f"{sum(map(hit,done))}/{len(done)} corecte · {len(paid)} simulate · "
            f"{net:+.2f} unități · ROI {roi} · {len(records)-len(done)} în așteptare")


def save(path, content):
    tmp = path.with_suffix(path.suffix+".tmp")
    tmp.write_bytes(content)
    tmp.replace(path)


def run(folder, year, refresh=False, now=None):
    folder.mkdir(parents=True, exist_ok=True)
    seasons = [f"{y%100:02}{(y+1)%100:02}" for y in (year-1,year)]
    sets = []
    for name in seasons+["fixtures"]:
        path = folder/(name+".csv")
        fixture = name == "fixtures"
        url = "https://www.football-data.co.uk/"+("fixtures.csv" if fixture else f"mmz4281/{name}/E0.csv")
        if refresh:
            with urlopen(url, timeout=25) as response:
                raw = response.read()
            if b"HomeTeam,AwayTeam" not in raw:
                raise ValueError("Invalid CSV from "+url)
        else:
            raw = path.read_bytes()
        sets.append(parse(raw, fixture))
        if refresh:
            save(path, raw)
    now = now or datetime.now(timezone.utc)
    prev, current, fixtures = sets
    verified = folder/"verified.json"
    known = {(h,a) for _,h,a,_,_ in current}
    sources = set()
    if verified.exists():
        for item in json.loads(verified.read_text(encoding="utf-8-sig")):
            dt = datetime.fromisoformat(item["kickoff"]).astimezone(LONDON)
            pair = item["home"], item["away"]
            if dt >= now or dt.year-(dt.month<7)!=year or pair in known:
                continue
            score = item["score"]
            if len(score)!=2 or not all(type(g) is int and g>=0 for g in score):
                raise ValueError("Invalid final score")
            current.append((dt,*pair,score,[0]*3))
            sources.add(item["url"])
            known.add(pair)
        current.sort()
    ratings = defaultdict(lambda: 1500.)
    table = defaultdict(lambda: [0,0,0,0,""])
    history = []
    ledger = folder/(seasons[1]+".json")
    book = json.loads(ledger.read_text(encoding="utf8")) if ledger.exists() else {}
    form = Form()
    model = Adaptive()
    quality = xg_map([folder/(name+".csv") for name in seasons])
    for dt,h,a,s,o in prev+current:
        if dt >= now:
            continue
        p = forecast(ratings,h,a)
        rates = form.rates(h,a)
        goals = poisson(*rates)
        prediction = model.predict(p,goals,rates)
        model.observe(outcome(s))
        xg = quality.get((dt.strftime("%d/%m/%Y"),h,a))
        form.update(h,a,s,xg)
        learn(ratings,h,a,s,p)
        if dt.year-(dt.month < 7) != year:
            continue
        history.append(dict(ticket(prediction,o),mix=blend(p,goals),rates=rates,elo=p,poisson=goals,xg=xg,score=s,date=dt.date().isoformat(),home=h,away=a))
        key = h+" vs "+a
        if key in book and book[key]["kickoff"] == dt.isoformat():
            book[key]["score"] = s
        for team,g,c in [(h,*s),(a,*s[::-1])]:
            t = table[team]
            t[0] += 3 if g>c else int(g==c)
            t[1] += g-c
            t[2] += g
            t[3] += 1
            t[4] = (t[4]+("V" if g>c else "E" if g==c else "Î"))[-5:]
    last = history[-1]["date"] if history else "—"
    lines = [f"# Analist fotbal · Premier League · {year}/{year+1}", "",
             f"Raport {now:%Y-%m-%d %H:%M %Z} · Ultimul rezultat inclus {last}",
             "", "## Simulare virtuală", "",
             "Test retrospectiv · "+summary(history), "",
             "Predicții salvate înainte de start · "+summary(list(book.values())), "",
             "O unitate virtuală pe meci cu cotă disponibilă. Cote medii Football-Data.co.uk, fără legătură cu un cont.",
             "", "## Meciuri viitoare · ora României", "",
             "| Start | Meci | 1 | X | 2 | Cote medii 1/X/2 |","|---|---|---:|---:|---:|---|"]
    upcoming = []
    for dt,h,a,_,o in fixtures:
        if dt <= now or dt.year-(dt.month<7)!=year or (h,a) in known:
            continue

        key = h+" vs "+a
        p = forecast(ratings,h,a)
        rates = form.rates(h,a)
        p = model.predict(p,poisson(*rates),rates)
        upcoming.append(dict(match=key,rates=rates,time=dt.astimezone(ZoneInfo("Europe/Bucharest")).strftime("%d.%m %H:%M"),prob=p))
        r = book.setdefault(key,dict(ticket(p,o),model="Analist fotbal 1.0",kickoff=dt.isoformat(),created=now.isoformat(),quotes=[]))
        if r["kickoff"] != dt.isoformat():
            r["rescheduled"] = True
        elif not r["quotes"] or r["quotes"][-1][1]!=o:
            r["quotes"].append([now.isoformat(),o])
        probs = " | ".join(f"{n:.1%}" for n in p)
        quotes = " / ".join(str(x or "—") for x in o)
        local = dt.astimezone(ZoneInfo("Europe/Bucharest"))
        lines.append(f"| {local:%d.%m %H:%M} | {key} | {probs} | {quotes} |")
    lines[8] = "Predicții salvate înainte de start · "+summary(list(book.values()))
    if not upcoming:
        lines.append("\nSursa nu conține alte meciuri viitoare pentru acest sezon.")
    lines += ["", "## Clasament calculat din rezultate", "",
              "| Echipa | M | Pct | Goluri | Ultimele 5 |","|---|---:|---:|---|---|"]
    for team in sorted(table,key=lambda k:table[k][:3],reverse=True):
        pts,gd,g,n,form = table[team]
        lines.append(f"| {team} | {n} | {pts} | {g}–{g-gd} | {form} |")
    lines += ["","## Jurnal virtual · prima estimare", ""]
    for k,r in book.items():
        state = "reprogramat, verifică ora" if r.get("rescheduled") else "în așteptare"
        if "score" in r:
            state = "–".join(map(str,r["score"]))
        lines.append(f"- {k} · {r['pick']} · cotă {r['odds'] or '—'} · {state}")
    lines += ["", "## Rezultate suplimentare", *sorted(sources)]
    for path,obj in [(ledger,book),(folder/"backtest.json",history)]:
        save(path,json.dumps(obj,indent=2).encode())
    from dashboard import render
    stats = metrics(history)
    lines += ["","## Analist fotbal · evaluare retrospectivă",""]
    for name,m in stats.items():
        lines.append(f"- {name} · precizie {m['accuracy']:.1%} · Brier {m['brier']:.4f} · egaluri estimate {m['expected']:.1f} din {m['actual']} observate")
    if history:
        render(folder,year,now,history,table,upcoming,book,stats)
    report = "\n".join(lines)
    save(folder/"raport.md",report.encode())
    return report


def benchmark(folder,year,refresh):
    import tempfile
    import shutil
    results = {}
    all_rows = []
    folder.mkdir(exist_ok=True,parents=True)
    for y in range(year-6,year):
        code = f"{y%100:02}{(y+1)%100:02}"
        target = folder/(code+".csv")
        if refresh and not target.exists():
            with urlopen(f"https://www.football-data.co.uk/mmz4281/{code}/E0.csv",timeout=30) as resp:
                data = resp.read()
            if len(parse(data))!=380:
                raise ValueError(code)
            save(target,data)
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        (temp/"fixtures.csv").write_text("Div,HomeTeam,AwayTeam")
        for path in folder.glob("????.csv"):
            shutil.copy(path,temp/path.name)
        for y in range(year-5,year):
            run(temp,y)
            rows = json.loads((temp/"backtest.json").read_bytes())
            assert len(rows)==380
            all_rows.extend(rows)
            results[str(y)] = metrics(rows)
    results["total"] = metrics(all_rows)
    save(folder/f"evaluation-{year}.json",json.dumps(results,indent=2).encode())
    print(results["total"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--data",type=Path,default=Path("data"))
    cli.add_argument("--season",type=int,default=2026)
    cli.add_argument("--refresh",action="store_true")
    cli.add_argument("--benchmark",action="store_true")
    args = cli.parse_args()
    if args.benchmark:
        benchmark(args.data,args.season,args.refresh)
    print(run(args.data,args.season,args.refresh))




