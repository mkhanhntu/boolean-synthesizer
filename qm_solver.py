"""
Stages 2-3 of the Quine-McCluskey minimizer.

Stage 2: find_prime_implicants() merges cubes until none merge any further.
Stage 3: build_chart(), find_essential() and find_min_cover() pick the cheapest
         set of prime implicants that covers every minterm.
minimize() runs both stages and returns everything the later stages need.

Cost is (number of terms, number of literals), compared left to right.
"""

from implicant import Implicant


def _group_by_ones(implicants):
    """Return {number of 1s: set of implicants}."""
    groups = {}
    for implicant in implicants:
        groups.setdefault(implicant.count_ones(), set()).add(implicant)
    return groups


def _print_level(level, groups, marked):
    """Print one merge level; '*' marks cubes that merged with nothing (PIs)."""
    total = sum(len(group) for group in groups.values())
    print(f"Level {level} ({level}-D cubes): {total} cubes")
    for ones in sorted(groups):
        cubes = sorted(groups[ones], key=lambda implicant: implicant.pattern)
        listed = ", ".join(
            f"{c.pattern} {sorted(c.minterms)}{'' if c in marked else ' *'}"
            for c in cubes)
        print(f"  group {ones}: {listed}")


def find_prime_implicants(num_vars, minterms, dont_cares, verbose=False):
    """
    Find all prime implicants of a function with Quine-McCluskey.

    num_vars:   number of input variables (the first variable is the MSB)
    minterms:   rows where F = 1 (any iterable of ints)
    dont_cares: rows where F is unspecified (used for merging only)
    verbose:    if True, print every merge level (0-D, 1-D, 2-D ... cubes)

    Returns a list of Implicant, sorted by pattern.
    Example: 4 vars, m = 0,1,2,5,6,7,8,9,10,14, d = 4,15 -> 7 PIs
    """
    rows = set(minterms) | set(dont_cares)
    groups = _group_by_ones(Implicant.from_minterm(m, num_vars) for m in rows)

    prime_implicants = set()
    level = 0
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

        if verbose:
            _print_level(level, groups, marked)

        for group in groups.values():
            prime_implicants.update(group - marked)

        groups = _group_by_ones(merged)
        level += 1

    if verbose:
        print(f"No more merges -> {len(prime_implicants)} prime implicants (*)")

    return sorted(prime_implicants, key=lambda implicant: implicant.pattern)


def build_chart(minterms, prime_implicants):
    """
    Build the prime implicant chart.

    Only real minterms get a row: don't-cares helped with merging but never
    have to be covered.

    Returns a dict {minterm: set of prime implicants that cover it}.
    """
    chart = {m: set() for m in minterms}
    for pi in prime_implicants:
        for m in pi.minterms:
            if m in chart:
                chart[m].add(pi)
    return chart


def find_essential(chart):
    """
    Return the set of essential prime implicants (EPIs): PIs that are the
    only cover of at least one minterm, so every solution must contain them.
    """
    essential = set()
    for pis in chart.values():
        if len(pis) == 1:
            essential.add(next(iter(pis)))
    return essential


def _remove_covered(chart, covered_minterms):
    """Return a new chart without the rows in covered_minterms."""
    return {m: pis for m, pis in chart.items() if m not in covered_minterms}


def _cost(cover):
    """Return (number of terms, number of literals) of a collection of PIs."""
    return len(cover), sum(pi.num_literals() for pi in cover)


def find_min_cover(chart):
    """
    Return the cheapest set of PIs that covers every minterm in chart.

    Exact branch-and-bound search: branch on the uncovered minterm with the
    fewest PIs, and abandon any partial cover that already costs at least as
    much as the best complete cover found so far. The chart is not modified.
    """
    best_cover = set()
    best_cost = (float('inf'), float('inf'))     # worse than any real cost

    def search(uncovered, chosen):
        nonlocal best_cover, best_cost
        # Adding a PI only raises the cost, so this branch cannot win
        if _cost(chosen) >= best_cost:
            return
        if not uncovered:
            # Copy: chosen keeps changing as the search backtracks
            best_cover, best_cost = chosen.copy(), _cost(chosen)
            return

        # Fewest choices first keeps the search tree small
        minterm = min(uncovered, key=lambda m: len(chart[m]))
        for pi in chart[minterm]:
            chosen.add(pi)
            search(uncovered - pi.minterms, chosen)
            chosen.remove(pi)

    search(set(chart), set())
    return best_cover


def minimize(num_vars, minterms, dont_cares, verbose=False):
    """
    Minimize a Boolean function with Quine-McCluskey (Stages 2 and 3).

    num_vars:   number of input variables (the first variable is the MSB)
    minterms:   rows where F = 1
    dont_cares: rows where F is unspecified
    verbose:    if True, print every merge level

    Returns a dict:
        "prime_implicants": list of all PIs, sorted by pattern
        "essential":        list of EPIs, sorted by pattern
        "cover":            list of PIs in the minimal SOP, sorted by pattern
        "cost":             (terms, literals) of the cover
        "cost_before":      (terms, literals) of the unminimized SOP
                            (one term per minterm, num_vars literals each)

    Example: 4 vars, m = 0,1,2,5,6,7,8,9,10,14, d = 4,15
             -> cover ['--10', '-00-', '01--'], cost (3, 6), cost_before (10, 40)
    """
    prime_implicants = find_prime_implicants(num_vars, minterms, dont_cares, verbose)
    chart = build_chart(minterms, prime_implicants)
    essential = find_essential(chart)

    covered_minterms = set()
    for pi in essential:
        covered_minterms.update(pi.minterms)
    remaining_cover = find_min_cover(_remove_covered(chart, covered_minterms))

    def by_pattern(pi):
        return pi.pattern

    cover = sorted(essential | remaining_cover, key=by_pattern)
    num_minterms = len(set(minterms))

    return {
        "prime_implicants": prime_implicants,
        "essential": sorted(essential, key=by_pattern),
        "cover": cover,
        "cost": _cost(cover),
        "cost_before": (num_minterms, num_minterms * num_vars),
    }

def to_sop(cover, var_names):
    """Convert a set of Implicant to a SOP string using the provided variable names."""
    if not cover:
        return "0"
    terms = sorted(cover, key=lambda pi: pi.pattern)
    return " + ".join(pi.to_expression(var_names) for pi in terms)