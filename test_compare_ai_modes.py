import unittest

import compare_ai_modes as cm


def day(date, mode, weather=2.0, comfort=0.0, dhw=20.0, energy=10.0):
    return {"date": date, "mode": mode, "outdoor_c": weather,
            "room_c_mean": 20.0 + comfort, "room_target_delta_c": comfort, "dhw_minutes": dhw,
            "energy_kwh": energy, "hours": 24}


class MatchedDayTests(unittest.TestCase):
    def test_stable_hour_rejects_temporary_switch(self):
        observations = [(0, "control"), (1200, "advise"), (1800, "control")]
        self.assertIsNone(cm.stable_hour_mode(0, observations, 7200))
        self.assertEqual(cm.stable_hour_mode(3600, observations, 7200), "control")

    def test_signed_differences_count_both_outcomes(self):
        key = "energy_kwh_difference_advise_minus_control"
        result = cm.paired_differences([{key: 2}, {key: -3}, {key: 0}, {key: None}])
        self.assertEqual((result["control_lower"], result["advise_lower"], result["equal"]), (1, 1, 1))
        self.assertEqual(result["mean_advise_minus_control_kwh"], -0.333)
        self.assertEqual(result["range_advise_minus_control_kwh"], [-3, 2])

    def test_pairs_one_to_one_inside_all_calipers(self):
        groups = {
            "advise": [day("2026-01-03", "advise", 1, 0.2, 20, 11),
                       day("2026-01-04", "advise", 20, 0, 0, 99)],
            "control": [day("2026-01-01", "control", 2, 0.1, 25, 10),
                        day("2026-01-02", "control", 2, 0.1, 25, 10)],
        }
        pairs, summaries = cm.match_days(groups)
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]["advise_date"], "2026-01-03")
        self.assertEqual(pairs[0]["control_date"], "2026-01-01")
        self.assertEqual(pairs[0]["energy_kwh_difference_advise_minus_control"], 1)
        self.assertEqual(summaries["advise"]["days"], 1)
        self.assertEqual(summaries["control"]["days"], 1)

    def test_rejects_pair_outside_any_caliper_and_missing_covariate(self):
        a = day("2026-01-03", "advise", 0, 0, 0)
        c = day("2026-01-01", "control", 2.01, 0, 0)
        missing = day("2026-01-02", "control")
        missing["dhw_minutes"] = None
        pairs, _ = cm.match_days({"advise": [a], "control": [c, missing]})
        self.assertEqual(pairs, [])

    def test_requires_similar_absolute_room_and_observed_energy(self):
        a = day("2026-01-03", "advise", 0, 0, 0, 10)
        c = day("2026-01-01", "control", 0, 0, 0, 10)
        c["room_c_mean"] += 0.51
        pairs, _ = cm.match_days({"advise": [a], "control": [c]})
        self.assertEqual(pairs, [])
        c["room_c_mean"] = a["room_c_mean"]
        c["energy_kwh"] = None
        pairs, _ = cm.match_days({"advise": [a], "control": [c]})
        self.assertEqual(pairs, [])

    def test_day_completeness_checks_local_slots_and_dst_length(self):
        day = "2026-03-29"  # Europe/Bratislava spring DST transition
        start = int(cm.time.mktime(cm.time.strptime(day, "%Y-%m-%d")))
        rows = [{"ts": start + 3600 * i} for i in range(cm.expected_day_hours(day))]
        self.assertEqual(cm.expected_day_hours(day), 23)
        self.assertTrue(cm.complete_hourly_day(day, rows))
        self.assertFalse(cm.complete_hourly_day(day, rows[:-1]))
        rows[-1]["ts"] = rows[-1]["ts"] - 3600
        self.assertFalse(cm.complete_hourly_day(day, rows))


if __name__ == "__main__":
    unittest.main()
