import unittest
from datetime import datetime
from context_epl import forecast
from history_fpl import combine
from review import prospective


class InsightTests(unittest.TestCase):
    def test_scoped_minutes(self):
        def player(n):
            return dict(code=209244,minutes=n,starts=5,goals=0,assists=0,xg=1,xa=2,extra={})
        for i,total in enumerate([494,2572,4343],1):
            seasons={y:[player(n)] for y,n in list(zip([2026,2025,2024],[494,2078,1771]))[:i]}
            self.assertEqual(combine(seasons)[0]["minutes"],total)

    def test_forecast(self):
        data=dict(hourly=dict(time=["2026-12-20T14:00"],temperature_2m=[4],precipitation=[0],wind_speed_10m=[10]))
        self.assertEqual(forecast(data,datetime.fromisoformat("2026-12-20T16:30+02:00")),[4,0,10])

    def test_prospective(self):
        entry=dict(kickoff="2026-12-20T14:00Z",created="2026-12-20T12:00Z",score=[1,0],
                   prob=[.5,.3,.2],pick="1",experimental=dict(cal=[.6,.2,.2]))
        data=prospective(dict(a=entry,b=dict(entry,rescheduled=True),c=dict(entry,created=entry["kickoff"])))
        self.assertEqual(data["all"]["n"],1)
        self.assertFalse(data["passed"])
        self.assertTrue(prospective({str(n):entry for n in range(100)})["passed"])


if __name__=="__main__":
    unittest.main()
