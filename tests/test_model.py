import copy
import json
import tempfile
import unittest
from pathlib import Path

from silencescope.model import Invalid, instant, matcher, policy, read, silences, utc

EX = Path(__file__).resolve().parents[1] / "examples"


class InputTest(unittest.TestCase):
    def setUp(self):
        self.raw = read(EX / "policy.json")
        self.rows = read(EX / "candidate.json")

    def test_examples(self):
        self.assertEqual(len(policy(self.raw).alerts), 2)
        self.assertEqual(len(silences(self.rows)), 3)

    def test_offsets(self):
        self.assertEqual(utc(instant("2026-01-01T00:00:00.000001+03:30")),
                         "2025-12-31T20:30:00.000001Z")

    def test_pre_epoch(self):
        self.assertEqual(instant("1969-12-31T23:59:59.999999Z"), -1)

    def test_export_metadata(self):
        self.rows[0].update(comment="private", createdBy="operator", annotations={},
                            status={"state": "expired"}, updatedAt="2026-12-01T00:00:00Z")
        self.assertNotIn("private", repr(silences(self.rows)))

    def test_quorum_cannot_count_empty_label_twice(self):
        second = self.raw["alerts"][1]
        second["labels"] = dict(self.raw["alerts"][0]["labels"], extra="")
        self.assertRaises(Invalid, policy, self.raw)

    def test_no_implicit_bool(self):
        for key in ["isRegex", "isEqual"]:
            self.assertRaises(Invalid, matcher, dict(name="site", value="a", isRegex=True) | {key: 1})

    def test_duplicate_silence(self):
        self.assertRaises(Invalid, silences, self.rows * 2)

    def test_no_truncation(self):
        self.assertRaises(Invalid, silences, self.rows * 700)

    def test_bad_json(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "file"
            self.assertRaises(Invalid, read, path)
            self.assertRaises(Invalid, read, Path(temp))
            for raw in [b'{"a":0,"a":1}', b"1.1", b"NaN", b"Infinity", b"{", b"\xff",
                        b"[" * 2000, b" " * (4 * 1024**2 + 1)]:
                with self.subTest(size=len(raw)):
                    path.write_bytes(raw)
                    self.assertRaises(Invalid, read, path)

    def test_json_order_independent(self):
        self.assertEqual(self.raw, json.loads(json.dumps(self.raw, sort_keys=True)))


def invalid_policy(path, value):
    def test(self):
        row = copy.deepcopy(self.raw)
        target = row
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        self.assertRaises(Invalid, policy, row)
    return test


for name, path, value in [
    ("version", ["version"], True), ("no_alerts", ["alerts"], []),
    ("unknown", ["typo"], None), ("date", ["startsAt"], "2026-02-30T00:00:00Z"),
    ("naive", ["startsAt"], "2026-12-30T10:00:00"),
    ("negative_zero", ["startsAt"], "2026-12-30T10:00:00-00:00"),
    ("bad_offset", ["startsAt"], "2026-12-30T10:00:00+00:60"),
    ("nanoseconds", ["startsAt"], "2026-12-30T10:00:00.0000001Z"),
    ("inverted", ["endsAt"], "2026-12-29T10:00:00Z"),
    ("horizon", ["endsAt"], "2027-03-01T10:00:00Z"),
    ("alert_id", ["alerts", 0, "id"], "x\n"),
    ("collision", ["alerts", 0, "id"], "probe"),
    ("label", ["alerts", 0, "labels"], {"alertname": "X", "a!": "bad"}),
    ("empty_name", ["alerts", 0, "labels"], {"alertname": ""}),
    ("label_type", ["alerts", 0, "labels", "site"], {}),
    ("surrogate", ["alerts", 0, "labels", "site"], "\ud800"),
    ("budget", ["alerts", 0, "maxTotalSeconds"], -1),
    ("bool", ["alerts", 0, "maxContinuousSeconds"], False),
    ("group", ["groups", 0, "members"], ["api", "api"]),
    ("drift", ["groups", 0, "members"], ["gone"]),
    ("minimum", ["groups", 0, "minUnsilenced"], 3),
    ("approval", ["approvals", 0, "alert"], "gone"),
    ("ticket", ["approvals", 0, "ticket"], ""),
]:
    setattr(InputTest, "test_reject_" + name, invalid_policy(path, value))


class MatcherTest(unittest.TestCase):
    def test_equality_is_literal(self):
        self.assertFalse(matcher(dict(name="a", value=".*", isRegex=False)).matches({"a":"ok"}))

    def test_missing_is_empty(self):
        self.assertTrue(matcher(dict(name="a", value="", isRegex=False)).matches({}))

    def test_negative(self):
        self.assertTrue(matcher(dict(name="a", value="prod", isRegex=False, isEqual=False)).matches({}))

    def test_regex_anchoring(self):
        m = matcher(dict(name="a", value="prod|test.*", isRegex=True))
        for value, expected in [("prod", True), ("production", False), ("test", True),
                                ("test-X", True), ("atest", False), ("", False)]:
            self.assertEqual(m.matches({"a": value}), expected)

    def test_negative_regex(self):
        m = matcher(dict(name="a", value="prod|.*", isRegex=True, isEqual=False))
        self.assertFalse(m.matches({}))

    def test_unsupported(self):
        for expr in ["x.y", "^prod$", "(a+)+", "x.*z", "[a]", "a|" * 16, r"\d", "a" * 257]:
            with self.subTest(expr=expr):
                self.assertRaises(Invalid, matcher, dict(name="a", value=expr, isRegex=True))
