import random
import unittest
from pathlib import Path

from silencescope.engine import deficits, difference, evaluate, impact, union
from silencescope.model import (Alert, Group, Invalid, Matcher, Policy, Silence,
                                instant, policy, read, silences)

EX = Path(__file__).resolve().parents[1] / "examples"


class ScenarioTest(unittest.TestCase):
    def setUp(self):
        self.raw = read(EX / "policy.json")
        self.p = policy(self.raw)
        self.c = silences(read(EX / "candidate.json"))
        self.b = silences(read(EX / "baseline.json"))
        self.ok = silences(read(EX / "approved.json"))

    def test_pass(self):
        self.assertEqual(evaluate(self.p, self.ok)["decision"], "PASS")

    def test_empty_explicit(self):
        self.assertEqual(evaluate(self.p, {})["decision"], "PASS")

    def test_example(self):
        r = evaluate(self.p, self.c, self.b)
        self.assertEqual(r["decision"], "BLOCK")
        self.assertEqual([x["code"] for x in r["violations"]], ["SS01","SS02","SS03","SS04"])
        self.assertEqual(r["alerts"][0]["totalUs"], 2100_000_000)
        self.assertEqual(r["alerts"][0]["addedUs"], 900_000_000)
        self.assertEqual(r["groups"][0]["deficitUs"], 900_000_000)
        self.assertEqual(r["groups"][0]["mutedBy"], {"api":["m1","m3"],"probe":["m2"]})

    def test_strict(self):
        self.assertEqual(evaluate(self.p, self.ok, self.b, deny_new=True)["violations"],
                         [{"code":"SS05","alert":"probe"}])

    def test_baseline_required(self):
        self.assertRaises(Invalid, evaluate, self.p, self.c, deny_new=True)

    def test_recovered(self):
        r = evaluate(self.p, self.b, self.c, deny_new=True)
        self.assertEqual(r["alerts"][0]["removedUs"], 900_000_000)
        self.assertEqual(r["decision"], "PASS")

    def test_independent_approval(self):
        self.raw["approvals"][0]["endsAt"] = "2026-12-30T10:24:59.999999Z"
        gap = evaluate(policy(self.raw), self.b)["alerts"][0]["unapproved"][0]
        self.assertEqual(instant(gap["end"]) - instant(gap["start"]), 1)

    def test_approved_still_counts(self):
        self.raw["alerts"][0].update(maxTotalSeconds=1199, maxContinuousSeconds=1200)
        self.assertEqual(evaluate(policy(self.raw), self.b)["violations"],
                         [{"code":"SS02","alert":"api"}])

    def test_quorum_even_if_approved(self):
        self.c.pop("m3")
        self.assertEqual(evaluate(self.p, self.c)["violations"], [{"code":"SS04","group":"checkout"}])

    def test_all_matchers_required(self):
        row = read(EX / "baseline.json")[0]
        row["matchers"].append(dict(name="site", value="west", isRegex=False))
        self.assertEqual(evaluate(self.p, silences([row]))["alerts"][0]["totalUs"], 0)

    def test_clip(self):
        row = read(EX / "baseline.json")[0]
        row.update(startsAt="2026-12-28T00:00:00Z", endsAt="2026-12-30T10:00:00Z")
        self.assertEqual(evaluate(self.p, silences([row]))["alerts"][0]["totalUs"], 0)
        row["endsAt"] = "2027-01-01T00:00:00Z"
        self.assertEqual(evaluate(self.p, silences([row]))["alerts"][0]["totalUs"], 3600_000_000)

    def test_order(self):
        self.raw["alerts"].reverse()
        self.assertEqual(evaluate(self.p, self.c), evaluate(policy(self.raw), dict(reversed(self.c.items()))))

    def test_impact_cap(self):
        p = Policy((0,10), {str(i):Alert({"a":str(i)},0,0) for i in range(500)}, {}, {})
        s = Silence((0,1), (Matcher("a",".*",True,True),))
        self.assertRaises(Invalid, impact, p, dict.fromkeys(range(51),s))

    def test_matcher_cap(self):
        p = Policy((0,10), {str(i):Alert({"a":str(i)},0,0) for i in range(500)}, {}, {})
        s = Silence((0,1), (Matcher("a","x|"*15,True,True),)*32)
        self.assertRaises(Invalid, impact, p, dict.fromkeys(range(8),s))

    def test_group_cap(self):
        p = Policy((0,10), {str(i):Alert({"a":str(i)},0,0) for i in range(30)}, {}, {})
        p.groups.update(dict.fromkeys(range(100), Group(tuple(p.alerts),1)))
        s = Silence((0,1), (Matcher("a",".*",True,True),))
        self.assertRaises(Invalid, evaluate, p, dict.fromkeys(range(20),s))


class TimelineTest(unittest.TestCase):
    def test_adjacent(self):
        self.assertEqual(union([(4,7),(1,4),(5,6)]), [(1,7)])

    def test_multiple_holes(self):
        self.assertEqual(difference([(1,5),(7,12)],[(2,3),(4,8),(9,10)]), [(1,2),(3,4),(8,9),(10,12)])

    def test_shift_same_total(self):
        self.assertEqual(difference([(2,7)], [(1,6)]), [(6,7)])

    def test_swap_no_false_gap(self):
        self.assertEqual(list(deficits(Group(("a","b"),1),{"a":[(0,5)],"b":[(5,8)]})), [])

    def test_differential_2000(self):
        rng = random.Random(5683)
        for _ in range(2000):
            raw = {i:[tuple(sorted(rng.sample(range(25),2))) for _ in range(rng.randrange(7))]
                   for i in range(4)}
            windows = {i:union(v) for i,v in raw.items()}
            points = {i:{t for a,b in v for t in range(a,b)} for i,v in raw.items()}
            diff = difference(raw[0],raw[1])
            self.assertEqual([t for a,b in diff for t in range(a,b)],sorted(points[0]-points[1]))
            minimum = rng.randint(1,4)
            expected = [(t,sum(t not in v for v in points.values())) for t in range(24)]
            actual = [(t,n) for a,b,n in deficits(Group(tuple(raw),minimum),windows) for t in range(a,b)]
            self.assertEqual(actual, [(t,n) for t,n in expected if n < minimum])
