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
    seasons={}
    for source in sorted(folder.glob("quality-????.json"),reverse=True):
        season=int(source.stem[-4:])
        if not year-10<=season<=year:
            continue
        records=json.loads(source.read_bytes())["records"]
        seasons[str(season)]=[dict(h=r["home"],a=r["away"],ref=r.get("referee",""),
                              stats=r["stats"],date=r["dt"][:10]) for r in records
                              if r["score"] is not None and r["status"]!="Conflict"]
    from players import display
    from quality import load
    data = dict(context=load(folder/f'context-{year}.json',{}).get('matches',{}),players=display(folder,year),seasons=seasons,year=year,stamp=now.astimezone(ZoneInfo("Europe/Bucharest")).strftime("%d.%m.%Y · %H:%M"),
        audit=audit,profiles=profiles,rows=rows,next=upcoming,book=book,stats=stats,
        evaluation=json.loads(benchmark.read_bytes()) if benchmark.exists() else {})
    (folder/"profiles.json").write_text(json.dumps(profiles,indent=2),encoding="utf8")
    from history_fpl import windows,combine
    from review import review
    data["review"]=review(rows,book)
    data["windows"]=windows(folder,year,data["players"].get("people",[]))
    data["combined"]={}
    for n in (2,3):
        keys=[str(year-i) for i in range(n)]
        if all(data["windows"].get(k) for k in keys):
            data["combined"][str(n)]=combine({k:data["windows"][k] for k in keys})
    from briefing import build
    data['briefing']=build(folder,now,year,data)
    from performance import compare, journal
    data["performance"]={"Sezon curent":compare(rows),**load(folder/f"baseline-{year}.json",{})}
    data["frozen"]=journal(book)
    from matchday import publish
    publish(folder,data,now)
    from scout import integrate
    integrate(folder,year,data)
    page = Path(__file__).with_name("pitch.html").read_text(encoding="utf8")
    (folder/"Analist-fotbal.html").write_text(page.replace("__DATA__",json.dumps(data).replace("<",r"\u003c")),encoding="utf8")

