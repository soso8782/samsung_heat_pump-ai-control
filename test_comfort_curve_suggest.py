from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import comfort_curve_suggest as module


def rows(count=50):
    result = []
    for i in range(count):
        # Two outdoor bins, with steady room comfort and water targets.
        outdoor = -7.0 if i % 2 == 0 else -2.0
        result.append({"ts": 1000 + i * 3600, "vonku": outdoor,
                       "wl": 42.0 if outdoor < -5 else 36.0,
                       "room_c": 20.0, "target_c": 20.0,
                       "n": 60, "kurenie_min": 60})
    return result


class ComfortCurveSuggestionsTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.temp_path = Path(directory.name)

    def test_suggests_only_with_comparable_chronological_evidence(self):
        # Reverse input to ensure timestamp sorting happens before the split.
        result = module.suggest(list(reversed(rows())))
        assert result["status"] == "descriptive_suggestions_available"
        assert result["read_only"] is True
        assert result["causal_claim"] is False
        assert result["holdout_from"] > 1000 + 30 * 3600
        assert result["supported_bin_count"] == 2
        by_bin = {item["outdoor_bin_c"][0]: item["suggested_water_target_c"] for item in result["suggestions"]}
        assert by_bin[-10.0] == 42.0
        assert by_bin[-5.0] == 36.0


    def test_withholds_when_history_is_too_short(self):
        result = module.suggest(rows(20))
        assert result["status"] == "withheld_insufficient_evidence"
        assert result["reason"] == "insufficient_history"
        assert result["suggestions"] == []


    def test_withholds_if_no_distinct_chronological_split_exists(self):
        data = rows()
        for row in data:
            row["ts"] = 1
        result = module.suggest(data)
        assert result["status"] == "withheld_insufficient_evidence"
        assert result["reason"] == "insufficient_timestamp_span"


    def test_withholds_when_holdout_room_coverage_is_weak(self):
        data = rows()
        for row in data[40:]:
            row["room_c"] = None
        result = module.suggest(data)
        assert result["status"] == "withheld_insufficient_evidence"
        assert result["reason"] == "insufficient_comparable_coverage"
        assert result["suggestions"] == []


    def test_excludes_dhw_defrost_and_low_sample_hours(self):
        data = rows()
        data[0]["tuv_min"] = 1
        data[1]["odmraz_min"] = 2
        data[2]["n"] = 12
        result = module.suggest(data)
        assert result["excluded"] == {"invalid": 0, "dhw": 1, "defrost": 1, "low_coverage": 1}
        assert result["sample_count"] == 47


    def test_load_hourly_is_read_only(self):
        tmp_path = self.temp_path
        import sqlite3

        path = tmp_path / "stats.db"
        con = sqlite3.connect(path)
        con.execute("CREATE TABLE hourly (ts REAL, vonku REAL, wl REAL, room REAL, target REAL)")
        con.execute("INSERT INTO hourly VALUES (1, -2, 36, 20, 20)")
        con.commit()
        con.close()
        assert module.load_hourly(str(path), "room", "target") == [
            {"ts": 1.0, "vonku": -2.0, "wl": 36.0, "room": 20.0, "target": 20.0}
        ]
        con = sqlite3.connect(path)
        assert con.execute("SELECT COUNT(*) FROM hourly").fetchone()[0] == 1
        con.close()


    def test_cli_emits_json(self):
        tmp_path = self.temp_path
        path = tmp_path / "rows.json"
        path.write_text(json.dumps(rows()), encoding="utf-8")
        output = io.StringIO()
        with redirect_stdout(output):
            assert module.main(["--input", str(path)]) == 0
        assert json.loads(output.getvalue())["read_only"] is True


if __name__ == "__main__":
    unittest.main()
