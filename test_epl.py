import sys
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone
from models import poisson, Form
import epl

with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    header = "Div,Date,Time,HomeTeam,AwayTeam,FTHG,FTAG,AvgH,AvgD,AvgA\n"
    for year in (25,26):
        (folder/f"{year}{year+1}.csv").write_text(header+f"E0,01/09/20{year},15:00,A,B,1,1,2,3,4\n")
    fixture = "E0,01/12/2026,15:00,B,A,,,2,3,4\n"
    (folder/"fixtures.csv").write_text(header+fixture)
    def run(day):
        now=datetime(2026,12,day,14,tzinfo=timezone.utc)
        return epl.run(folder,2026,now=now,prepared=epl.prepare(folder,2026,now,False,strict=False))
    assert "1 în așteptare" in run(1)
    ledger = folder/"2627.json"
    frozen = ledger.read_bytes()
    run(1)
    assert frozen == ledger.read_bytes()
    assert abs(sum(json.loads(frozen)["B vs A"]["prob"])-1)<1e-9
    with (folder/"2627.csv").open("a") as out:
        out.write(fixture.replace("A,,,","A,2,1,"))
    assert "1 în așteptare" not in run(2)
    assert json.loads(ledger.read_bytes())["B vs A"]["score"] == [2,1]
    assert epl.outcome([0,0]) == 1
    print("OK")

assert poisson(.4,.4)[1] > .5
assert abs(sum(poisson(2.2,1.3))-1)<1e-10
assert poisson(2,1)[0] > poisson(2,1)[2]
assert epl.ticket([.3,.4,.3],[0,0,0])["odds"] is None
assert epl.summary([]).startswith("0/0")
assert "Analist-fotbal.html" in Path("dashboard.py").read_text(encoding="utf8")
print("Models OK")
