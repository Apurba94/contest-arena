"""Local judge: compiles and runs a source file against tests with a time limit, and gives a verdict.

It runs your own program on your own computer. It is a practice tool, not a sandbox for untrusted code."""
import os
import shutil
import subprocess
import tempfile

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
LANGS = {
    "Python": {"exts": [".py"], "tool": "python", "run": ["python", "{file}"]},
    "PyPy": {"exts": [], "tool": "pypy3", "run": ["pypy3", "{file}"]},
    "C++": {"exts": [".cpp", ".cc", ".cxx"], "tool": "g++", "compile": ["g++", "-O2", "-std=c++17", "-o", "{bin}", "{file}"], "run": ["{bin}"]},
    "C": {"exts": [".c"], "tool": "gcc", "compile": ["gcc", "-O2", "-o", "{bin}", "{file}"], "run": ["{bin}"]},
    "JavaScript": {"exts": [".js"], "tool": "node", "run": ["node", "{file}"]},
    "Rust": {"exts": [".rs"], "tool": "rustc", "compile": ["rustc", "-O", "-o", "{bin}", "{file}"], "run": ["{bin}"]},
    "Go": {"exts": [".go"], "tool": "go", "compile": ["go", "build", "-o", "{bin}", "{file}"], "run": ["{bin}"]},
    "Java": {"exts": [".java"], "tool": "javac", "compile": ["javac", "-d", "{dir}", "{file}"], "run": ["java", "-cp", "{dir}", "{stem}"]},
}


class Verdict:
    def __init__(self, code, test=None, ms=0, detail=""):
        self.code, self.test, self.ms, self.detail = code, test, ms, detail

    def label(self):
        names = {"AC": "Accepted", "WA": "Wrong answer", "TLE": "Time limit exceeded", "RE": "Runtime error",
                 "CE": "Compilation error", "NA": "Cannot run"}
        where = " on test %d" % self.test if self.test else ""
        return names.get(self.code, self.code) + where


def available():
    """{language: full path of its tool} for the tools found on this computer."""
    return {name: shutil.which(lang["tool"]) for name, lang in LANGS.items() if shutil.which(lang["tool"])}


def language_for(path):
    ext = os.path.splitext(path)[1].lower()
    return next((n for n, l in LANGS.items() if ext in l["exts"]), None)


def _fill(cmd, **kw):
    return [c.format(**kw) for c in cmd]


def prepare(path, language, workdir):
    """Compile if needed. Returns (run command, None) or (None, Verdict)."""
    lang = LANGS.get(language)
    if lang is None:
        return None, Verdict("NA", detail="Unknown language")
    if not shutil.which(lang["tool"]):
        return None, Verdict("NA", detail="%s was not found on this computer" % lang["tool"])
    binary = os.path.join(workdir, "solution" + (".exe" if os.name == "nt" else ""))
    stem = os.path.splitext(os.path.basename(path))[0]
    args = dict(file=path, bin=binary, dir=workdir, stem=stem)
    if "compile" in lang:
        try:
            r = subprocess.run(_fill(lang["compile"], **args), capture_output=True, text=True, timeout=60,
                               creationflags=NO_WINDOW)
        except subprocess.TimeoutExpired:
            return None, Verdict("CE", detail="compiler timed out")
        if r.returncode != 0:
            return None, Verdict("CE", detail=(r.stderr or r.stdout)[-1500:])
    return _fill(lang["run"], **args), None


def same_output(expected, actual):
    """Token comparison: spacing and line breaks do not matter."""
    return expected.split() == actual.split()


def run_test(cmd, stdin_text, time_limit):
    """Returns (code, ms, output) with code in OK, TLE, RE."""
    import time
    start = time.perf_counter()
    try:
        r = subprocess.run(cmd, input=stdin_text, capture_output=True, text=True, timeout=time_limit,
                           creationflags=NO_WINDOW, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return "TLE", int(time_limit * 1000), ""
    except OSError as exc:
        return "RE", 0, str(exc)
    ms = int((time.perf_counter() - start) * 1000)
    if r.returncode != 0:
        return "RE", ms, r.stderr[-800:]
    return "OK", ms, r.stdout


def judge(path, language, tests, time_limit=2.0, progress=None, stop_first=True):
    """Judge against [(input, output)] and return a Verdict, stopping at the first failure."""
    if not os.path.isfile(path):
        return Verdict("NA", detail="File not found: %s" % path)
    with tempfile.TemporaryDirectory(prefix="arena-") as workdir:
        cmd, failure = prepare(os.path.abspath(path), language, workdir)
        if failure:
            return failure
        worst = 0
        for i, (given, expected) in enumerate(tests, 1):
            if progress:
                progress(i, len(tests))
            code, ms, out = run_test(cmd, given, time_limit)
            worst = max(worst, ms)
            if code == "TLE":
                return Verdict("TLE", i, ms)
            if code == "RE":
                return Verdict("RE", i, ms, out)
            if not same_output(expected, out):
                return Verdict("WA", i, ms, "Expected %r, got %r" % (expected[:80], out[:80]) if i == 1 else "")
        return Verdict("AC", None, worst)


TEMPLATES = {
    "Python": 'import sys\n\n\ndef main():\n    data = sys.stdin.read().split()\n    n = int(data[0])\n    print(n)\n\n\nmain()\n',
    "C++": '#include <bits/stdc++.h>\nusing namespace std;\n\nint main() {\n    ios::sync_with_stdio(false);\n    cin.tie(nullptr);\n    int n;\n    cin >> n;\n    cout << n << "\\n";\n}\n',
    "JavaScript": 'const data = require("fs").readFileSync(0, "utf8").split(/\\s+/).filter(Boolean);\nconsole.log(data[0]);\n',
}
