"""
Tests for Stage 2 (find_prime_implicants). Run with either:
    python test_qm_solver.py
    python -m pytest test_qm_solver.py      (if you have pytest)

Expected signature in qm_solver.py:
    find_prime_implicants(num_vars, minterms, dont_cares) -> collection of Implicant
(a set or a list; a list must not contain the same pattern twice).

Most expected answers come from brute_force_pis() below, which knows nothing
about Quine-McCluskey: it tries every one of the 3^N cubes. It is slow (fine up
to 6 variables) but obviously correct, so it is a fair judge of the fast code.
"""

import itertools
import random
import time

from tests.cases import CASES

try:
    from qm_solver import find_prime_implicants
except ImportError:                      # qm_solver.py still empty
    def find_prime_implicants(num_vars, minterms, dont_cares):
        raise NotImplementedError


# ---------- helpers (not part of the solution) ----------

def cube_minterms(pattern):
    """All minterms covered by a cube, e.g. '-0-0' -> {0, 2, 8, 10}."""
    free = [i for i, c in enumerate(pattern) if c == '-']
    base = int(pattern.replace('-', '0'), 2)
    n = len(pattern)
    result = set()
    for bits in itertools.product((0, 1), repeat=len(free)):
        value = base
        for pos, bit in zip(free, bits):
            value |= bit << (n - 1 - pos)
        result.add(value)
    return result


def brute_force_pis(num_vars, minterms, dont_cares):
    """Reference answer: every implicant of (minterms + don't-cares) that cannot grow."""
    allowed = set(minterms) | set(dont_cares)

    def is_implicant(p):
        return cube_minterms(p) <= allowed

    pis = set()
    for chars in itertools.product('01-', repeat=num_vars):
        p = ''.join(chars)
        if not allowed or not is_implicant(p):
            continue
        bigger = (p[:i] + '-' + p[i + 1:] for i, c in enumerate(p) if c != '-')
        if not any(is_implicant(q) for q in bigger):
            pis.add(p)
    return pis


def run(num_vars, minterms, dont_cares=()):
    """Call the solver and return (patterns, raw result)."""
    result = list(find_prime_implicants(num_vars, list(minterms), list(dont_cares)))
    return {imp.pattern for imp in result}, result


# ---------- tests ----------

def test_main_example():
    pats, _ = run(4, [0, 1, 2, 5, 6, 7, 8, 9, 10, 14], [4, 15])
    assert pats == {'--10', '-0-0', '-00-', '-11-', '0--0', '0-0-', '01--'}, sorted(pats)


def test_no_duplicates():
    # '-0-0' can be built from (0,2)+(8,10) and from (0,8)+(2,10): it must appear once
    _, result = run(4, [0, 1, 2, 5, 6, 7, 8, 9, 10, 14], [4, 15])
    patterns = [imp.pattern for imp in result]
    assert len(patterns) == len(set(patterns)), sorted(patterns)


def test_minterms_match_pattern():
    _, result = run(4, [0, 1, 2, 5, 6, 7, 8, 9, 10, 14], [4, 15])
    for imp in result:
        assert set(imp.minterms) == cube_minterms(imp.pattern), (imp.pattern, sorted(imp.minterms))


def test_nothing_merges():
    m = [1, 2, 4, 7, 8, 11, 13, 14]          # no two differ in exactly one bit
    pats, _ = run(4, m)
    assert pats == {format(x, '04b') for x in m}, sorted(pats)


def test_constant_zero():
    pats, _ = run(4, [])
    assert pats == set(), sorted(pats)


def test_constant_one():
    pats, _ = run(3, range(8))
    assert pats == {'---'}, sorted(pats)


def test_dont_cares_take_part_in_merging():
    pats, _ = run(3, [7], range(7))          # m = 7, d = 0..6  ->  F = 1
    assert pats == {'---'}, sorted(pats)


def test_single_variable():
    assert run(1, [1])[0] == {'1'}
    assert run(1, [0, 1])[0] == {'-'}


def test_golden_cases():
    for case in CASES:
        n = len(case["vars"])
        pats, _ = run(n, case["minterms"], case["dont_cares"])
        expected = brute_force_pis(n, case["minterms"], case["dont_cares"])
        assert pats == expected, (case["name"], "missing", sorted(expected - pats),
                                  "extra", sorted(pats - expected))
        assert case["expected_epis"] <= pats, (case["name"], "an EPI is not a PI")


def test_random_small_functions():
    rng = random.Random(2104)
    for _ in range(150):
        n = rng.randint(2, 5)
        rows = list(range(2 ** n))
        rng.shuffle(rows)
        k1 = rng.randint(0, len(rows))
        k2 = rng.randint(k1, len(rows))
        m, d = rows[:k1], rows[k1:k2]
        pats, _ = run(n, m, d)
        assert pats == brute_force_pis(n, m, d), (n, sorted(m), sorted(d))


def test_speed_10_variables():
    rng = random.Random(10)
    m = [x for x in range(2 ** 10) if rng.random() < 0.5]
    start = time.perf_counter()
    run(10, m)
    elapsed = time.perf_counter() - start
    assert elapsed < 1.0, f"took {elapsed:.2f} s (target: under 1 s)"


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
