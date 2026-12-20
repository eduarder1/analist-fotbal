import unittest
from datetime import datetime,timezone,timedelta
from briefing import lineup,monthly
from public_log import update


class BriefingTests(unittest.TestCase):
    def test_confirmed(self):
        time=datetime.now(timezone.utc)
        teams=[dict(team=dict(displayName=t),formation="4-4-2",
                    roster=[dict(starter=True,athlete=dict(id=i,displayName=str(i))) for i in range(11)]) for t in ("Arsenal","Chelsea")]
        data=dict(header=dict(competitions=[dict(date=time.isoformat())]),rosters=teams)
        self.assertEqual(len(lineup(data,"Arsenal","Chelsea",time)),2)
        teams[0]["roster"].pop()
        self.assertFalse(lineup(data,"Arsenal","Chelsea",time))

    def test_frozen(self):
        now=datetime.now(timezone.utc)
        row=dict(dt=now+timedelta(days=1),score=None,odds=[],issues=[])
        games={("Arsenal","Chelsea"):row}
        entries=update({}, {},games,now)
        record=entries["Arsenal vs Chelsea"]
        self.assertEqual(record["created"],now.isoformat())
        update(entries,{},games,now+timedelta(minutes=10))
        self.assertEqual(record["created"],now.isoformat())
        row["score"]=[1,0]
        update(entries,games,{},now+timedelta(days=2))
        self.assertEqual(record["score"],[1,0])
        self.assertEqual(len(monthly(dict(a=dict(record,prob=record["probabilities"])))),1)
        self.assertFalse(update({}, {},games,now+timedelta(days=2)))


if __name__=="__main__":
    unittest.main()
