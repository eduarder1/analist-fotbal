import unittest
from performance import compare, journal, normalized, outlook


class PerformanceTests(unittest.TestCase):
    def test_market(self):
        self.assertIsNone(normalized([2,0,4]))
        self.assertEqual(normalized([2,4,4]),[.5,.25,.25])
        self.assertAlmostEqual(sum(normalized([1.5,4,5])),1)

    def test_reverse_sides(self):
        p=[.41,.23,.36]
        o=outlook(dict(match="A vs B",cal=p,dc=p,prob=[.3,.3,.4]))
        self.assertEqual(o["label"],"A")
        self.assertAlmostEqual(o["gap"],.05)
        self.assertEqual(o["teams"][1]["lose"],.41)
        self.assertFalse(o["agreement"])

    def test_common_matches(self):
        p=[.5,.25,.25]
        row=dict(score=[2,1],cal=p,dc=p,prob=p)
        result=compare([row,dict(row,marketOdds=[4,4,2]),dict(row,marketOdds=[2,4,4])])
        self.assertEqual(result["paired"],[1,1,1,1])
        self.assertEqual(result["splits"]["different"],[1,1,0])
        self.assertEqual(sum(b[1] for b in result["bins"]),6)

    def test_journal(self):
        early="2026-09-10T12:00:00+00:00"
        kickoff="2026-09-10T13:00:00+00:00"
        row=dict(created=early,kickoff=kickoff,quotes=[[early,[2,4,4]],[kickoff,[3,3,3]]])
        entries=journal({"valid":row,"late":dict(row,created=kickoff),"moved":dict(row,rescheduled=True)})
        self.assertEqual(len(entries),1)
        self.assertEqual(len(entries[0]["quotes"]),1)
