import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from quality import read, instant, pairs, reconcile, audit, update, espn, club, reference
from datetime import datetime, timezone
import json

NOW=datetime(2026,12,20,18,tzinfo=timezone.utc)
HEADER="Div,Date,Time,HomeTeam,AwayTeam,FTHG,FTAG,FTR,HS,AS,HST,AST,HxG,AxG\n"
ROW="E0,19/12/2026,15:00,Arsenal,Man Utd,2,1,H,8,7,5,4,0.7,1.3\n"
KEY=("Arsenal","Man United")


def load(row=ROW):
    return read((HEADER+row).encode(),2026,NOW)


class Quality(unittest.TestCase):
    def test_bad_rows(self):
        for row in [ROW+ROW,ROW.replace("Arsenal","Man United"),ROW.replace("2,1,H","2,1,A"),
                    ROW.replace("2,1,H","-2,1,A"),ROW.replace("0.7","nan"),ROW.replace("19/12","21/12")]:
            with self.subTest(row=row),self.assertRaises(ValueError):
                load(row)

    def test_quarantine(self):
        g=load(ROW.replace("5,4","9,4"))
        self.assertNotIn("ST",g[KEY]["stats"])
        self.assertEqual(len(pairs(g)),1)

    def test_conflict(self):
        g=load()
        entry=dict(home="Arsenal",away="Man Utd",score=[1,1],kickoff="2026-12-19T15:00:00Z",url="https://example.org/m")
        reconcile(g,{}, {},[dict(entry,status="LIVE")],2026,NOW,[])
        self.assertEqual(len(pairs(g)),1)
        reconcile(g,{}, {},[entry],2026,NOW,[])
        self.assertFalse(pairs(g))
        with TemporaryDirectory() as tmp:
            self.assertEqual(audit(Path(tmp),2026,g,{},[],NOW)["counts"]["Conflict"],1)

    def test_no_false_consensus(self):
        g=load()
        e=dict(home="Arsenal",away="Man Utd",score=[2,1],kickoff="2026-12-19T15:00:00Z",url="https://example.org/m")
        reconcile(g,{}, {},[e,e],2026,NOW,[])
        self.assertEqual(len(g[KEY]["sources"]),2)

    def test_zones(self):
        self.assertEqual(instant("2026-08-03","15:00").astimezone(timezone.utc).hour,14)
        self.assertEqual(instant("2026-12-03","15:00").astimezone(timezone.utc).hour,15)
        with self.assertRaises(ValueError):
            instant("2026-03-29","01:30")

    def test_optional_feed(self):
        self.assertEqual(espn(b'{"events":[{"status":{"type":{"name":"STATUS_SECOND_HALF"}}}]}',NOW.date()),[])
        self.assertEqual(club("Tottenham Hotspur FC"),"Tottenham")
        for value in ({"ft":[0,0]},[0,0],{}):
            m=dict(team1="Arsenal",team2="Man Utd",date="2026-12-19",score=value)
            self.assertEqual(reference(json.dumps(dict(matches=[m])))[KEY][2],[0,0] if value else None)

    def test_fallback(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"test.csv"
            p.write_bytes((HEADER+ROW).encode())
            before=p.read_bytes()
            with patch("quality.urlopen") as mock:
                mock.return_value.__enter__.return_value.read.return_value=b"<html>"
                notes=[]
                rows=update(p,"test",lambda raw:read(raw,2026,NOW),True,notes)
                self.assertEqual(rows[KEY]["score"],[2,1])
                self.assertTrue(notes)
                self.assertEqual(p.read_bytes(),before)


if __name__=="__main__":
    unittest.main()
