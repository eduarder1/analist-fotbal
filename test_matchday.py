from datetime import datetime, timedelta, timezone
import unittest
from matchday import build


class DayTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,20,23,tzinfo=timezone.utc)
        self.game=dict(match="A vs B",kickoff=(self.now+timedelta(hours=1)).isoformat(),
                       prob=[.6,.2,.2],dc=[.58,.22,.2],cal=[.57,.23,.2],odds=[2,3.5,4])
        self.audit=dict(files={f:self.now.isoformat() for f in ["2627.csv","fixtures.csv","fpl-2026.json"]},
                        counts={},year=2026,records=[dict(home="A",away="B",dt=self.game["kickoff"],
                        sources=["FPL","Football-Data"])])
        self.data=dict(next=[self.game],profiles={k:dict(games=[dict(pts=3,goals=2,against=1)]*6)
                      for k in "AB"},audit=self.audit)

    def test_local_day_and_form(self):
        r=build(self.data,self.now)
        self.assertEqual(r["date"],"2026-12-21")
        self.assertEqual(r["today"][0]["teams"][0]["scored"],10)
        self.assertEqual(r["pick"]["outcome"],"1")

    def test_started_and_preview(self):
        self.assertEqual(build(self.data,self.now+timedelta(hours=1))["today"],[])
        r=build(self.data,self.now-timedelta(days=2))
        self.assertIsNone(r["pick"])
        self.assertEqual(r["preview"][0]["days"],2)

    def test_missing_or_uncertain(self):
        for odds in ([2,3,0],[],[1.6,3,4]):
            self.game["odds"]=odds
            self.assertIsNone(build(self.data,self.now)["pick"])
        self.game["odds"]=[2,3.5,4]
        self.audit["records"][0]["sources"]=["FPL"]
        self.assertIsNone(build(self.data,self.now)["pick"])

    def test_three_prices_and_timing(self):
        item=build(self.data,self.now)["today"][0]
        self.assertEqual(datetime.fromisoformat(item["alert"]),self.now+timedelta(minutes=15))
        rows=item["threeWay"]["rows"]
        self.assertEqual([x["outcome"] for x in rows],["1","X","2"])
        self.assertAlmostEqual(sum(1/x["fair"] for x in rows),1.)
        self.assertEqual([x["market"] for x in rows],self.game["odds"])

    def test_expired_price_and_partial_market(self):
        self.game["odds"][1]=0
        r=build(self.data,self.now)["today"][0]["threeWay"]["rows"]
        self.assertEqual([x["market"] for x in r],[2,None,4])
        r=build(self.data,self.now+timedelta(minutes=16))["today"][0]["threeWay"]["rows"]
        self.assertTrue(all(x["market"] is None and x["fair"]>1 for x in r))

    def test_simultaneous_and_invalid(self):
        self.data["next"].append(dict(self.game,match="C vs D",cal=[0,0,1]))
        r=build(self.data,self.now)["today"]
        self.assertEqual(len(r),2)
        self.assertEqual(r[0]["alert"],r[1]["alert"])
        self.assertIsNone(r[1]["threeWay"])

    def test_stale(self):
        self.audit["files"]["fixtures.csv"]=(self.now-timedelta(hours=7)).isoformat()
        self.assertIsNone(build(self.data,self.now)["pick"])
