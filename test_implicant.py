"""
Tests for Stage 1. Run with either:
    python test_implicant.py
    python -m pytest test_implicant.py      (if you have pytest)
"""

from implicant import Implicant


def test_from_minterm():
    imp = Implicant.from_minterm(5, 4)
    assert imp.pattern == "0101"
    assert imp.minterms == {5}
    assert imp.is_combined is False
    assert Implicant.from_minterm(0, 3).pattern == "000"
    assert Implicant.from_minterm(7, 3).pattern == "111"
    assert Implicant.from_minterm(1, 1).pattern == "1"
    try:
        Implicant.from_minterm(16, 4)          # needs 5 bits
        assert False, "should raise ValueError for 16 with 4 vars"
    except ValueError:
        pass


def test_count_ones():
    assert Implicant("0000", {0}).count_ones() == 0
    assert Implicant("0101", {5}).count_ones() == 2
    assert Implicant("01-1", {5, 7}).count_ones() == 2
    assert Implicant("----", range(16)).count_ones() == 0


def test_can_combine():
    a = Implicant("0010", {2})
    assert a.can_combine(Implicant("0110", {6}))
    assert Implicant("0-10", {2, 6}).can_combine(Implicant("0-11", {3, 7}))
    assert not Implicant("0-10", {2, 6}).can_combine(Implicant("00-0", {0, 2}))
    assert not a.can_combine(Implicant("0111", {7}))          # 2 bits differ
    assert not a.can_combine(Implicant("0010", {2}))          # identical
    assert not a.can_combine(Implicant("001", {1}))           # length mismatch
    assert not Implicant("0-0", {0, 2}).can_combine(Implicant("010", {2}))  # '-' vs '1'
    # symmetry
    b = Implicant("1-01", {9, 13})
    c = Implicant("1-11", {11, 15})
    assert b.can_combine(c) == c.can_combine(b) == True


def test_combine():
    a = Implicant("0010", {2})
    b = Implicant("0110", {6})
    ab = a.combine(b)
    assert ab.pattern == "0-10"
    assert ab.minterms == {2, 6}
    assert ab.is_combined is False
    # originals untouched
    assert a.pattern == "0010" and a.minterms == {2}
    assert b.pattern == "0110" and b.minterms == {6}
    # second level
    cd = Implicant("0-11", {3, 7})
    abcd = ab.combine(cd)
    assert abcd.pattern == "0-1-"
    assert abcd.minterms == {2, 3, 6, 7}
    # illegal combine
    try:
        a.combine(Implicant("0111", {7}))
        assert False, "should raise ValueError"
    except ValueError:
        pass


def test_num_literals():
    assert Implicant("0101", {5}).num_literals() == 4
    assert Implicant("01-0", {4, 6}).num_literals() == 3
    assert Implicant("----", range(16)).num_literals() == 0


def test_to_expression():
    v = ["A", "B", "C", "D"]
    assert Implicant("01-0", {4, 6}).to_expression(v) == "A'BD'"
    assert Implicant("-0-0", {0, 2, 8, 10}).to_expression(v) == "B'D'"
    assert Implicant("1111", {15}).to_expression(v) == "ABCD"
    assert Implicant("----", range(16)).to_expression(v) == "1"


def test_equality_and_hash():
    # same cube reached by two different merge paths
    p1 = Implicant("00-0", {0, 2}).combine(Implicant("01-0", {4, 6}))
    p2 = Implicant("0-00", {0, 4}).combine(Implicant("0-10", {2, 6}))
    assert p1.pattern == p2.pattern == "0--0"
    assert p1 == p2
    assert len({p1, p2}) == 1            # set removes the duplicate
    assert Implicant("0101", {5}) != Implicant("0100", {4})
    assert Implicant("0101", {5}) != "0101"   # comparing to a str is just False


def test_mini_pipeline():
    """Group 4-variable minterms by number of ones, then do ONE merge pass
    by hand. This is a preview of what Stage 2 automates."""
    minterms = [0, 1, 2, 5]
    cubes = [Implicant.from_minterm(m, 4) for m in minterms]
    groups = {}
    for c in cubes:
        groups.setdefault(c.count_ones(), []).append(c)
    assert sorted(c.pattern for c in groups[0]) == ["0000"]
    assert sorted(c.pattern for c in groups[1]) == ["0001", "0010"]
    assert sorted(c.pattern for c in groups[2]) == ["0101"]

    merged = set()
    for i in sorted(groups):
        for a in groups.get(i, []):
            for b in groups.get(i + 1, []):
                if a.can_combine(b):
                    merged.add(a.combine(b))
                    a.is_combined = b.is_combined = True
    assert {m.pattern for m in merged} == {"000-", "00-0", "0-01"}
    assert all(c.is_combined for c in cubes)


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
