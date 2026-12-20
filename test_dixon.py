import unittest
from dixon import distribution,simulate,Dixon
from models import poisson


class DixonTests(unittest.TestCase):
    def test_grid(self):
        for x,y in [(.2,.2),(1.6,1.2),(4.5,4.5)]:
            p=distribution(x,y,-.08)
            self.assertAlmostEqual(sum(p),1)
            self.assertTrue(min(p)>=0)
            q=distribution(x,y,0)
            self.assertEqual([k for k in range(441) if abs(p[k]-q[k])>1e-12],[0,1,21,22])
            self.assertGreater(p[0],q[0])
            self.assertGreater(p[22],q[22])

    def test_mc(self):
        m=Dixon().predict("H","A")
        trial=simulate(m["params"],"test")
        self.assertAlmostEqual(sum(trial["prob"]),1)
        self.assertLess(max(abs(v-w) for v,w in zip(trial["prob"],m["dc"])),.01)

    def test_training(self):
        model=Dixon()
        before=model.predict("H","A")
        model.update("H","A",[3,0],None,before)
        after=model.predict("H","A")
        self.assertGreater(after["dc"][0],before["dc"][0])
        self.assertAlmostEqual(sum(after["cal"]),1)
        self.assertGreater(after["advantage"],before["advantage"])


if __name__=="__main__":
    unittest.main()
