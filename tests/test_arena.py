import datetime
import os
import random
import shutil
import sys
import tempfile
import tkinter as tk
import unittest
from unittest import mock

from contest_arena import app as A
from contest_arena import appkit as ak
from contest_arena import contest as cs
from contest_arena import judge as jd
from contest_arena.problems import BY_ID, PROBLEMS

PY = "Python"
GOOD_EVEN = "n,*a=map(int,open(0).read().split())\nprint(sum(x for x in a if x%2==0))\n"
BAD_EVEN = "print(0)\n"
SLOW = "while True:\n    pass\n"
CRASH = "raise ValueError('boom')\n"


class TempCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def src(self, text, name="sol.py"):
        p = os.path.join(self.dir, name)
        with open(p, "w") as fh:
            fh.write(text)
        return p


class TestProblems(unittest.TestCase):
    def test_every_problem_is_consistent(self):
        ids = [p.id for p in PROBLEMS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(PROBLEMS), 15)
        for p in PROBLEMS:
            tests = p.tests()
            self.assertEqual(len(tests), 1 + 2 * len(p.sizes), p.id)
            self.assertEqual(tests, p.tests(), p.id)            # identical on every run
            for given, expected in tests:
                self.assertTrue(expected.strip() or p.id == "C2", p.id)
            self.assertIn("Sample input", p.full_text())

    def test_sample_answers(self):
        expected = {"A1": "0", "A2": "3", "A3": "2", "A4": "8", "B1": "4", "B2": "3\n9", "B3": "4", "B4": "14", "C1": "3",
                    "C2": "YES\nNO", "C3": "7", "C4": "4", "D1": "2", "D2": "5", "D3": "4", "D4": "3", "E1": "2"}
        for pid, ans in expected.items():
            self.assertEqual(BY_ID[pid].solve(BY_ID[pid].sample).strip(), ans, pid)

    def test_solutions_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(100):
            n = rng.randint(1, 8)
            a = [rng.randint(-4, 4) for _ in range(n)]
            best = 0
            for mask in range(1 << n):
                sub = [a[i] for i in range(n) if mask >> i & 1]
                if all(x < y for x, y in zip(sub, sub[1:])):
                    best = max(best, len(sub))
            self.assertEqual(BY_ID["C4"].solve("%d\n%s\n" % (n, " ".join(map(str, a)))).strip(), str(best))
        for _ in range(100):
            n, cap = rng.randint(1, 7), rng.randint(1, 15)
            items = [(rng.randint(1, 8), rng.randint(1, 9)) for _ in range(n)]
            best = 0
            for mask in range(1 << n):
                w = sum(items[i][0] for i in range(n) if mask >> i & 1)
                if w <= cap:
                    best = max(best, sum(items[i][1] for i in range(n) if mask >> i & 1))
            text = "%d %d\n%s\n" % (n, cap, "\n".join("%d %d" % x for x in items))
            self.assertEqual(BY_ID["C3"].solve(text).strip(), str(best))


class TestJudge(TempCase):
    def test_verdicts(self):
        tests = [("3\n1 2 4\n", "6\n"), ("1\n3\n", "0\n")]
        self.assertEqual(jd.judge(self.src(GOOD_EVEN), PY, tests).code, "AC")
        v = jd.judge(self.src(BAD_EVEN), PY, tests)
        self.assertEqual((v.code, v.test), ("WA", 1))
        self.assertEqual(jd.judge(self.src(CRASH), PY, tests).code, "RE")
        self.assertEqual(jd.judge(self.src(SLOW), PY, tests, 0.4).code, "TLE")
        self.assertEqual(jd.judge(os.path.join(self.dir, "none.py"), PY, tests).code, "NA")
        self.assertEqual(jd.judge(self.src(GOOD_EVEN), "Cobol", tests).code, "NA")

    def test_token_comparison_and_languages(self):
        self.assertTrue(jd.same_output("1 2\n3\n", "1\n2 3"))
        self.assertFalse(jd.same_output("1 2", "1 2 3"))
        self.assertEqual(jd.language_for("a/b.CPP"), "C++")
        self.assertIsNone(jd.language_for("a.txt"))
        self.assertIn("Python", jd.available())
        self.assertIn("on test 3", jd.Verdict("WA", 3).label())

    def test_real_solution_on_builtin_problem(self):
        p = BY_ID["A1"]
        v = jd.judge(self.src(GOOD_EVEN), PY, p.tests(), p.tl)
        self.assertEqual(v.code, "AC", v.detail)


class TestContest(unittest.TestCase):
    def test_choose_problems(self):
        ids = cs.choose_problems(random.Random(1), 1400, 5)
        self.assertEqual(len(set(ids)), 5)
        ratings = [BY_ID[i].rating for i in ids]
        self.assertEqual(ratings, sorted(ratings))
        self.assertLessEqual(ratings[0], 1200)
        self.assertGreaterEqual(ratings[-1], 1600)

    def test_icpc_score(self):
        subs = [{"problem": "A", "at_min": 10, "verdict": "WA"}, {"problem": "A", "at_min": 15, "verdict": "AC"},
                {"problem": "A", "at_min": 20, "verdict": "WA"}, {"problem": "B", "at_min": 30, "verdict": "CE"},
                {"problem": "B", "at_min": 31, "verdict": "AC"}, {"problem": "C", "at_min": 50, "verdict": "WA"}]
        solved, penalty, per = cs.score(subs)
        self.assertEqual((solved, penalty), (2, 15 + 20 + 31))
        self.assertEqual(per["C"]["wrong"], 1)
        self.assertEqual(cs.score(subs, 16)[0], 1)

    def test_rivals_reproducible_and_skill_matters(self):
        ids = ["A1", "B2", "C3", "D2", "E1"]
        self.assertEqual(cs.rivals(9, ids, 120), cs.rivals(9, ids, 120))
        field = cs.rivals(3, ids, 300, count=24)
        strong = cs.rivals(4, ids, 300, centre=2300, spread=50)
        weak = cs.rivals(4, ids, 300, centre=800, spread=50)
        avg = lambda f: sum(cs.score(r["subs"])[0] for r in f) / len(f)
        self.assertGreater(avg(strong), avg(weak) + 1)
        self.assertEqual(len(field), 24)

    def test_standings_and_performance(self):
        field = [{"name": "X", "rating": 1500, "subs": [{"problem": "A", "at_min": 30, "verdict": "AC"}]}]
        early = cs.standings(field, [], 10, 120)
        self.assertEqual(early[0]["name"], "You")               # ties go to you, rival not yet solved at minute 10
        later = cs.standings(field, [], 60, 120)
        self.assertEqual(later[0]["name"], "X")
        others = [1500] * 24
        self.assertGreater(cs.performance(1, others), cs.performance(13, others))
        self.assertAlmostEqual(cs.performance(13, others), 1500, delta=5)
        self.assertIsNone(cs.performance(1, []))

    def test_clock(self):
        self.assertEqual(cs.clock_text(61.5), "1:01:30")
        self.assertEqual(cs.clock_text(-3), "0:00:00")
        start = datetime.datetime(2026, 1, 1, 12, 0, 0)
        self.assertEqual(cs.minutes_since(start.isoformat(), start + datetime.timedelta(minutes=90)), 90)


class TestGui(TempCase):
    def setUp(self):
        super().setUp()
        self.store = ak.Store(A.SCHEMA, os.path.join(self.dir, "t.sqlite3"), A.APP.APP_NAME)
        A.sample(self.store)
        try:
            self.app = A.APP(self.store)
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.errors = []
        self.app.report_callback_exception = lambda e, v, t: self.errors.append(repr(v))

    def tearDown(self):
        self.store.close()
        self.app.destroy()
        super().tearDown()
        self.assertEqual(self.errors, [])

    def test_every_screen_in_both_themes(self):
        for theme in ("Dark", "Light"):
            self.app.set_theme(theme)
            for t in self.app.titles():
                self.app.navigate(t)
                self.app.update()

    def test_full_contest_flow(self):
        self.app.navigate("Contest")
        view = self.app.views["Contest"]
        self.app.update()
        view.begin("Test contest", 1000, 60, 3)
        self.assertIsNotNone(view.row)
        pids = view.row["problems"].split(",")
        self.assertEqual(len(pids), 3)
        view.done(pids[0], "a.py", "Python", jd.Verdict("WA", 2, 10))
        view.done(pids[0], "a.py", "Python", jd.Verdict("AC", None, 10))
        self.assertIn("1 solved", view.place.cget("text"))
        view.close_contest()
        row = self.store.list("contest")[0]
        self.assertEqual((row["finished"], row["solved"]), (1, 1))
        self.assertIsNotNone(row["performance"])
        self.assertIsNone(view.running())
        self.app.navigate("History")
        self.app.update()
        self.assertEqual(len(self.app.views["History"].contests.tree.get_children()), 3)

    def test_contest_persists_across_restart(self):
        self.app.navigate("Contest")
        self.app.views["Contest"].begin("Long", 1200, 300, 3)
        self.app.navigate("Home")
        path = self.store.path
        self.store.close()
        self.app.destroy()
        self.store = ak.Store(A.SCHEMA, path, A.APP.APP_NAME)
        self.app = A.APP(self.store, "Contest")
        self.app.report_callback_exception = lambda e, v, t: self.errors.append(repr(v))
        self.assertEqual(self.app.views["Contest"].row["name"], "Long")

    def test_real_submission_in_practice(self):
        self.app.navigate("Practice")
        view = self.app.views["Practice"]
        view.show("A1")
        sub = view.submitter
        sub.path.set(self.src(GOOD_EVEN))
        sub.lang.set("Python")
        tests, tl, _ = A.tests_for(self.store, "A1")
        v = jd.judge(sub.path.get(), "Python", tests, tl)
        sub.finished("A1", sub.path.get(), "Python", v)
        self.assertIn("Accepted", sub.result.get())
        self.assertEqual(self.store.list("submission")[0]["verdict"], "AC")
        self.assertEqual(view.table.tree.item("A1", "values")[3], "Solved")

    def test_custom_problem_tests(self):
        rid = self.store.list("custom")[0]["id"]
        tests, tl, text = A.tests_for(self.store, "c%d" % rid)
        self.assertEqual(tests, [("2 3\n", "5\n")])
        self.assertIn("a + b", text)


if __name__ == "__main__":
    unittest.main()
