"""Exact and simple statistics, stdlib only."""
import random
from math import comb, sqrt


def clopper_pearson(k, n, alpha=0.05):
    """Exact two sided interval for a proportion."""
    def cdf(j, p):
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(j + 1))

    def root(keep_low):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if keep_low(mid) else (lo, mid)
        return lo
    low = 0.0 if k == 0 else root(lambda p: 1 - cdf(k - 1, p) < alpha / 2)
    high = 1.0 if k == n else root(lambda p: cdf(k, p) > alpha / 2)
    return low, high


def mcnemar_exact(b, c):
    """Two sided exact p for paired yes/no outcomes. b and c count the pairs that disagree in each direction."""
    d = b + c
    if d == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(d, i) for i in range(min(b, c) + 1)) * 0.5 ** d)


def paired_diff_ci(pairs, seed=0, draws=10000, alpha=0.05):
    """pairs: list of (x, y) with 0/1 values. Returns mean(x) - mean(y) and a percentile bootstrap interval."""
    n = len(pairs)
    rng = random.Random(seed)
    est = sum(x - y for x, y in pairs) / n
    sims = sorted(sum(x - y for x, y in (pairs[rng.randrange(n)] for _ in range(n))) / n for _ in range(draws))
    return est, sims[int(draws * alpha / 2)], sims[int(draws * (1 - alpha / 2)) - 1]


def wilson(k, n, z=1.959964):
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return mid - half, mid + half


def newcombe_diff(k1, n1, k2, n2):
    """Difference of two independent proportions p1 - p2 with Newcombe's hybrid score interval."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return d, d - sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def cluster_diff_ci(clusters, seed=0, draws=2000, alpha=0.05):
    """clusters: list of lists of (x, y) pairs that share something (here: the donor of an appended disclosure).
    Returns mean(x) - mean(y) and a percentile bootstrap interval that resamples whole clusters."""
    rng = random.Random(seed)
    sums = [(sum(x - y for x, y in c), len(c)) for c in clusters]
    est = sum(s for s, _ in sums) / sum(n for _, n in sums)
    sims = []
    for _ in range(draws):
        pick = [sums[rng.randrange(len(sums))] for _ in sums]
        sims.append(sum(s for s, _ in pick) / sum(n for _, n in pick))
    sims.sort()
    return est, sims[int(draws * alpha / 2)], sims[int(draws * (1 - alpha / 2)) - 1]


def holm(pvalues):
    """Holm adjusted p values, in the order given."""
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    out, running = [0.0] * len(pvalues), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvalues) - rank) * pvalues[i]))
        out[i] = running
    return out
