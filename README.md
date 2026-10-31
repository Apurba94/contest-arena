# Contest Arena

Offline programming contests on your own computer. Pick a level and a duration, get a problem set, write
solutions in your usual editor, and submit them to a local judge while the clock runs and simulated rivals
move up the scoreboard.

* **17 original problems** from easy implementation to bitmask DP. Tests come from a seeded generator and a
  reference solution, so they are the same on every computer.
* **Local judge** with accepted, wrong answer, time limit, runtime error and compilation error verdicts. It
  uses whatever is installed: Python, PyPy, C++, C, JavaScript, Rust, Go or Java.
* **Virtual contests** with ICPC scoring (20 minutes per wrong answer), a live timer, and a contest that
  survives closing the program.
* **Simulated rivals** whose solve chances follow Elo ratings. Your final place gives a performance rating.
* **History** of contests and submissions, topic coverage, and your own problems with your own tests.

Run the `.exe`: no install is needed, but you do need a language installed to submit solutions. `--demo`
opens a temporary database with fictional sample data.

## Download

Windows: get the `.exe` from [Releases](https://github.com/Apurba94/contest-arena/releases/latest) and double-click it. No installation or Python is needed.
Windows may show a SmartScreen warning the first time because the program is not code-signed: choose *More info*, then *Run anyway*.

## From source

```bash
python -m contest_arena
python -m unittest discover -s tests -t .
python build_exe.py
```

## Limits

The judge runs your program with a time limit but no memory limit or sandbox, so only submit code you trust.
Rivals are a simulation, so the performance number is a motivating estimate, not an official rating.

## License

MIT
