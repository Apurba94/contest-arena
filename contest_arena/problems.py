"""The built-in problem set. Statements are original to this program. Tests come from a seeded generator and a
reference solution, so the same tests are produced on every computer."""
import heapq
import random
from bisect import bisect_left
from collections import deque


class Problem:
    def __init__(self, pid, title, rating, tags, statement, sample, gen, solve, sizes=(5, 20, 100, 1000), tl=2.0):
        self.id, self.title, self.rating, self.tags, self.statement = pid, title, rating, tags, statement
        self.sample, self.gen, self.solve, self.sizes, self.tl = sample, gen, solve, sizes, tl

    def tests(self):
        """[(input, output)]: the sample first, then generated tests of growing size."""
        out = [(self.sample, self.solve(self.sample))]
        rng = random.Random(self.id)
        for size in self.sizes:
            for _ in range(2):
                text = self.gen(rng, size)
                out.append((text, self.solve(text)))
        return out

    def full_text(self):
        return "%s\n\nSample input\n%s\nSample output\n%s\n" % (self.statement, self.sample.rstrip("\n"),
                                                                self.solve(self.sample).rstrip("\n"))


def _ints(text):
    return list(map(int, text.split()))


# ---- solutions and generators ----
def s_even(t):
    v = _ints(t)
    return "%d\n" % sum(x for x in v[1:v[0] + 1] if x % 2 == 0)


def g_array(rng, n, lo=-1000, hi=1000):
    return "%d\n%s\n" % (n, " ".join(str(rng.randint(lo, hi)) for _ in range(n)))


def s_run(t):
    v = _ints(t)
    a = v[1:v[0] + 1]
    best = cur = 1
    for x, y in zip(a, a[1:]):
        cur = cur + 1 if x == y else 1
        best = max(best, cur)
    return "%d\n" % best


def g_runs(rng, n):
    return g_array(rng, n, 1, 3)


def s_paren(t):
    bal = add = 0
    for c in t.split()[0]:
        if c == "(":
            bal += 1
        elif bal:
            bal -= 1
        else:
            add += 1
    return "%d\n" % (add + bal)


def g_paren(rng, n):
    return "".join(rng.choice("()") for _ in range(n)) + "\n"


def s_pairs(t):
    v = _ints(t)
    n, k, seen, count = v[0], v[1], {}, 0
    for x in v[2:2 + n]:
        count += seen.get(k - x, 0)
        seen[x] = seen.get(x, 0) + 1
    return "%d\n" % count


def g_pairs(rng, n):
    return "%d %d\n%s\n" % (n, rng.randint(-20, 20), " ".join(str(rng.randint(-20, 20)) for _ in range(n)))


def s_window(t):
    v = _ints(t)
    n, k = v[0], v[1]
    a = v[2:2 + n]
    cur = sum(a[:k])
    best = cur
    for i in range(k, n):
        cur += a[i] - a[i - k]
        best = max(best, cur)
    return "%d\n" % best


def g_window(rng, n):
    return "%d %d\n%s\n" % (n, rng.randint(1, n), " ".join(str(rng.randint(-1000, 1000)) for _ in range(n)))


def s_ranges(t):
    v = _ints(t)
    n, q = v[0], v[1]
    pre = [0]
    for x in v[2:2 + n]:
        pre.append(pre[-1] + x)
    out = []
    for i in range(q):
        l, r = v[2 + n + 2 * i], v[3 + n + 2 * i]
        out.append(pre[r] - pre[l - 1])
    return "\n".join(map(str, out)) + "\n"


def g_ranges(rng, n):
    q = n
    qs = []
    for _ in range(q):
        l = rng.randint(1, n)
        qs.append("%d %d" % (l, rng.randint(l, n)))
    return "%d %d\n%s\n%s\n" % (n, q, " ".join(str(rng.randint(-1000, 1000)) for _ in range(n)), "\n".join(qs))


def s_islands(t):
    lines = t.split()
    h, w = int(lines[0]), int(lines[1])
    g = [list(r) for r in lines[2:2 + h]]
    count = 0
    for i in range(h):
        for j in range(w):
            if g[i][j] == "#":
                count += 1
                st = [(i, j)]
                g[i][j] = "."
                while st:
                    a, b = st.pop()
                    for x, y in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                        if 0 <= x < h and 0 <= y < w and g[x][y] == "#":
                            g[x][y] = "."
                            st.append((x, y))
    return "%d\n" % count


def g_islands(rng, n):
    h, w = max(1, n // 5), max(1, n // 5)
    return "%d %d\n%s\n" % (h, w, "\n".join("".join(rng.choice("#..") for _ in range(w)) for _ in range(h)))


def s_hops(t):
    v = _ints(t)
    n, m = v[0], v[1]
    adj = [[] for _ in range(n + 1)]
    for i in range(m):
        a, b = v[2 + 2 * i], v[3 + 2 * i]
        adj[a].append(b)
        adj[b].append(a)
    dist = [-1] * (n + 1)
    dist[1] = 0
    q = deque([1])
    while q:
        u = q.popleft()
        for w in adj[u]:
            if dist[w] < 0:
                dist[w] = dist[u] + 1
                q.append(w)
    return "%d\n" % dist[n]


def g_graph(rng, n, weighted=False):
    n = max(2, n)
    m = rng.randint(n // 2, n * 2)
    rows = []
    for _ in range(m):
        a, b = rng.randint(1, n), rng.randint(1, n)
        rows.append("%d %d %d" % (a, b, rng.randint(1, 100)) if weighted else "%d %d" % (a, b))
    return "%d %d\n%s\n" % (n, m, "\n".join(rows))


def s_knap(t):
    v = _ints(t)
    n, cap = v[0], v[1]
    dp = [0] * (cap + 1)
    for i in range(n):
        w, val = v[2 + 2 * i], v[3 + 2 * i]
        for c in range(cap, w - 1, -1):
            dp[c] = max(dp[c], dp[c - w] + val)
    return "%d\n" % dp[cap]


def g_knap(rng, n):
    n = min(n, 100)
    return "%d %d\n%s\n" % (n, 500, "\n".join("%d %d" % (rng.randint(1, 100), rng.randint(1, 100)) for _ in range(n)))


def s_lis(t):
    v = _ints(t)
    tails = []
    for x in v[1:v[0] + 1]:
        i = bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
    return "%d\n" % len(tails)


def s_route(t):
    v = _ints(t)
    n, m = v[0], v[1]
    adj = [[] for _ in range(n + 1)]
    for i in range(m):
        a, b, w = v[2 + 3 * i], v[3 + 3 * i], v[4 + 3 * i]
        adj[a].append((b, w))
    dist = [None] * (n + 1)
    dist[1] = 0
    h = [(0, 1)]
    while h:
        d, u = heapq.heappop(h)
        if d > dist[u]:
            continue
        for w, c in adj[u]:
            if dist[w] is None or d + c < dist[w]:
                dist[w] = d + c
                heapq.heappush(h, (d + c, w))
    return "%d\n" % (dist[n] if dist[n] is not None else -1)


def s_groups(t):
    v = _ints(t)
    n, q = v[0], v[1]
    p = list(range(n + 1))

    def find(x):
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x
    out, i = [], 2
    for _ in range(q):
        kind, a, b = v[i], v[i + 1], v[i + 2]
        i += 3
        if kind == 1:
            p[find(a)] = find(b)
        else:
            out.append("YES" if find(a) == find(b) else "NO")
    return "\n".join(out) + ("\n" if out else "")


def g_groups(rng, n):
    n = max(2, n)
    q = n
    rows = ["%d %d %d" % (1 if i == 0 else rng.randint(1, 2), rng.randint(1, n), rng.randint(1, n)) for i in range(q)]
    rows[-1] = "2 " + rows[-1].split(" ", 1)[1]
    return "%d %d\n%s\n" % (n, q, "\n".join(rows))


def s_mst(t):
    v = _ints(t)
    n, m = v[0], v[1]
    edges = sorted((v[4 + 3 * i], v[2 + 3 * i], v[3 + 3 * i]) for i in range(m))
    p = list(range(n + 1))

    def find(x):
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x
    total = used = 0
    for w, a, b in edges:
        ra, rb = find(a), find(b)
        if ra != rb:
            p[ra] = rb
            total += w
            used += 1
    return "%d\n" % (total if used == n - 1 else -1)


def s_powers(t):
    n, k, mod = _ints(t)
    return "%d\n" % (sum(pow(i, k, mod) for i in range(1, n + 1)) % mod)


def g_powers(rng, n):
    return "%d %d %d\n" % (n, rng.randint(1, 10 ** 9), rng.choice([1000000007, 998244353, 10007]))


def s_stab(t):
    v = _ints(t)
    iv = sorted((v[2 + 2 * i], v[1 + 2 * i]) for i in range(v[0]))
    last, count = None, 0
    for r, l in iv:
        if last is None or l > last:
            last, count = r, count + 1
    return "%d\n" % count


def g_stab(rng, n):
    rows = []
    for _ in range(n):
        a = rng.randint(1, 10 * n)
        rows.append("%d %d" % (a, a + rng.randint(0, 20)))
    return "%d\n%s\n" % (n, "\n".join(rows))


def s_xor(t):
    v = _ints(t)
    n, x = v[0], v[1]
    dp = [0] * 1024
    dp[0] = 1
    mod = 10 ** 9 + 7
    for a in v[2:2 + n]:
        new = dp[:]
        for s in range(1024):
            if dp[s]:
                new[s ^ a] = (new[s ^ a] + dp[s]) % mod
        dp = new
    return "%d\n" % dp[x]


def g_xor(rng, n):
    n = min(n, 200)
    return "%d %d\n%s\n" % (n, rng.randint(0, 1023), " ".join(str(rng.randint(0, 1023)) for _ in range(n)))


def s_edit(t):
    a, b = t.split()
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return "%d\n" % prev[-1]


def g_edit(rng, n):
    n = min(n, 800)
    return "%s\n%s\n" % ("".join(rng.choice("abc") for _ in range(n)), "".join(rng.choice("abc") for _ in range(max(1, n - rng.randint(0, 5)))))


def _p(*args, **kw):
    return Problem(*args, **kw)


PROBLEMS = [
    _p("A1", "Even Ledger", 800, ["implementation"],
       "A ledger holds n integers. Print the sum of the even ones (zero is even, negative numbers count).\n\n"
       "Input: n (1 <= n <= 200000), then n integers of absolute value at most 1000.\nOutput: one integer.",
       "5\n1 2 3 4 -6\n", g_array, s_even),
    _p("A2", "Flat Stretch", 900, ["implementation"],
       "A road profile is a list of n heights. Find the length of the longest stretch of adjacent equal heights.\n\n"
       "Input: n (1 <= n <= 200000), then n integers.\nOutput: one integer.",
       "7\n3 3 1 1 1 2 2\n", g_runs, s_run),
    _p("A3", "Bracket Mender", 1100, ["greedy", "strings"],
       "You may insert brackets anywhere in a string of '(' and ')'. Print the fewest insertions that make it balanced.\n\n"
       "Input: one string of length 1 to 200000.\nOutput: one integer.",
       "())(\n", g_paren, s_paren),
    _p("A4", "Sliding Harvest", 1100, ["sliding window"],
       "Choose k consecutive plots out of n to maximise the total yield. Yields can be negative.\n\n"
       "Input: n and k (1 <= k <= n <= 200000), then n integers.\nOutput: the largest total.",
       "5 2\n1 -2 5 3 -1\n", g_window, s_window),
    _p("B1", "Matching Pairs", 1200, ["hashing"],
       "Count pairs of positions i < j with a[i] + a[j] = k.\n\n"
       "Input: n and k (1 <= n <= 200000), then n integers.\nOutput: the number of pairs.",
       "4 5\n2 3 3 2\n", g_pairs, s_pairs),
    _p("B2", "Ledger Queries", 1200, ["prefix sums"],
       "Answer q questions: what is the sum of positions l to r (1-based, inclusive)?\n\n"
       "Input: n and q (1 <= n, q <= 100000), n integers, then q lines 'l r'.\nOutput: one sum per question.",
       "4 2\n1 2 3 4\n1 2\n2 4\n", g_ranges, s_ranges),
    _p("B3", "Island Census", 1300, ["graphs", "dfs"],
       "A map uses '#' for land and '.' for water. Land cells sharing a side belong to one island. Count the islands.\n\n"
       "Input: h and w (1 <= h, w <= 200), then h rows of w characters.\nOutput: the number of islands.",
       "3 4\n##..\n..#.\n#..#\n", g_islands, s_islands),
    _p("B4", "Power Tower Sum", 1400, ["math", "fast exponentiation"],
       "Compute 1^k + 2^k + ... + n^k modulo mod.\n\n"
       "Input: n k mod (1 <= n <= 1000, 1 <= k <= 10^9, 2 <= mod <= 2*10^9).\nOutput: one integer.",
       "3 2 100\n", g_powers, s_powers),
    _p("C1", "Fewest Hops", 1400, ["graphs", "bfs"],
       "An undirected network has n stations and m links. Print the fewest links from station 1 to station n, or -1.\n\n"
       "Input: n and m (2 <= n <= 100000, 1 <= m <= 200000), then m lines 'a b'.\nOutput: one integer.",
       "4 3\n1 2\n2 3\n3 4\n", g_graph, s_hops),
    _p("C2", "Friend Circles", 1500, ["disjoint sets"],
       "Process q operations. '1 a b' makes a and b friends (friendship is transitive). '2 a b' asks whether they are "
       "in one circle.\n\nInput: n and q, then q operations.\nOutput: YES or NO for each question.",
       "3 3\n1 1 2\n2 1 2\n2 1 3\n", g_groups, s_groups),
    _p("C3", "Backpack Budget", 1500, ["dp", "knapsack"],
       "Choose items with total weight at most W to maximise total value. Each item can be taken once.\n\n"
       "Input: n and W (1 <= n <= 100, 1 <= W <= 1000), then n lines 'weight value'.\nOutput: the best value.",
       "3 5\n2 3\n3 4\n4 5\n", g_knap, s_knap),
    _p("C4", "Rising Subsequence", 1600, ["dp", "binary search"],
       "Print the length of the longest strictly increasing subsequence.\n\n"
       "Input: n (1 <= n <= 200000), then n integers.\nOutput: one integer.",
       "6\n5 1 4 2 3 6\n", g_array, s_lis),
    _p("D1", "Fewest Marks", 1600, ["greedy", "intervals"],
       "Place the fewest marks on a line so that every closed interval [l, r] contains a mark.\n\n"
       "Input: n (1 <= n <= 200000), then n lines 'l r'.\nOutput: one integer.",
       "3\n1 3\n2 5\n6 7\n", g_stab, s_stab),
    _p("D2", "Cheapest Route", 1700, ["graphs", "shortest paths"],
       "A directed road map has n towns and m roads with positive costs. Print the cheapest cost from 1 to n, or -1.\n\n"
       "Input: n and m, then m lines 'a b cost'.\nOutput: one integer.",
       "3 3\n1 2 4\n2 3 1\n1 3 9\n", lambda r, n: g_graph(r, n, True), s_route),
    _p("D3", "Wire the Campus", 1700, ["graphs", "mst"],
       "Connect all n buildings with the cheapest set of possible cables. Print the total, or -1 if impossible.\n\n"
       "Input: n and m, then m lines 'a b cost'.\nOutput: one integer.",
       "3 3\n1 2 4\n2 3 1\n1 3 3\n", lambda r, n: g_graph(r, n, True), s_mst),
    _p("D4", "Edit Trail", 1800, ["dp", "strings"],
       "Print the fewest single-character insertions, deletions or replacements that turn string a into string b.\n\n"
       "Input: two words of length up to 800.\nOutput: one integer.",
       "kitten\nsitting\n", g_edit, s_edit, sizes=(5, 20, 100, 300)),
    _p("E1", "Xor Subsets", 1900, ["dp", "bitmasks"],
       "Count subsets whose xor equals x, modulo 1000000007. The empty subset has xor 0.\n\n"
       "Input: n and x (1 <= n <= 200, 0 <= x <= 1023), then n integers from 0 to 1023.\nOutput: one integer.",
       "3 3\n1 2 3\n", g_xor, s_xor),
]
BY_ID = {p.id: p for p in PROBLEMS}
