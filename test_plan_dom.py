import json
import unittest
from unittest.mock import patch

import plan_dom as plan


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.now = 1800000000
        self.rows = [dict(ts=self.now-(96-i)*3600, n=60, vonku=5+i%4, ciel=22,
                          kwh=0.5+(i%3)*0.1, cop=3, tuv_min=0, odmraz_min=0,
                          beh_min=50, kurenie_min=50, **{plan.REF_ROOM: 22+0.01*(i%3)})
                     for i in range(96)]

    def test_local_forecast(self):
        fc = {str(self.now+i*3600): dict(outdoor=5, price=0.12) for i in range(24)}
        with patch.object(plan.Path, "read_text", return_value=json.dumps(fc)), \
                patch.object(plan.tarifa, "forecast") as weather:
            result = plan.plan({}, None, self.rows, self.now)
        weather.assert_not_called()
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["hours"][-1]["ts"], self.now + 23*3600)
        self.assertAlmostEqual(result["cost"], sum(h["kw"] * h["price"] for h in result["hours"]), delta=0.002)
        self.assertTrue(result["validation"])
        json.dumps(result, allow_nan=False)

    def test_gaps_and_dhw(self):
        for rows in (self.rows[:-1], self.rows[1::2], [dict(r, tuv_min=10) for r in self.rows]):
            self.assertEqual(plan.plan({}, None, rows, self.now)["status"], "history")

    def test_incomplete_weather(self):
        with patch.object(plan.Path, "read_text", side_effect=FileNotFoundError), \
                patch.object(plan.tarifa, "forecast", return_value=[(self.now, 1)]):
            self.assertEqual(plan.plan({}, None, self.rows, self.now)["status"], "weather")

    def test_tariff_fraction(self):
        with patch.object(plan.tarifa, "vt_blocks", return_value=[(0, 1800)]):
            cfg = {"TARIFA_VT_INTERVALY": "00:00-00:30"}
            self.assertEqual(plan.price(cfg, 0), plan.ha_cost.tariff_at({"ENERGY_VT_SHARE":"0.5"},0)[0])
            self.assertEqual(plan.price(cfg, 3600), plan.ha_cost.tariff_at({"ENERGY_VT_SHARE":"0"},3600)[0])


if __name__ == "__main__":
    unittest.main()
