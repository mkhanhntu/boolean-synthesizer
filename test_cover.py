"""
Tests for Stage 3: Step 4 (find_min_cover), Step 5 (minimize)
and Step 7 (greedy_cover, remove_redundant, node budget, proven_optimal). Run with either:
    python test_cover.py
    python -m pytest test_cover.py      (if you have pytest)

Expected signature in qm_solver.py (from Step 7 on):
    find_min_cover(chart, node_budget=200_000) -> (cover, proven_optimal)
where chart is {minterm: set of Implicant that cover it}, as build_chart makes,
cover is a collection of Implicant, and proven_optimal is True when the search
finished inside the budget. With enough budget, cover must be the cheapest set
of PIs that covers every minterm in the chart.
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
try:
    from qm_solver import greedy_cover
except ImportError:                      # not written yet
    def greedy_cover(chart):
        raise NotImplementedError
try:
    from qm_solver import remove_redundant
except ImportError:                      # not written yet
    def remove_redundant(cover, minterms):
        raise NotImplementedError


# ---------- helpers (not part of the solution) ----------

def make_chart(num_vars, minterms, dont_cares=()):
    """{minterm: set of PIs covering it}, real minterms only."""
    pis = find_prime_implicants(num_vars, list(minterms), list(dont_cares))
    return {m: {pi for pi in pis if m in pi.minterms} for m in minterms}


def cost(patterns):
    """(terms, literals) of a set of patterns such as {'01--', '--10'}."""
    return (len(patterns), sum(len(p) - p.count('-') for p in patterns))


def run(chart, **kwargs):
    """Call the solver and return the set of chosen patterns."""
    result = find_min_cover(chart, **kwargs)
    assert isinstance(result, tuple) and len(result) == 2, \
        "find_min_cover should return (cover, proven_optimal)"
    cover, _ = result
    return {pi.pattern for pi in cover}


def has_redundant_term(chart, patterns):
    """True if some term could be dropped and the rest would still cover the chart."""
    by_pattern = {pi.pattern: pi for pis in chart.values() for pi in pis}
    for p in patterns:
        others = [by_pattern[q] for q in patterns if q != p]
        covered = set().union(*(pi.minterms for pi in others)) if others else set()
        if set(chart) <= covered:
            return True
    return False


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




# ---------- Step 7: scaling ----------
# Expected in qm_solver.py:
#   greedy_cover(chart)               -> set of Implicant (fast, valid, maybe not minimal)
#   remove_redundant(cover, minterms) -> set of Implicant with no term the others cover
#   find_min_cover(chart, node_budget=200_000) -> (cover, proven_optimal)
#   minimize(...) result also has the key "proven_optimal"

def by_pattern(chart):
    return {pi.pattern: pi for pis in chart.values() for pi in pis}


def test_greedy_empty_chart():
    assert set(greedy_cover({})) == set()


def test_greedy_is_a_cover():
    for case in CASES:
        n = len(case["vars"])
        chart = make_chart(n, case["minterms"], case["dont_cares"])
        pats = {pi.pattern for pi in greedy_cover(chart)}
        check_is_cover(chart, pats)


def test_greedy_falls_into_the_trap():
    # Why Step 4 exists: greedy is valid but not minimal on case 4
    chart = make_chart(4, [3, 6, 7, 8, 10, 11, 12, 13, 15])
    pats = {pi.pattern for pi in greedy_cover(chart)}
    check_is_cover(chart, pats)
    assert cost(pats) >= (4, 11), cost(pats)


def test_remove_redundant_drops_spare_term():
    chart = make_chart(4, [0, 1, 2, 5, 6, 7, 8, 9, 10, 14], [4, 15])
    pis = by_pattern(chart)
    padded = {pis['-00-'], pis['01--'], pis['--10'], pis['-0-0']}   # -0-0 is spare
    pats = {pi.pattern for pi in remove_redundant(padded, set(chart))}
    assert pats == {'-00-', '01--', '--10'}, sorted(pats)


def test_remove_redundant_keeps_needed_terms():
    chart = make_chart(4, [0, 1, 2, 5, 6, 7, 8, 9, 10, 14], [4, 15])
    pis = by_pattern(chart)
    cover = {pis['-00-'], pis['01--'], pis['--10']}
    pats = {pi.pattern for pi in remove_redundant(cover, set(chart))}
    assert pats == {'-00-', '01--', '--10'}, sorted(pats)


def test_remove_redundant_random():
    rng = random.Random(2107)
    for _ in range(60):
        n = rng.randint(3, 5)
        m = [x for x in range(2 ** n) if rng.random() < 0.5]
        chart = make_chart(n, m)
        everything = {pi for pis in chart.values() for pi in pis}     # all PIs: very redundant
        pats = {pi.pattern for pi in remove_redundant(everything, set(chart))}
        check_is_cover(chart, pats)
        assert not has_redundant_term(chart, pats), (n, sorted(m), sorted(pats))


def test_proven_optimal_on_small_charts():
    chart = make_chart(4, [3, 6, 7, 8, 10, 11, 12, 13, 15])
    cover, proven = find_min_cover(chart)
    assert proven is True, proven


def test_tiny_budget_still_gives_a_good_cover():
    # With a budget of 1 node the search cannot finish: proven_optimal must be False,
    # but the cover must still be valid, no worse than greedy and without spare terms
    chart = make_chart(4, [3, 6, 7, 8, 10, 11, 12, 13, 15])
    cover, proven = find_min_cover(chart, node_budget=1)
    pats = {pi.pattern for pi in cover}
    assert proven is False, proven
    check_is_cover(chart, pats)
    assert not has_redundant_term(chart, pats), sorted(pats)
    greedy = {pi.pattern for pi in greedy_cover(chart)}
    assert cost(pats) <= cost(greedy), (cost(pats), cost(greedy))


def test_minimize_reports_proven_optimal():
    for case in CASES:
        n = len(case["vars"])
        r = solve(n, case["minterms"], case["dont_cares"])
        assert r.get("proven_optimal") is True, (case["name"], r.get("proven_optimal"))


def test_speed_8_variables():
    import time
    rng = random.Random(8)
    m = [x for x in range(2 ** 8) if rng.random() < 0.5]
    start = time.perf_counter()
    r = solve(8, m)
    elapsed = time.perf_counter() - start
    chart = make_chart(8, m)
    pats = {pi.pattern for pi in r["cover"]}
    check_is_cover(chart, pats)
    assert not has_redundant_term(chart, pats), "spare term in the cover"
    assert elapsed < 5.0, f"took {elapsed:.2f} s (target: under 5 s)"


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
