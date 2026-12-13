"""
Stage 2 of the Quine-McCluskey minimizer: find all prime implicants.
"""

from implicant import Implicant


def _group_by_ones(implicants):
    """Return {number of 1s: set of implicants}."""
    groups = {}
    for implicant in implicants:
        groups.setdefault(implicant.count_ones(), set()).add(implicant)
    return groups


def find_prime_implicants(num_vars, minterms, dont_cares):
    """
    Find all prime implicants of a function with Quine-McCluskey.

    num_vars:   number of input variables (the first variable is the MSB)
    minterms:   rows where F = 1 (any iterable of ints)
    dont_cares: rows where F is unspecified (used for merging only)

    Returns a list of Implicant, sorted by pattern.
    Example: 4 vars, m = 0,1,2,5,6,7,8,9,10,14, d = 4,15 -> 7 PIs
    """
    rows = set(minterms) | set(dont_cares)
    groups = _group_by_ones(Implicant.from_minterm(m, num_vars) for m in rows)

    prime_implicants = set()
    while groups:
        merged = set()      # cubes built in this round
        marked = set()      # cubes that took part in a merge
        for ones, group in groups.items():
            for implicant1 in group:
                for implicant2 in groups.get(ones + 1, ()):
                    if implicant1.can_combine(implicant2):
                        merged.add(implicant1.combine(implicant2))
                        marked.add(implicant1)
                        marked.add(implicant2)

        for group in groups.values():
            prime_implicants.update(group - marked)

        groups = _group_by_ones(merged)

    return sorted(prime_implicants, key=lambda implicant: implicant.pattern)
