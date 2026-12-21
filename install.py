"""Install the local skills without replacing existing skills."""
from pathlib import Path
import shutil

base = Path(__file__).resolve().parent
root = Path.home()/".agents"/"skills"
for name,source in [("analist-fotbal","SKILL.md"),("loturi-premier-league","loturi.md"),("tactica-premier-league","tactica.md"),("forma-fotbal","forma.md"),("evaluare-cote-fotbal","cote.md")]:
    target = root/name
    target.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(base/source,target/"SKILL.md")
    if name=="analist-fotbal":
        for file in ("daily_three.py","performance.py","matchday.py","forma.md","cote.md","research.py","scout.py","briefing.py","review.py","history_fpl.py","context_epl.py","players.py","matchstats.py","dixon.py","vault.py","quality.py","SOURCES.md","epl.py","models.py","dashboard.py","pitch.html"):
            shutil.copyfile(base/file,target/file)
    print(target)
