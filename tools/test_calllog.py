"""Run: uv run python -m unittest discover -s tools -v"""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import calllog  # noqa: E402

# Shape of an MCP answer as Claude Code hands it to a hook: text blocks holding JSON.
CHECK_CITY = [
    {
        "type": "text",
        "text": json.dumps(
            {
                "call_id": "pg_7f3a9c21",
                "residents_2025": 1892122,
                "hazards": [
                    {"layer": "flood_coast", "residents_in_zone": 325400, "buildings_in_zone": 61230},
                    {"layer": "flood_river", "residents_in_zone": 98100, "buildings_in_zone": 20411},
                ],
            }
        ),
    }
]
CALL_AGAIN = [{"type": "text", "text": "Still working. Call again with the same arguments."}]


def envelope(**fields):
    """The live server's answer envelope (docs/research/pangeai-mcp.md)."""
    base = {"ok": True, "call_id": "e4ed8844b6adfe00", "data_version": "2026-12-02b", "summary": "", "payload": {}, "files": [], "pending": None, "sources": [], "caveats": [], "retry_after_s": None}
    return [{"type": "text", "text": json.dumps({**base, **fields})}]


class CallLogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / ".git").mkdir()
        self.addCleanup(self.tmp.cleanup)

    def log_city(self, **extra):
        return calllog.make_record(
            self.root,
            "mcp__pangeai__check_city",
            {"ref": "hamburg"},
            CHECK_CITY,
            numbers=[("hamburg.flood_coast.residents", "/hazards/0/residents_in_zone", "residents")],
            time_utc="20261205T230000Z",
            **extra,
        )

    def test_finished_call_keeps_receipt_and_number(self):
        record = self.log_city()
        self.assertEqual(record["status"], "finished")
        self.assertEqual(record["call_id"], "pg_7f3a9c21")
        self.assertEqual(record["tool"], "check_city")
        self.assertEqual(record["numbers"][0]["value"], 325400)
        self.assertTrue((self.root / "data/calls" / f"{record['id']}.json").is_file())
        errors, stats = calllog.check(self.root)
        self.assertEqual(errors, [])
        self.assertEqual((stats["records"], stats["finished"], stats["numbers"]), (1, 1, 1))

    def test_call_again_is_unfinished_and_cannot_back_a_number(self):
        record = calllog.make_record(self.root, "check_city", {"ref": "x"}, CALL_AGAIN)
        self.assertEqual((record["status"], record["call_id"]), ("unfinished", None))
        with self.assertRaises(calllog.LogError):
            calllog.make_record(self.root, "check_city", {"ref": "x"}, CALL_AGAIN, numbers=[("k", "/a", None)])

    def test_live_envelope_payload_number_and_data_version(self):
        record = calllog.make_record(
            self.root, "mcp__pangeai__check_city", {"boundary_ref": "0123456789abcdef"},
            envelope(payload={"residents_2025": 1892122}),
            numbers=[("hamburg.residents", "/payload/residents_2025", "residents")],
        )
        self.assertEqual((record["status"], record["call_id"], record["data_version"]), ("finished", "e4ed8844b6adfe00", "2026-12-02b"))
        self.assertEqual(record["numbers"][0]["value"], 1892122)

    def test_pending_or_refused_envelope_is_unfinished(self):
        for fields in ({"pending": {"reason": "call again"}}, {"ok": False}, {"call_id": None}):
            record = calllog.make_record(self.root, "check_city", {"n": str(fields)}, envelope(**fields))
            self.assertEqual((record["status"], record["call_id"]), ("unfinished", None), fields)

    def test_hook_saves_files_listed_in_the_envelope(self):
        import functools
        import http.server
        import threading

        served = self.root / "served"
        served.mkdir()
        (served / "grid.tif").write_bytes(b"II*\x00fake")
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(served))
        handler.log_message = lambda *a, **k: None
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_address[1]}/grid.tif?sig=abc"
        event = {
            "tool_name": "mcp__pangeai__export_grid",
            "tool_input": {"cell_m": 100},
            "tool_response": envelope(files=[{"name": "grid.tif", "url": url}]),
            "cwd": str(self.root),
        }
        rid = calllog.run_hook(json.dumps(event))
        record = json.loads((self.root / "data/calls" / f"{rid}.json").read_text())
        self.assertEqual(len(record["files"]), 1)
        self.assertEqual(record["files"][0]["path"], f"data/toolkit/{rid}/grid.tif")
        self.assertEqual(record["files"][0]["sha256"], calllog.sha256_of(served / "grid.tif"))
        self.assertEqual(calllog.check(self.root)[0], [])

    def test_download_does_not_send_the_urllib_user_agent(self):
        import http.server
        import threading

        class Host(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                refused = "Python-urllib" in self.headers.get("User-Agent", "")
                self.send_response(403 if refused else 200)
                self.end_headers()
                if not refused:
                    self.wfile.write(b"data")

            def log_message(self, *args):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Host)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        entry = calllog.download(f"http://127.0.0.1:{server.server_address[1]}/grid.tif", self.root / "grid.tif")
        self.assertEqual(entry["bytes"], 4)

    def test_call_id_found_in_plain_text(self):
        record = calllog.make_record(self.root, "list_layers", {}, "40 layers. Receipt call_id: pg_00ab12cd")
        self.assertEqual(record["call_id"], "pg_00ab12cd")

    def test_number_must_exist_in_the_response(self):
        with self.assertRaises(calllog.LogError):
            calllog.make_record(self.root, "check_city", {}, CHECK_CITY, numbers=[("k", "/hazards/9/x", None)])

    def test_edited_number_is_caught(self):
        record = self.log_city()
        path = self.root / "data/calls" / f"{record['id']}.json"
        data = json.loads(path.read_text())
        data["numbers"][0]["value"] = 1000
        path.write_text(json.dumps(data))
        errors, _ = calllog.check(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("response says 325400", errors[0])

    def test_used_numbers_need_a_matching_receipt(self):
        self.log_city()
        used = self.root / "twin.json"
        used.write_text(
            json.dumps(
                {
                    "ok": {"value": 325400, "receipt": "hamburg.flood_coast.residents"},
                    "wrong": {"value": 300000, "receipt": "hamburg.flood_coast.residents"},
                    "made_up": [{"value": 12, "receipt": "hamburg.shelters.count"}],
                }
            )
        )
        errors, stats = calllog.check(self.root, [used])
        self.assertEqual(stats["used"], 3)
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("shows 300000 but the log has 325400" in e for e in errors))
        self.assertTrue(any("'hamburg.shelters.count' is not in the log" in e for e in errors))

    def test_download_is_saved_hashed_and_watched(self):
        source = self.root / "remote.geojson"
        source.write_text('{"type": "FeatureCollection", "features": []}')
        response = {"call_id": "pg_feat0001", "url": source.as_uri(), "count": 0}
        record = calllog.make_record(self.root, "export_features", {"layer": "buildings"}, response, saves=[(source.as_uri(), None)])
        entry = record["files"][0]
        saved = self.root / entry["path"]
        self.assertTrue(saved.is_file())
        self.assertEqual(entry["sha256"], calllog.sha256_of(source))
        self.assertTrue(entry["path"].startswith(f"data/toolkit/{record['id']}/"))
        self.assertEqual(calllog.check(self.root)[0], [])
        saved.write_text("changed")
        self.assertIn("file changed since it was logged", calllog.check(self.root)[0][0])

    def test_dead_link_keeps_the_receipt_and_fails_the_check(self):
        response = {"call_id": "pg_dead0001"}
        gone = (self.root / "gone.tif").as_uri()
        record = calllog.make_record(self.root, "export_grid", {}, response, saves=[(gone, None)])
        self.assertEqual(record["call_id"], "pg_dead0001")
        self.assertIn("error", record["files"][0])
        self.assertIn("download failed", calllog.check(self.root)[0][0])

    def test_newest_call_wins_for_a_key(self):
        self.log_city()
        later = [{"type": "text", "text": json.dumps({"call_id": "pg_later", "hazards": [{"residents_in_zone": 330000}]})}]
        calllog.make_record(
            self.root, "check_city", {"ref": "hamburg"}, later,
            numbers=[("hamburg.flood_coast.residents", "/hazards/0/residents_in_zone", None)],
            time_utc="20261205T233000Z",
        )
        entry = calllog.number_index(calllog.load_records(self.root))["hamburg.flood_coast.residents"]
        self.assertEqual((entry["value"], entry["call_id"]), (330000, "pg_later"))

    def test_own_data_number_needs_source_and_step(self):
        (self.root / "data").mkdir()
        (self.root / "data/roofs.csv").write_text("id,m2\n1,40\n")
        with self.assertRaises(calllog.LogError):
            calllog.make_own_record(self.root, "sum of roof area", [], [("roofs.m2", "40", "m2")])
        record = calllog.make_own_record(self.root, "sum of column m2", ["data/roofs.csv"], [("roofs.m2", "40", "m2")])
        self.assertEqual(record["numbers"][0]["value"], 40)
        self.assertEqual(calllog.check(self.root)[0], [])
        (self.root / "data/roofs.csv").write_text("id,m2\n1,41\n")
        self.assertIn("file changed", calllog.check(self.root)[0][0])

    def test_hook_logs_pangeai_calls_only(self):
        event = {
            "tool_name": "mcp__pangeai__check_city",
            "tool_input": {"ref": "hamburg"},
            "tool_response": CHECK_CITY,
            "cwd": str(self.root),
            "session_id": "s1",
        }
        rid = calllog.run_hook(json.dumps(event))
        record = json.loads((self.root / "data/calls" / f"{rid}.json").read_text())
        self.assertEqual((record["call_id"], record["writer"], record["arguments"]), ("pg_7f3a9c21", "s1", {"ref": "hamburg"}))
        self.assertIsNone(calllog.run_hook(json.dumps({**event, "tool_name": "Bash"})))
        self.assertEqual(len(calllog.load_records(self.root)), 1)

    def test_hook_never_fails_the_tool_call(self):
        stdin, sys.stdin = sys.stdin, io.StringIO("not json")
        try:
            with redirect_stderr(io.StringIO()) as err:
                self.assertEqual(calllog.main(["hook"]), 0)
        finally:
            sys.stdin = stdin
        self.assertIn("NOT LOGGED", err.getvalue())

    def test_name_adds_a_key_to_a_logged_call(self):
        import os

        record = calllog.make_record(self.root, "check_city", {"ref": "hamburg"}, CHECK_CITY)
        cwd = os.getcwd()
        os.chdir(self.root)
        try:
            with redirect_stdout(io.StringIO()):
                code = calllog.main(["name", record["id"], "--number", "hamburg.residents=/residents_2025::residents"])
                self.assertEqual(code, 0)
                self.assertEqual(calllog.main(["check"]), 0)
        finally:
            os.chdir(cwd)
        entry = calllog.number_index(calllog.load_records(self.root))["hamburg.residents"]
        self.assertEqual((entry["value"], entry["unit"]), (1892122, "residents"))

    def test_prune_names_only_stale_own_records_that_were_logged_again(self):
        source = self.root / "plan.json"
        source.write_text("1")
        old = calllog.make_own_record(self.root, "sum", ["plan.json"], [("city.a", "1", None), ("city.b", "2", None)], time_utc="2026-12-05T01:00:00Z")
        kept = calllog.make_own_record(self.root, "other", ["plan.json"], [("city.c", "3", None)], time_utc="2026-12-05T01:00:01Z")
        self.assertEqual(calllog.superseded_own(self.root), [])
        source.write_text("2")  # a rerun changes the source and logs a and b again, not c
        new = calllog.make_own_record(self.root, "sum", ["plan.json"], [("city.a", "5", None), ("city.b", "6", None)], time_utc="2026-12-05T02:00:00Z")
        self.assertEqual(calllog.superseded_own(self.root), [old["id"]])
        self.assertNotIn(kept["id"], calllog.superseded_own(self.root))
        self.assertNotIn(new["id"], calllog.superseded_own(self.root))

    def test_provenance_is_optional_and_preserved(self):
        plain = self.log_city()
        self.assertNotIn("provenance", plain)
        prov = "recovered from session transcript, sess-123, 2026-12-06T05:45:37.094Z"
        rec = calllog.make_record(
            self.root,
            "mcp__pangeai__check_city",
            {"ref": "hamburg"},
            CHECK_CITY,
            time_utc="20261205T230100Z",
            note="tool_use_id toolu_test",
            provenance=prov,
        )
        self.assertEqual(rec["provenance"], prov)
        stored = json.loads((self.root / "data/calls" / f"{rec['id']}.json").read_text())
        self.assertEqual(stored["provenance"], prov)
        errors, stats = calllog.check(self.root)
        self.assertEqual(errors, [])
        self.assertEqual(stats["records"], 2)


if __name__ == "__main__":
    unittest.main()
