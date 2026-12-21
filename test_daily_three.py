from unittest import TestCase
from daily_three import shortlist, replay


class DailyTest(TestCase):
    def game(self, name):
        return dict(match=name,kickoff="2026-03-10T18:00:00+00:00",params=[1.6,1.1,-.05],cal=[.51,.29,.2])

    def test_spread(self):
        games=[self.game(x) for x in ["A vs B","C vs D","E vs F","G vs H"]]
        self.assertEqual(len({s["match"] for s in shortlist(games)}),3)
        self.assertEqual(len({s["match"] for s in shortlist(games[:2])}),2)

    def test_single(self):
        game=self.game("A vs B")
        result=shortlist([game,game])
        self.assertEqual({s["kind"] for s in result},{"total","both","1X2"})
        self.assertEqual(len(result),3)
        self.assertEqual(shortlist([]),[])
        for s in result:
            self.assertAlmostEqual(s["probability"]*s["fair"],1)

    def test_replay(self):
        g=self.game("A vs B")
        stats=replay([dict(g,home="A",away="B",score=[2,1])])
        self.assertEqual(stats["full"],1)
        self.assertEqual(stats["stats"]["all"]["n"],3)
        self.assertEqual(stats["stats"]["1X2"]["hits"],1)
