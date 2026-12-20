import json
from pathlib import Path
from statistics import mean
from zoneinfo import ZoneInfo


def render(folder,year,now,rows,table,upcoming,book,stats,audit):
    profiles = {}
    for club in sorted(table,key=lambda k:table[k][:3],reverse=True):
        games = []
        for r in rows:
            if club not in (r["home"],r["away"]):
                continue
            i = int(club==r["away"])
            g,c = r["score"][::1-2*i]
            games.append(dict(date=r["date"],venue="D" if i else "A",opponent=r["home" if i else "away"],
                goals=g,against=c,pts=3 if g>c else int(g==c),xg=r["xg"][::1-2*i] if r["xg"] else None))
        profiles[club] = dict(table=table[club],games=games)
    benchmark = folder/f"evaluation-{year}.json"
    data = dict(year=year,stamp=now.astimezone(ZoneInfo("Europe/Bucharest")).strftime("%d.%m.%Y · %H:%M"),
        audit=audit,profiles=profiles,rows=rows,next=upcoming,book=book,stats=stats,
        evaluation=json.loads(benchmark.read_bytes()) if benchmark.exists() else {})
    (folder/"profiles.json").write_text(json.dumps(profiles,indent=2),encoding="utf8")
    page = Path(__file__).with_name("pitch.html").read_text(encoding="utf8")
    (folder/"Analist-fotbal.html").write_text(page.replace("__DATA__",json.dumps(data).replace("<",r"\u003c")),encoding="utf8")

