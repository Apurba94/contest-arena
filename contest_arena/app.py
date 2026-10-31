"""Contest Arena desktop program."""
import datetime
import random
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import appkit as ak
from . import contest as cs
from . import judge as jd
from .appkit import Entity, Field, entities
from .problems import BY_ID, PROBLEMS

SCHEMA = entities(
    Entity("contest", "Contest", "Contests", "name", [
        Field("name", "Name", required=True, list_col=True, width=24),
        Field("started", "Started", list_col=True, width=18),
        Field("minutes", "Minutes", "int", list_col=True, width=8),
        Field("seed", "Seed", "int"),
        Field("problems", "Problems"),
        Field("finished", "Finished", "bool"),
        Field("level", "Level", "int", list_col=True, width=7),
        Field("rank", "Rank", "int", list_col=True, width=6),
        Field("solved", "Solved", "int", list_col=True, width=7),
        Field("penalty", "Penalty", "int", list_col=True, width=8),
        Field("performance", "Performance", "int", list_col=True, width=11),
    ], "id DESC"),
    Entity("submission", "Submission", "Submissions", "problem", [
        Field("contest_id", "Contest", "ref", ref="contest", list_col=True, width=20),
        Field("problem", "Problem", required=True, list_col=True, width=9),
        Field("day", "Date", "date", list_col=True, width=11),
        Field("at_min", "Minute", "number", list_col=True, width=8),
        Field("language", "Language", list_col=True, width=10),
        Field("verdict", "Verdict", list_col=True, width=8),
        Field("ms", "Time (ms)", "int", list_col=True, width=9),
        Field("file", "File", list_col=True, width=30),
    ], "id DESC"),
    Entity("custom", "My problem", "My problems", "title", [
        Field("title", "Title", required=True, list_col=True, width=30),
        Field("rating", "Difficulty", "int", default=1200, list_col=True, width=9),
        Field("tags", "Tags", list_col=True, width=22),
        Field("seconds", "Time limit (s)", "number", default=2),
        Field("statement", "Statement", "long"),
    ]),
    Entity("custom_test", "Test", "Tests", "title", [
        Field("problem_id", "Problem", "ref", ref="custom", required=True, list_col=True, width=26),
        Field("title", "Name", list_col=True, width=18),
        Field("input", "Input", "long"),
        Field("output", "Expected output", "long"),
    ]),
)


def sample(store):
    rng = random.Random(7)
    for k, (name, lvl, days) in enumerate((("Sample round 1", 1200, 12), ("Sample round 2", 1400, 5))):
        pids = cs.choose_problems(rng, lvl)
        start = datetime.datetime.now() - datetime.timedelta(days=days)
        cid = store.insert("contest", name=name, started=start.isoformat(timespec="seconds"), minutes=120, seed=11 + k,
                           problems=",".join(pids), finished=1, level=lvl)
        subs = []
        for i, pid in enumerate(pids[:3 + k]):
            for v, at in ((("WA", 14.0 + 22 * i), ("AC", 19.0 + 24 * i)) if i == 1 else (("AC", 12.0 + 24 * i),)):
                subs.append({"problem": pid, "at_min": at, "verdict": v})
                store.insert("submission", contest_id=cid, problem=pid, at_min=at, verdict=v, language="Python",
                             ms=180, file="solution.py", day=start.date().isoformat())
        finish(store, cid, subs)
    pid = store.insert("custom", title="Sum of two", rating=800, tags="math", statement="Print a + b.\n\nInput: a b")
    store.insert("custom_test", problem_id=pid, title="Sample", input="2 3\n", output="5\n")


def field_for(row):
    return cs.rivals(row["seed"], row["problems"].split(","), row["minutes"], centre=row["level"] or 1500)


def finish(store, cid, subs):
    row = store.get("contest", cid)
    field = field_for(row)
    table = cs.standings(field, subs, row["minutes"], row["minutes"])
    me = next(r for r in table if r["me"])
    perf = cs.performance(me["rank"], [r["rating"] for r in field])
    store.update("contest", cid, finished=1, rank=me["rank"], solved=me["solved"], penalty=me["penalty"],
                 performance=int(perf))


def my_subs(store, cid):
    return store.list("submission", "contest_id=?", (cid,), "at_min, id")


def tests_for(store, pid):
    """(tests, time limit, statement text) for a built-in id such as A1 or a custom id such as c3."""
    if pid.startswith("c"):
        rid = int(pid[1:])
        row = store.get("custom", rid)
        tests = [(t["input"] or "", t["output"] or "") for t in store.list("custom_test", "problem_id=?", (rid,))]
        return tests, row["seconds"] or 2.0, row["statement"] or ""
    p = BY_ID[pid]
    return p.tests(), p.tl, p.full_text()


class Submitter(ttk.Frame):
    """Choose a source file and language, judge it on a background thread, and report back."""

    def __init__(self, parent, app, on_done):
        super().__init__(parent, style="Panel.TFrame", padding=8)
        self.app, self.on_done = app, on_done
        self.path = tk.StringVar()
        self.lang = tk.StringVar()
        self.result = tk.StringVar(value="Pick your solution file, then submit.")
        ttk.Button(self, text="Choose file", command=self.choose).grid(row=0, column=0)
        ttk.Entry(self, textvariable=self.path).grid(row=0, column=1, sticky="ew", padx=6)
        self.box = ttk.Combobox(self, textvariable=self.lang, values=list(jd.LANGS), state="readonly", width=11)
        self.box.grid(row=0, column=2)
        self.button = ttk.Button(self, text="Submit", style="Accent.TButton", command=self.submit)
        self.button.grid(row=0, column=3, padx=(6, 0))
        self.columnconfigure(1, weight=1)
        ttk.Label(self, textvariable=self.result, style="Panel.TLabel", wraplength=int(760 * app.scale)).grid(
            row=1, column=0, columnspan=4, sticky="w", pady=(6, 0))
        self.problem = None

    def choose(self):
        path = filedialog.askopenfilename(parent=self, title="Choose your solution")
        if path:
            self.path.set(path)
            self.lang.set(jd.language_for(path) or self.lang.get())

    def submit(self):
        if not self.problem:
            self.result.set("Select a problem first.")
            return
        path, lang = self.path.get().strip(), self.lang.get()
        if not path or not lang:
            self.result.set("Choose a file and a language first.")
            return
        tests, tl, _ = tests_for(self.app.store, self.problem)
        if not tests:
            self.result.set("This problem has no tests yet.")
            return
        pid = self.problem
        self.button.configure(state="disabled")
        self.result.set("Judging...")

        def work():
            v = jd.judge(path, lang, tests, tl, lambda i, n: self.after(0, self.result.set, "Running test %d of %d" % (i, n)))
            self.after(0, self.finished, pid, path, lang, v)
        threading.Thread(target=work, daemon=True).start()

    def finished(self, pid, path, lang, v):
        self.button.configure(state="normal")
        self.result.set("%s (%d ms)%s" % (v.label(), v.ms, "\n" + v.detail[:400] if v.detail else ""))
        self.on_done(pid, path, lang, v)


class Home(ttk.Frame):
    title = "Home"

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.scroll = ak.ScrollFrame(self)
        self.scroll.pack(fill="both", expand=True)

    def refresh(self):
        body = self.scroll.body
        for w in body.winfo_children():
            w.destroy()
        s = self.app.store
        st = cs.stats(s.list("submission"))
        done = s.list("contest", "finished=1")
        perf = [c["performance"] for c in done if c["performance"] is not None]
        ak.tiles(body, [("Problems solved", str(len(st["solved_ids"])), "of %d built in" % len(PROBLEMS)),
                        ("Submissions", str(st["submissions"]), "%d accepted" % st["verdicts"].get("AC", 0)),
                        ("Contests", str(len(done)), "finished"),
                        ("Latest performance", str(perf[0]) if perf else "-", "best %d" % max(perf) if perf else "no contests yet")]
                 ).pack(fill="x", pady=(0, 10))
        cols = ttk.Frame(body)
        cols.pack(fill="both", expand=True)
        cols.columnconfigure(0, weight=1, uniform="c")
        cols.columnconfigure(1, weight=1, uniform="c")
        left = ak.panel(cols, "Topic coverage")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        for tag, (a, b) in sorted(cs.topic_progress(st["solved_ids"]).items()):
            row = ttk.Frame(left, style="Panel.TFrame")
            row.pack(fill="x", pady=1)
            ttk.Label(row, text=tag, style="Panel.TLabel", width=20).pack(side="left")
            ak.bar(row, a / b, self.app.colors, width=160, color=self.app.colors["accent"]).pack(side="left", padx=6)
            ttk.Label(row, text="%d/%d" % (a, b), style="PanelMuted.TLabel").pack(side="left")
        right = ak.panel(cols, "Verdicts and tools")
        right.grid(row=0, column=1, sticky="nsew")
        for v, n in sorted(st["verdicts"].items()):
            ttk.Label(right, text="%s: %d" % (v, n), style="Panel.TLabel").pack(anchor="w")
        ttk.Label(right, text="Languages found on this computer:", style="PanelMuted.TLabel").pack(anchor="w", pady=(10, 2))
        found = jd.available()
        ttk.Label(right, text=", ".join(found) or "None. Install Python or a compiler to submit.", style="Panel.TLabel",
                  wraplength=int(440 * self.app.scale)).pack(anchor="w")
        if self.app.store.count("contest", "finished=0"):
            ttk.Button(right, text="Return to the running contest", style="Accent.TButton",
                       command=lambda: self.app.navigate("Contest")).pack(anchor="w", pady=(12, 0))


class Practice(ttk.Frame):
    title = "Practice"

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        pane = ttk.PanedWindow(self, orient="horizontal")
        pane.pack(fill="both", expand=True)
        left = ttk.Frame(pane)
        right = ttk.Frame(pane)
        pane.add(left, weight=2)
        pane.add(right, weight=3)
        pane.bind("<Map>", lambda e: pane.after_idle(lambda: pane.sashpos(0, int(pane.winfo_width() * 0.4))))
        self.table = ak.Table(left, app, [("id", "Id", 6), ("title", "Problem", 20), ("rating", "Level", 7), ("state", "State", 9)],
                              on_select=self.show)
        self.table.pack(fill="both", expand=True)
        frame, self.text = ak.make_text(right, app.colors, height=18)
        frame.pack(fill="both", expand=True)
        self.submitter = Submitter(right, app, self.done)
        self.submitter.pack(fill="x", pady=(6, 0))

    def refresh(self):
        s = self.app.store
        st = cs.stats(s.list("submission"))
        rows = []
        for p in PROBLEMS:
            state = "Solved" if p.id in st["solved_ids"] else ("Tried" if p.id in {x["problem"] for x in s.list("submission")} else "")
            rows.append((p.id, (p.id, p.title, p.rating, state), "ok" if state == "Solved" else None))
        for c in s.list("custom"):
            pid = "c%d" % c["id"]
            state = "Solved" if pid in st["solved_ids"] else ""
            rows.append((pid, (pid, c["title"], c["rating"] or "", state), "ok" if state else None))
        self.table.fill(rows)
        if self.submitter.problem and self.table.tree.exists(self.submitter.problem):
            self.table.tree.selection_set(self.submitter.problem)
        elif rows:
            self.table.tree.selection_set(rows[0][0])
            self.show(rows[0][0])

    def show(self, pid):
        if pid:
            self.submitter.problem = pid
            ak.set_text(self.text, tests_for(self.app.store, pid)[2], readonly=True)

    def done(self, pid, path, lang, v):
        self.app.store.insert("submission", problem=pid, day=ak.today(), language=lang, verdict=v.code, ms=v.ms, file=path)
        self.refresh()


class ContestView(ttk.Frame):
    title = "Contest"

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.setup = ak.panel(self, "Start a virtual contest")
        self.name, self.level, self.minutes, self.count = tk.StringVar(value="Virtual contest"), tk.StringVar(value="1400"), tk.StringVar(value="120"), tk.StringVar(value="5")
        grid = ttk.Frame(self.setup, style="Panel.TFrame")
        grid.pack(anchor="w")
        for i, (label, var, w) in enumerate((("Name", self.name, 26), ("Your level", self.level, 8), ("Minutes", self.minutes, 8),
                                             ("Problems", self.count, 8))):
            ak.labeled_entry(grid, label, var, w, "PanelMuted.TLabel").grid(row=0, column=i, padx=(0, 10))
        ttk.Label(self.setup, text="Problems are chosen around your level. Rivals are simulated and appear on the board as "
                                   "time passes. Wrong answers cost 20 minutes.", style="PanelMuted.TLabel").pack(anchor="w", pady=8)
        ttk.Button(self.setup, text="Start contest", style="Accent.TButton", command=self.start).pack(anchor="w")
        self.live = ttk.Frame(self)
        top = ttk.Frame(self.live)
        top.pack(fill="x", pady=(0, 6))
        self.clock = ttk.Label(top, text="", font=(ak.FONT, 18, "bold"))
        self.clock.pack(side="left")
        self.place = ttk.Label(top, text="", style="Muted.TLabel")
        self.place.pack(side="left", padx=14)
        ttk.Button(top, text="Finish contest", command=self.confirm_finish).pack(side="right")
        nb = ttk.Notebook(self.live)
        nb.pack(fill="both", expand=True)
        solve = ttk.Frame(nb)
        board = ttk.Frame(nb)
        nb.add(solve, text="Problems")
        nb.add(board, text="Scoreboard")
        pane = ttk.PanedWindow(solve, orient="horizontal")
        pane.pack(fill="both", expand=True)
        left, right = ttk.Frame(pane), ttk.Frame(pane)
        pane.add(left, weight=2)
        pane.add(right, weight=3)
        self.problems = ak.Table(left, app, [("id", "Id", 6), ("title", "Problem", 20), ("state", "State", 12)], on_select=self.show)
        self.problems.pack(fill="both", expand=True)
        frame, self.text = ak.make_text(right, app.colors, height=14)
        frame.pack(fill="both", expand=True)
        self.submitter = Submitter(right, app, self.done)
        self.submitter.pack(fill="x", pady=(6, 0))
        self.board = ak.Table(board, app, [("rank", "#", 5), ("name", "Name", 16), ("rating", "Rating", 8), ("solved", "Solved", 8),
                                           ("penalty", "Penalty", 9)])
        self.board.pack(fill="both", expand=True)
        self.row, self.field, self._job = None, None, None

    def running(self):
        rows = self.app.store.list("contest", "finished=0", order="id DESC")
        return rows[0] if rows else None

    def refresh(self):
        self.row = self.running()
        self.setup.pack_forget()
        self.live.pack_forget()
        if self.row is None:
            self.setup.pack(fill="x")
            return
        self.field = field_for(self.row)
        self.live.pack(fill="both", expand=True)
        self.update_tables()
        self.tick()

    def start(self):
        try:
            level, minutes, count = int(self.level.get()), int(self.minutes.get()), int(self.count.get())
        except ValueError:
            messagebox.showerror("Contest", "Level, minutes and problems must be whole numbers.", parent=self)
            return
        if not (1 <= count <= len(PROBLEMS) and minutes > 0):
            messagebox.showerror("Contest", "Use 1 to %d problems and a positive duration." % len(PROBLEMS), parent=self)
            return
        self.begin(self.name.get() or "Virtual contest", level, minutes, count)

    def begin(self, name, level, minutes, count):
        seed = random.randrange(10 ** 9)
        pids = cs.choose_problems(random.Random(seed), level, count)
        self.app.store.insert("contest", name=name, started=datetime.datetime.now().isoformat(timespec="seconds"), minutes=minutes,
                              seed=seed, problems=",".join(pids), level=level)
        self.refresh()

    def update_tables(self):
        subs = my_subs(self.app.store, self.row["id"])
        _, _, per = cs.score(subs)
        rows = []
        for pid in self.row["problems"].split(","):
            st = per.get(pid)
            state = "Solved" if st and st["solved"] else ("%d wrong" % st["wrong"] if st else "")
            rows.append((pid, (pid, BY_ID[pid].title, state), "ok" if state == "Solved" else None))
        sel = self.problems.selected()
        self.problems.fill(rows)
        target = sel if sel else rows[0][0]
        self.problems.tree.selection_set(target)
        self.show(target)
        self.update_board(subs)

    def update_board(self, subs=None):
        subs = subs if subs is not None else my_subs(self.app.store, self.row["id"])
        elapsed = min(cs.minutes_since(self.row["started"]), self.row["minutes"])
        table = cs.standings(self.field, subs, elapsed, self.row["minutes"])
        self.board.fill([("r%d" % r["rank"], (r["rank"], r["name"], r["rating"] or "", r["solved"], r["penalty"]), "ok" if r["me"] else None)
                         for r in table])
        me = next(r for r in table if r["me"])
        self.place.configure(text="Place %d of %d, %d solved, penalty %d" % (me["rank"], len(table), me["solved"], me["penalty"]))

    def tick(self):
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        if self.row is None or not self.winfo_exists():
            return
        left = self.row["minutes"] - cs.minutes_since(self.row["started"])
        self.clock.configure(text=cs.clock_text(left))
        if left <= 0:
            self.close_contest()
            return
        self.update_board()
        self._job = self.after(1000, self.tick)

    def show(self, pid):
        if pid:
            self.submitter.problem = pid
            ak.set_text(self.text, tests_for(self.app.store, pid)[2], readonly=True)

    def done(self, pid, path, lang, v):
        if self.row is None:
            return
        self.app.store.insert("submission", contest_id=self.row["id"], problem=pid, day=ak.today(),
                              at_min=round(cs.minutes_since(self.row["started"]), 2), language=lang, verdict=v.code, ms=v.ms, file=path)
        self.update_tables()

    def confirm_finish(self):
        if messagebox.askyesno("Finish contest", "End this contest now and record the result?", parent=self):
            self.close_contest()

    def close_contest(self):
        cid = self.row["id"]
        finish(self.app.store, cid, my_subs(self.app.store, cid))
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        row = self.app.store.get("contest", cid)
        self.app.status("Finished: place %d, %d solved, performance %d" % (row["rank"], row["solved"], row["performance"]))
        self.refresh()


class History(ttk.Frame):
    title = "History"

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)
        a, b = ttk.Frame(nb), ttk.Frame(nb)
        nb.add(a, text="Contests")
        nb.add(b, text="Submissions")
        self.chart = tk.Canvas(a, height=int(170 * app.scale), bg=app.colors["panel"], highlightthickness=0)
        self.chart.pack(fill="x", pady=(0, 6))
        self.chart.bind("<Configure>", lambda e: self.draw())
        self.contests = ak.Table(a, app, [("name", "Contest", 28), ("when", "Date", 12), ("rank", "Rank", 7), ("solved", "Solved", 8),
                                          ("penalty", "Penalty", 8), ("perf", "Performance", 12)])
        self.contests.pack(fill="both", expand=True)
        self.subs = ak.Table(b, app, [("problem", "Problem", 8), ("day", "Date", 12), ("lang", "Language", 11), ("verdict", "Verdict", 9),
                                      ("ms", "ms", 7), ("file", "File", 40)])
        self.subs.pack(fill="both", expand=True)

    def draw(self):
        c, col, s = self.chart, self.app.colors, self.app.scale
        c.delete("all")
        rows = [r for r in reversed(self.app.store.list("contest", "finished=1")) if r["performance"] is not None]
        w, h = max(c.winfo_width(), 200), max(c.winfo_height(), 100)
        if not rows:
            c.create_text(14 * s, 20 * s, anchor="w", text="Finish a contest to see your performance here.", fill=col["muted"])
            return
        vals = [r["performance"] for r in rows]
        lo, hi = min(vals) - 100, max(vals) + 100
        pts = []
        for i, v in enumerate(vals):
            x = 50 * s + i * (w - 90 * s) / max(1, len(vals) - 1)
            y = h - 24 * s - (v - lo) / (hi - lo) * (h - 48 * s)
            pts.append((x, y, v))
        if len(pts) > 1:
            c.create_line(*[p for x, y, _ in pts for p in (x, y)], fill=col["accent"], width=2 * s)
        for x, y, v in pts:
            r = 4 * s
            c.create_oval(x - r, y - r, x + r, y + r, fill=col["accent"], outline="")
            c.create_text(x, y - 12 * s, text=str(v), fill=col["ink"], font=(ak.FONT, 9))

    def refresh(self):
        s = self.app.store
        self.contests.fill([(r["id"], (r["name"], (r["started"] or "")[:10], r["rank"] or "", r["solved"] if r["solved"] is not None else "",
                                       r["penalty"] if r["penalty"] is not None else "", r["performance"] or "")) for r in s.list("contest")])
        self.subs.fill([(r["id"], (r["problem"], r["day"] or "", r["language"] or "", r["verdict"] or "", r["ms"] or "", r["file"] or ""),
                         "ok" if r["verdict"] == "AC" else None) for r in s.list("submission")])
        self.draw()


class MyProblems(ttk.Frame):
    title = "My problems"

    def __init__(self, parent, app):
        super().__init__(parent)
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)
        self.problems = ak.EntityView(nb, app, "custom")
        self.tests = ak.EntityView(nb, app, "custom_test")
        nb.add(self.problems, text="Problems")
        nb.add(self.tests, text="Tests")

    def refresh(self):
        self.problems.refresh()
        self.tests.refresh()

    def commit(self):
        return self.problems.commit() and self.tests.commit()


class Templates(ttk.Frame):
    title = "Templates"

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.lang = tk.StringVar(value="Python")
        ak.labeled_combo(self, "Language", self.lang, list(jd.TEMPLATES), 14, self.show).pack(anchor="w")
        frame, self.text = ak.make_text(self, app.colors, height=18, mono=True)
        frame.pack(fill="both", expand=True, pady=6)
        row = ttk.Frame(self)
        row.pack(fill="x")
        ttk.Button(row, text="Copy", command=self.copy).pack(side="left")
        ttk.Button(row, text="Save as a file", command=self.save).pack(side="left", padx=6)

    def show(self):
        ak.set_text(self.text, jd.TEMPLATES[self.lang.get()])

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(ak.get_text(self.text))
        self.app.status("Template copied")

    def save(self):
        ext = jd.LANGS[self.lang.get()]["exts"][0]
        path = filedialog.asksaveasfilename(parent=self, defaultextension=ext, initialfile="solution" + ext)
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(ak.get_text(self.text))
            self.app.status("Saved " + path)

    def refresh(self):
        self.show()


class APP(ak.BaseApp):
    APP_NAME, ACCENT = "Contest Arena", "#c2410c"
    SCHEMA, SAMPLE = SCHEMA, staticmethod(sample)
    VIEWS = [Home, Practice, ContestView, History, MyProblems, Templates, ak.DataView]


def main(argv=None):
    return ak.main(APP, argv)
