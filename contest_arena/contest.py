"""Contest logic: choosing problems, ICPC scoring, simulated rivals, rank and performance rating."""
import datetime
import math
import random

from .problems import BY_ID, PROBLEMS

WRONG_PENALTY = 20
FIRST_NAMES = ["Ada", "Ben", "Chen", "Dara", "Elif", "Farid", "Grace", "Hana", "Ivan", "Jia", "Kofi", "Lena", "Mina",
               "Noor", "Omar", "Priya", "Quan", "Rosa", "Sana", "Tariq", "Uma", "Vera", "Wei", "Yara", "Zane"]


def win_probability(ra, rb):
    return 1.0 / (1.0 + 10 ** ((rb - ra) / 400.0))


def choose_problems(rng, level, count=5):
    """Problems around `level`, easiest to hardest, one per difficulty band where possible."""
    pool = sorted(PROBLEMS, key=lambda p: p.rating)
    targets = [level - 400 + i * 800 // max(1, count - 1) for i in range(count)]
    chosen = []
    for t in targets:
        options = [p for p in pool if p not in chosen]
        options.sort(key=lambda p: (abs(p.rating - t), rng.random()))
        chosen.append(options[0])
    return [p.id for p in sorted(chosen, key=lambda p: p.rating)]


def score(submissions, duration=None):
    """ICPC scoring. submissions: dicts with problem, at_min, verdict in time order.
    Returns (solved, penalty, per_problem {id: {'solved', 'wrong', 'time'}})."""
    per = {}
    for s in sorted(submissions, key=lambda x: x["at_min"]):
        if duration is not None and s["at_min"] > duration:
            continue
        st = per.setdefault(s["problem"], {"solved": False, "wrong": 0, "time": None})
        if st["solved"]:
            continue
        if s["verdict"] == "AC":
            st["solved"], st["time"] = True, s["at_min"]
        elif s["verdict"] != "CE":                  # compilation errors are not penalised
            st["wrong"] += 1
    solved = sum(1 for v in per.values() if v["solved"])
    penalty = sum(int(v["time"]) + WRONG_PENALTY * v["wrong"] for v in per.values() if v["solved"])
    return solved, penalty, per


def rivals(seed, problem_ids, duration, count=24, centre=1500, spread=350):
    """Reproducible simulated field. Solve chance follows Elo; time grows with difficulty and shrinks with skill."""
    rng = random.Random(seed)
    names = FIRST_NAMES[:]
    rng.shuffle(names)
    field = []
    for i in range(count):
        rating = int(rng.gauss(centre, spread))
        name = names[i % len(names)]
        subs = []
        clock = 0.0
        for pid in problem_ids:
            d = BY_ID[pid].rating if pid in BY_ID else 1500
            if rng.random() < win_probability(rating, d):
                work = rng.lognormvariate(math.log(max(4.0, 12 * 2 ** ((d - rating) / 300.0))), 0.5)
                clock += work
                wrong = 0
                while rng.random() < 0.25:
                    wrong += 1
                    subs.append({"problem": pid, "at_min": clock, "verdict": "WA"})
                    clock += rng.uniform(2, 8)
                subs.append({"problem": pid, "at_min": clock, "verdict": "AC"})
        field.append({"name": name, "rating": rating, "subs": [s for s in subs if s["at_min"] <= duration]})
    return field


def standings(field, my_subs, elapsed, duration, me="You"):
    """Live table at `elapsed` minutes: rows sorted by solved, then penalty. Your row has me=True."""
    rows = []
    for r in field:
        solved, penalty, per = score([s for s in r["subs"] if s["at_min"] <= elapsed])
        rows.append({"name": r["name"], "rating": r["rating"], "solved": solved, "penalty": penalty, "per": per, "me": False})
    solved, penalty, per = score(my_subs, duration)
    rows.append({"name": me, "rating": None, "solved": solved, "penalty": penalty, "per": per, "me": True})
    rows.sort(key=lambda r: (-r["solved"], r["penalty"], not r["me"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return rows


def performance(rank, opponents):
    """The rating at which `rank` is the expected place against these opponents."""
    if not opponents:
        return None
    lo, hi = -500.0, 4500.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if 1 + sum(win_probability(o, mid) for o in opponents) > rank:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def minutes_since(started, now=None):
    start = datetime.datetime.fromisoformat(started)
    return ((now or datetime.datetime.now()) - start).total_seconds() / 60.0


def clock_text(minutes_left):
    secs = max(0, int(minutes_left * 60))
    return "%d:%02d:%02d" % (secs // 3600, secs % 3600 // 60, secs % 60)


def stats(submissions):
    """Overall practice numbers from all submissions."""
    tried, solved = set(), set()
    verdicts = {}
    for s in submissions:
        tried.add(s["problem"])
        verdicts[s["verdict"]] = verdicts.get(s["verdict"], 0) + 1
        if s["verdict"] == "AC":
            solved.add(s["problem"])
    return {"submissions": len(submissions), "tried": len(tried), "solved": len(solved), "verdicts": verdicts,
            "solved_ids": solved}


def topic_progress(solved_ids):
    """{tag: (solved, total)} over the built-in set."""
    out = {}
    for p in PROBLEMS:
        for t in p.tags:
            a, b = out.get(t, (0, 0))
            out[t] = (a + (1 if p.id in solved_ids else 0), b + 1)
    return out
