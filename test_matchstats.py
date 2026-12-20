import json
import unittest
from datetime import datetime
from matchstats import espn_details,shot_index


class StatsTests(unittest.TestCase):
    def test_validate_events(self):
        time="2026-09-12T12:00:00Z"
        rows=[dict(homeAway=k,team=dict(displayName=t,id=str(i)),score=str(i),
                   statistics=[dict(name="possessionPct",displayValue="50")])
              for i,(k,t) in enumerate([("home","Arsenal"),("away","Chelsea")])]
        game=dict(date=time,status=dict(type=dict(name="STATUS_FULL_TIME")),competitors=rows)
        raw=json.dumps(dict(header=dict(competitions=[game]),boxscore=dict(teams=rows),
            keyEvents=[dict(scoringPlay=True,team=dict(id="1"),period=dict(number=2),clock=dict(value=4510))]))
        args=raw,"Arsenal","Chelsea",datetime.fromisoformat(time)
        self.assertEqual(espn_details(*args,[0,1]),{"HT":[0,0],"Late":[0,1],"Poss":[50.,50.]})
        with self.assertRaises(ValueError):
            espn_details(*args,[1,0])

    def test_incomplete_archive(self):
        with self.assertRaises(ValueError):
            shot_index(b"fixture_id,season",2025)


if __name__=="__main__":
    unittest.main()
