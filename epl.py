"""Offline-first Premier League paper simulation."""
import argparse
from itertools import groupby
from dixon import Dixon, simulate
from models import Adaptive, poisson, Form, metrics, blend
from quality import prepare, pairs, code
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

LABELS = "1X2"
LONDON = ZoneInfo("Europe/London")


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


def run(folder, year, refresh=False, now=None, prepared=None):
    folder.mkdir(parents=True, exist_ok=True)
    now = now or datetime.now(timezone.utc)
    if prepared is None:
        prepared = prepare(folder,year,now,refresh)
    archive, upcoming_rows, audit = prepared
    seasons = [code(year-1),code(year)]
    prev,current,fixtures = pairs(archive[year-1]),pairs(archive[year]),pairs(upcoming_rows)
    known = set(archive[year])
    sources = {link for r in archive[year].values() for link in r.get("links",[])}
    for item in audit['records']:
        if item['score'] is not None:
            archive[year][item['home'],item['away']]['status']=item['status']
    ratings = defaultdict(lambda: 1500.)
    table = defaultdict(lambda: [0,0,0,0,""])
    history = []
    ledger = folder/(seasons[1]+".json")
    book = json.loads(ledger.read_text(encoding="utf8")) if ledger.exists() else {}
    for (home,away),row in archive[year].items():
        entry=book.get(home+" vs "+away)
        if entry and (row["issues"] or entry["kickoff"]!=row["dt"].isoformat()):
            entry.pop("score",None)
            entry["rescheduled"]=True
    form = Form()
    model = Adaptive()
    quality = {(r["dt"],h,a):r["xg"] for y in (year-1,year) for (h,a),r in archive[y].items()}
    dc = Dixon()
    for day,group in groupby(prev+current,key=lambda row:row[0].date()):
        pending=[]
        for dt,h,a,s,o in group:
            if dt>=now:
                continue
            p=forecast(ratings,h,a)
            rates=form.rates(h,a)
            goals=poisson(*rates)
            prediction=model.predict(p,goals,rates)
            xg=quality.get((dt,h,a))
            estimate=dc.predict(h,a)
            pending.append((h,a,s,p,xg,estimate,model.features,model.last))
            if (h,a) not in archive[year] or archive[year][h,a]['dt']!=dt:
                continue
            history.append(dict(ticket(prediction,o),marketOdds=o,kickoff=dt.isoformat(),**estimate,status=archive[year][h,a]['status'],mix=blend(p,goals),rates=rates,elo=p,poisson=goals,xg=xg,score=s,date=dt.date().isoformat(),home=h,away=a))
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
        for h,a,s,p,xg,estimate,features,last_probs in pending:
            model.features,model.last=features,last_probs
            model.observe(outcome(s))
            form.update(h,a,s,xg)
            learn(ratings,h,a,s,p)
            dc.update(h,a,s,xg,estimate)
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
        estimate=dc.predict(h,a)
        mc=simulate(estimate["params"],key+dt.isoformat())
        upcoming.append(dict(match=key,odds=o,kickoff=dt.isoformat(),**estimate,mc=mc,rates=rates,time=dt.astimezone(ZoneInfo("Europe/Bucharest")).strftime("%d.%m %H:%M"),prob=p))
        r = book.setdefault(key,dict(ticket(p,o),model="Analist fotbal 3.0",experimental=estimate,kickoff=dt.isoformat(),created=now.isoformat(),quotes=[]))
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
        render(folder,year,now,history,table,upcoming,book,stats,audit)
    lines += ["","## Calitatea datelor","", " · ".join(f"{k} {v}" for k,v in audit["counts"].items()),"",
              *audit["warnings"],"", "Ultima salvare locală (UTC)", "",
              *[f"- {k} · {v[:16]}" for k,v in audit["files"].items()],"",
              "| Meci | Stare | Surse | Lipsuri |","|---|---|---|---|",
              *[f"| {r['home']} – {r['away']} | {r['status']} | {', '.join(r['sources'])} | {', '.join(r['missing']) or '—'} |" for r in audit["records"]],"",
              "Date xG istorice opționale · Understat prin Kaggle și xGTables."]
    report = "\n".join(lines)
    save(folder/"raport.md",report.encode())
    return report


def benchmark(folder,year,archive):
    import tempfile
    from quality import audit
    results = {}
    all_rows = []
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        for y in range(year-10,year):
            report=audit(temp,y,archive[y],{},[],datetime.now(timezone.utc))
            if report["counts"]["Conflict"] or len(archive[y])!=380:
                raise ValueError(f"Unresolved conflicts or incomplete season {y}")
            run(temp,y,prepared=(archive,{},report))
            rows=json.loads((temp/"backtest.json").read_bytes())
            if len(rows)!=380:
                raise ValueError(f"Missing matches {y}")
            all_rows.extend(rows)
            results[str(y)]=metrics(rows)
    from performance import compare
    baseline={"Ultimele două sezoane":compare(all_rows[-760:]),"Zece sezoane":compare(all_rows)}
    from daily_three import replay
    for label,subset in zip(baseline,[all_rows[-760:],all_rows]):
        baseline[label]["daily"]=replay(subset)
    save(folder/f"baseline-{year}.json",json.dumps(baseline,indent=2).encode())
    results["total"]=metrics(all_rows)
    results["Ultimele 2 sezoane"]=metrics(all_rows[-760:])
    save(folder/f"evaluation-{year}.json",json.dumps(results,indent=2).encode())


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--data",type=Path,default=Path("data"))
    cli.add_argument("--season",type=int,default=2026)
    cli.add_argument("--refresh",action="store_true")
    cli.add_argument("--benchmark",action="store_true")
    cli.add_argument("--historical-xg",action="store_true",help="Non-commercial local use only, see SOURCES.md")
    cli.add_argument('--fpl',action='store_true')
    args = cli.parse_args()
    from vault import transaction
    with transaction(args.data) as stage:
        now=datetime.now(timezone.utc)
        prepared=prepare(stage,args.season,now,args.refresh,11 if args.benchmark else 1,args.historical_xg,fpl=args.fpl)
        if args.benchmark:
            benchmark(stage,args.season,prepared[0])
        report=run(stage,args.season,prepared=prepared)
    print(report)
