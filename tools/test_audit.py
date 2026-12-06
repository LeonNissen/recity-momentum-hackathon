"""Run: uv run python -m unittest discover -s tools -v"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import audit  # noqa: E402
import calllog  # noqa: E402


def envelope(residents, call_id="c1", version="2026-12-02b"):
    payload = {"hazards": [{"layer": "flood_river", "residents_in_zone": residents}]}
    return [{"type": "text", "text": json.dumps({"ok": True, "call_id": call_id, "data_version": version, "payload": payload})}]


class AuditTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / ".git").mkdir()
        calllog.make_record(
            self.root,
            "mcp__pangeai__check_city",
            {"boundary_ref": "abc"},
            envelope(11079.5),
            numbers=[("x.flood_river.residents", "/payload/hazards/0/residents_in_zone", "residents")],
            time_utc="20261205T100000Z",
        )
        (self.root / "data/toolkit/r1").mkdir(parents=True)
        (self.root / "src.csv").write_text("a,b\n1,2\n")
        calllog.make_own_record(self.root, "sum of b", ["src.csv"], [("x.own.total", "2", "residents")], time_utc="20261205T100001Z")
        shown = {
            "a": {"value": 11079.5, "receipt": "x.flood_river.residents"},
            "b": {"value": 2, "receipt": "x.own.total"},
        }
        (self.root / "shown.json").write_text(json.dumps(shown))

    def draw(self, **kw):
        options = {"n": 2, "seed": 1, "pool": "all", "city": None, "patterns": ["shown.json"], "stamp": "20261205T120000Z"}
        return audit.draw(self.root, **{**options, **kw})

    def repeat(self, residents, version="2026-12-02b", time_utc="20261205T120500Z"):
        calllog.make_record(self.root, "check_city", {"boundary_ref": "abc"}, envelope(residents, "c2", version), time_utc=time_utc)

    def verdicts(self, result):
        return {item["key"]: item["verdict"] for item in result["items"]}

    def test_draw_is_reproducible_and_lists_the_call(self):
        first, second = self.draw(n=1), self.draw(n=1)
        self.assertEqual([i["key"] for i in first["items"]], [i["key"] for i in second["items"]])
        tool = self.draw(pool="toolkit", n=1)["items"][0]
        self.assertEqual((tool["tool"], tool["arguments"], tool["call_id"]), ("check_city", {"boundary_ref": "abc"}, "c1"))

    def test_matching_repeat_passes_and_own_is_traced(self):
        self.repeat(11079.5)
        result = audit.report(self.root, self.draw())
        self.assertEqual(self.verdicts(result), {"x.flood_river.residents": "matches", "x.own.total": "traced"})

    def test_changed_answer_differs_and_names_both_versions(self):
        self.repeat(12000, version="2026-12-05a")
        item = next(i for i in audit.report(self.root, self.draw())["items"] if i["kind"] == "toolkit")
        self.assertEqual(item["verdict"], "differs")
        self.assertIn("2026-12-02b then 2026-12-05a", item["reason"])

    def test_call_before_the_draw_does_not_count_as_repeat(self):
        self.repeat(11079.5, time_utc="20261205T110000Z")
        self.assertEqual(self.verdicts(audit.report(self.root, self.draw()))["x.flood_river.residents"], "not repeated")

    def test_changed_source_breaks_own_number(self):
        (self.root / "src.csv").write_text("a,b\n1,3\n")
        self.assertEqual(self.verdicts(audit.report(self.root, self.draw()))["x.own.total"], "broken")

    def test_shown_value_unlike_logged_differs(self):
        (self.root / "shown.json").write_text(json.dumps({"b": {"value": 5, "receipt": "x.own.total"}, "c": {"value": 1, "receipt": "nope"}}))
        result = audit.report(self.root, self.draw())
        self.assertEqual(self.verdicts(result), {"x.own.total": "differs", "nope": "no receipt"})

    def test_markdown_lists_every_item(self):
        self.repeat(11079.5)
        text = audit.markdown(audit.report(self.root, self.draw()))
        self.assertIn("**matches**", text)
        self.assertIn("**traced**", text)


if __name__ == "__main__":
    unittest.main()
