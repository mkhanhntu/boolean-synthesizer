"""
Tests for Stage 3, Step 4 (find_min_cover) and Step 5 (minimize). Run with either:
    python test_cover.py
    python -m pytest test_cover.py      (if you have pytest)

Expected signature in qm_solver.py:
    find_min_cover(chart) -> collection of Implicant (a set or a list)
where chart is {minterm: set of Implicant that cover it}, as build_chart makes.
It must return the cheapest set of PIs that covers every minterm in the chart.
Cost is (number of terms, number of literals), compared left to right.

The expected answers come from brute_force_cover() below, which tries every
group of PIs from the smallest size upwards. It is slow but obviously correct.
These tests build the chart themselves, so they do not depend on your
build_chart or find_essential.
"""

import itertools
import random

from tests.cases import CASES

from qm_solver import find_prime_implicants
try:
    from qm_solver import find_min_cover
except ImportError:                      # not written yet
    def find_min_cover(chart):
        raise NotImplementedError
try:
    from qm_solver import minimize
except ImportError:                      # not written yet
    def minimize(num_vars, minterms, dont_cares):
        raise NotImplementedError


# ---------- helpers (not part of the solution) ----------

def make_chart(num_vars, minterms, dont_cares=()):
    """{minterm: set of PIs covering it}, real minterms only."""
    pis = find_prime_implicants(num_vars, list(minterms), list(dont_cares))
    return {m: {pi for pi in pis if m in pi.minterms} for m in minterms}


def cost(patterns):
    """(terms, literals) of a set of patterns such as {'01--', '--10'}."""
    return (len(patterns), sum(len(p) - p.count('-') for p in patterns))


def run(chart):
    """Call the solver and return the set of chosen patterns."""
    return {pi.pattern for pi in find_min_cover(chart)}


def check_is_cover(chart, patterns):
    by_pattern = {pi.pattern: pi for pis in chart.values() for pi in pis}
    for p in patterns:
        assert p in by_pattern, f"{p} is not a PI from the chart"
    covered = set().union(*(by_pattern[p].minterms for p in patterns))
    missing = set(chart) - covered
    assert not missing, f"minterms {sorted(missing)} are not covered"


def brute_force_cover(chart):
    """Reference answer: cheapest cover found by trying every group of PIs."""
    if not chart:
        return set()
    pis = sorted({pi for pis in chart.values() for pi in pis}, key=lambda p: p.pattern)
    for size in range(1, len(pis) + 1):
        best = None
        for group in itertools.combinations(pis, size):
            covered = set().union(*(pi.minterms for pi in group))
            if set(chart) <= covered:
                pats = {pi.pattern for pi in group}
                if best is None or cost(pats) < cost(best):
                    best = pats
        if best is not None:          # fewest terms found; literals already minimised
            return best


# ---------- tests ----------

def test_empty_chart():
    # F = 0: nothing to cover, so the cover is empty
    assert run({}) == set()


def test_main_example_full_chart():
    chart = make_chart(4, [0, 1, 2, 5, 6, 7, 8, 9, 10, 14], [4, 15])
    pats = run(chart)
    assert pats == {'-00-', '01--', '--10'}, sorted(pats)      # B'C' + A'B + CD'


def test_main_example_after_epis():
    # The chart minimize() passes on: the EPI -00- and its minterms already removed
    chart = make_chart(4, [0, 1, 2, 5, 6, 7, 8, 9, 10, 14], [4, 15])
    for m in (0, 1, 8, 9):
        del chart[m]
    pats = run(chart)
    assert pats == {'01--', '--10'}, sorted(pats)


def test_result_is_a_cover():
    chart = make_chart(4, [0, 1, 2, 5, 6, 7, 8, 9, 10, 14], [4, 15])
    check_is_cover(chart, run(chart))


def test_chart_is_not_changed():
    # find_min_cover must not delete minterms or PIs from the caller's chart
    chart = make_chart(4, [0, 1, 2, 5, 6, 7, 8, 9, 10, 14], [4, 15])
    before = {m: {pi.pattern for pi in pis} for m, pis in chart.items()}
    run(chart)
    after = {m: {pi.pattern for pi in pis} for m, pis in chart.items()}
    assert before == after, "the chart was modified"


def test_cyclic_chart():
    # No EPIs at all: every minterm has two choices
    chart = make_chart(3, [0, 1, 2, 5, 6, 7])
    pats = run(chart)
    assert cost(pats) == (3, 6), (sorted(pats), cost(pats))
    check_is_cover(chart, pats)


def test_greedy_trap():
    # "Take the PI covering the most minterms" gives 5 terms here; the minimum is 4
    chart = make_chart(4, [3, 6, 7, 8, 10, 11, 12, 13, 15])
    pats = run(chart)
    assert cost(pats) == (4, 11), (sorted(pats), cost(pats))


def test_fewer_literals_break_ties():
    # Two covers with 2 terms: '1--' + '-1-' (2 literals) beats '1--' + '01-' (3 literals)
    a, b, c = ('1--', {4, 5, 6, 7}), ('-1-', {2, 3, 6, 7}), ('01-', {2, 3})
    pis = {p: pi for p, pi in ((p, _imp(p, ms)) for p, ms in (a, b, c))}
    chart = {2: {pis['-1-'], pis['01-']}, 3: {pis['-1-'], pis['01-']},
             4: {pis['1--']}, 5: {pis['1--']}}
    pats = run(chart)
    assert pats == {'1--', '-1-'}, sorted(pats)


def test_golden_cases():
    for case in CASES:
        n = len(case["vars"])
        chart = make_chart(n, case["minterms"], case["dont_cares"])
        pats = run(chart)
        assert cost(pats) == case["expected_cost"], (case["name"], sorted(pats), cost(pats))
        assert pats in case["expected_sops"], (case["name"], sorted(pats))


def test_random_against_brute_force():
    rng = random.Random(2105)
    for _ in range(120):
        n = rng.randint(2, 4)
        rows = list(range(2 ** n))
        rng.shuffle(rows)
        k1 = rng.randint(0, len(rows))
        k2 = rng.randint(k1, len(rows))
        m, d = rows[:k1], rows[k1:k2]
        chart = make_chart(n, m, d)
        pats = run(chart)
        check_is_cover(chart, pats)
        expected = brute_force_cover(chart)
        assert cost(pats) == cost(expected), (n, sorted(m), sorted(d), sorted(pats), sorted(expected))


# ---------- Step 5: minimize() ----------
# Expected: minimize(num_vars, minterms, dont_cares) returns a dict with keys
#   "prime_implicants", "essential", "cover"  (collections of Implicant;
#                                              "cover" a list sorted by pattern)
#   "cost", "cost_before"                     ((terms, literals) tuples)

def solve(num_vars, minterms, dont_cares=()):
    return minimize(num_vars, list(minterms), list(dont_cares))


def pats_of(implicants):
    return {pi.pattern for pi in implicants}


def test_minimize_main_example():
    r = solve(4, [0, 1, 2, 5, 6, 7, 8, 9, 10, 14], [4, 15])
    assert isinstance(r, dict), f"minimize() should return a dict, got {type(r).__name__}"
    assert len(r["prime_implicants"]) == 7
    assert pats_of(r["essential"]) == {'-00-'}, sorted(pats_of(r["essential"]))
    assert pats_of(r["cover"]) == {'-00-', '01--', '--10'}, sorted(pats_of(r["cover"]))
    assert r["cost"] == (3, 6), r["cost"]
    assert r["cost_before"] == (10, 40), r["cost_before"]       # 10 minterms x 4 literals


def test_minimize_cover_order_is_stable():
    # A set of Implicant comes out in a different order on every run, which would
    # make the SOP and the .sv file change from run to run: return a sorted list
    r = solve(4, [0, 1, 2, 5, 6, 7, 8, 9, 10, 14], [4, 15])
    patterns = [pi.pattern for pi in r["cover"]]
    assert isinstance(r["cover"], list), "cover should be a list"
    assert patterns == sorted(patterns), patterns


def test_minimize_constant_zero():
    r = solve(4, [])
    assert r["cover"] == [] and r["cost"] == (0, 0) and r["cost_before"] == (0, 0), r


def test_minimize_constant_one():
    r = solve(3, range(8))
    assert pats_of(r["cover"]) == {'---'}, sorted(pats_of(r["cover"]))
    assert r["cost"] == (1, 0) and r["cost_before"] == (8, 24), (r["cost"], r["cost_before"])


def test_minimize_golden_cases():
    for case in CASES:
        n = len(case["vars"])
        r = solve(n, case["minterms"], case["dont_cares"])
        cover = pats_of(r["cover"])
        assert r["cost"] == case["expected_cost"], (case["name"], sorted(cover), r["cost"])
        assert r["cost"] == cost(cover), (case["name"], "cost does not match the cover")
        assert cover in case["expected_sops"], (case["name"], sorted(cover))
        assert pats_of(r["essential"]) == case["expected_epis"], (case["name"], sorted(pats_of(r["essential"])))


def test_minimize_random_against_brute_force():
    rng = random.Random(2106)
    for _ in range(120):
        n = rng.randint(2, 4)
        rows = list(range(2 ** n))
        rng.shuffle(rows)
        k1 = rng.randint(0, len(rows))
        k2 = rng.randint(k1, len(rows))
        m, d = rows[:k1], rows[k1:k2]
        r = solve(n, m, d)
        chart = make_chart(n, m, d)
        check_is_cover(chart, pats_of(r["cover"]))
        expected = brute_force_cover(chart)
        assert r["cost"] == cost(expected), (n, sorted(m), sorted(d), r["cost"], cost(expected))



def _imp(pattern, minterms):
    from implicant import Implicant
    return Implicant(pattern, minterms)


if __name__ == "__main__":
    tests = [(n, f) for n, f in globals().items() if n.startswith("test_") and callable(f)]
    passed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"PASS  {name}")
            passed += 1
        except NotImplementedError:
            print(f"TODO  {name}  (not implemented yet)")
        except AssertionError as e:
            print(f"FAIL  {name}  {e}")
        except Exception as e:
            print(f"ERROR {name}  {type(e).__name__}: {e}")
    print(f"\n{passed}/{len(tests)} tests passed")
