import json
import sqlite3
import unittest
from unittest.mock import patch

import radiatory as r


class Radiators(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.addCleanup(self.c.close)
        self.c.execute("CREATE TABLE state(k TEXT PRIMARY KEY, v TEXT)")

    def test_risk(self):
        self.assertEqual(r.frost(-7,-3,99),"high")
        self.assertEqual(r.frost(1,3,99),"low")
        self.assertEqual(r.frost(-7,-3,None),"missing")
        self.assertEqual(r.frost(-7,-3,0),"missing")

    def test_outlook_only_during_heating(self):
        data = {t:dict(hz=40,ice=0,tank=0,out=1,coil=2-t/420) for t in range(0,901,60)}
        self.assertEqual(r.outlook(data,900,99),"high")
        data[480]["ice"]=1
        self.assertEqual(r.outlook(data,900,99),"missing")
        self.assertEqual(r.outlook(data,1200,99),"missing")

    def test_restarts(self):
        rows = {m*60:dict(hz=40,ice=0,tank=0) for m in range(60)}
        for m in (5,6,7,20,21,35,48):
            rows[m*60]["hz"]=0
        rows[5*60]["ice"]=1
        rows[34*60]["tank"]=1
        del rows[47*60]
        s = r.starts(rows,0,3600)
        self.assertEqual([s[k] for k in ("defrosts","after","short","other")],[1,1,1,2])
        self.assertEqual(s["stops"],[22*60])

    def test_metrics_and_missing_flow(self):
        data = {t:dict(hz=50,ice=0,tank=0,hot=38,cold=32,out=-2) for t in range(0,7200,60)}
        m = r.metrics(data,{0:(1,4),3600:(2,5)},0,7200)
        self.assertEqual((m["cop"],m["dt"],m["flow"]),(3,6,None))
        self.assertIsNone(r.metrics({}, {}, 0,3600))
        data[60]["flow"]=16
        self.assertEqual(r.metrics(data,{},0,3600)["flow"],16)

    def test_comparable_nights(self):
        def night(g,comfort=95,temp=-2):
            return dict(outdoor=temp,rooms=dict(x=dict(goal=g,comfort=comfort)))
        ns=[night(22)]*3
        self.assertIsNone(r.learn(ns,"x",21))
        ns += [night(21,80)]*3 + [night(21,99,5)]*4
        self.assertEqual(r.learn(ns,"x",21),(22,3,95))
        self.assertIsNone(r.learn(ns,"x",23))

    def test_parser(self):
        cfg=dict(HA_URL="http://ha.invalid", HA_TOKEN="fake", RADIATOR_SPALNA="climate.bedroom")
        group=[dict(entity_id="climate.bedroom",last_updated="2026-12-27T00:01:00+00:00",
                    attributes={"temperature":22,"valve_position":35},state="heat")]
        with patch.object(r.urllib.request,"build_opener") as client:
            client.return_value.open.return_value.__enter__.return_value.read.return_value=json.dumps([group]).encode()
            rows=r.fetch(cfg,0,1800000000)
            self.assertEqual(rows[0][1:],("spalna","heat",22,35,None))
            self.assertEqual(client.return_value.open.call_args.args[0].get_method(),"GET")

    def test_live_position_is_only_measured(self):
        raw = [["climate.spalna_radiator","heat",22,"°C",None,None,0,None,100],
               ["climate.detska_radiator","heat",24,"°C",None,None,None,None,100],
               ["weather.domov","fog",2,"°C",None,None,None,99,100]]
        with patch.object(r,"post",return_value=raw),patch.object(r.time,"time",return_value=200):
            out=r.current({})
            self.assertEqual(out["spalna"]["valve"],0)
            self.assertIsNone(out["detska"]["valve"])
            self.assertEqual(out["_weather"],99)

    def test_history_and_expiry(self):
        now=1800000000
        rows=[(now-130,"spalna","heat",29,None,None),(now-20,"spalna","heat",22,None,None),
              (now-10,"_weather",None,None,None,99)]
        with patch.object(r,"fetch",return_value=rows), patch.object(
                r,"current",side_effect=lambda cfg: {"spalna":dict(mode="heat",goal=22,valve=None),"_weather":99}), patch.object(
                r,"readings",return_value={now:dict(coil=-6,out=-2)}):
            r.refresh({},self.c,now)
            r.refresh({},self.c,now+120)
        out=r.status(self.c,now+120)
        self.assertEqual(len(out["changes"]),1)
        self.assertEqual(out["rooms"][0]["goal"],22)
        self.assertIsNone(out["rooms"][0]["valve"])
        self.assertEqual(out["live"]["risk"],"high")
        self.assertIn("spalna",r.prompt(self.c,now+120,"sk"))
        self.assertFalse(r.prompt(self.c,now+800,"sk"))
        self.assertIsNone(r.status(self.c,now+800)["rooms"][0]["goal"])


if __name__=="__main__":
    unittest.main()
