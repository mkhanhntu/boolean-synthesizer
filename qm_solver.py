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


def to_sop(cover, var_names):
    """Convert a set of Implicant to a SOP string using the provided variable names."""
    if not cover:
        return "0"
    terms = sorted(cover, key=lambda pi: pi.pattern)
    return " + ".join(pi.to_expression(var_names) for pi in terms)


def greedy_cover(chart):
    """
    Fast cover, not always minimal: repeatedly take the PI that covers
    the most still-uncovered minterms.
    """
    uncovered = set(chart)
    cover = set()

    while uncovered:
        # find the PI that covers the most uncovered minterms
        best_pi = max((pi for m in uncovered for pi in chart[m]),
                      key=lambda pi: (len(pi.minterms & uncovered),
                                      -pi.num_literals(),
                                      pi.pattern))
        cover.add(best_pi)
        uncovered -= best_pi.minterms
    return cover


def remove_redundant(cover, minterms):
    """Drop every term whose minterms the other terms already cover."""
    cover = sorted(cover, key=lambda pi: (-pi.num_literals(), pi.pattern))
    minterms = set(minterms)
    for pi in cover[:]:
        if minterms <= set().union(*(p.minterms for p in cover if p != pi)):
            cover.remove(pi)
    return set(cover)


def find_min_cover(chart, node_budget=200_000):
    """
    Find a minimum-cost cover of the prime implicant chart.
    """
    # initial greedy cover to get an upper bound on cost
    best_cover = remove_redundant(greedy_cover(chart), set(chart))
    best_cost = _cost(best_cover)
    nodes = 0
    out_of_budget = False

    def search(chosen, uncovered):
        nonlocal best_cover, best_cost, nodes, out_of_budget
        nodes += 1
        if nodes > node_budget:
            out_of_budget = True
            return
        
        if _cost(chosen) >= best_cost:
            return
    
        if not uncovered:
            candidate = remove_redundant(chosen, set(chart))
            candidate_cost = _cost(candidate)
            if candidate_cost < best_cost:
                best_cost = candidate_cost
                best_cover = candidate
            return

        first_minterm = min(uncovered, key=lambda m: (len(chart[m]), m))
        candidates = sorted(
            chart[first_minterm],
            key=lambda pi: (-len(pi.minterms & uncovered), pi.num_literals(), pi.pattern),
        )
        for pi in candidates:
            chosen.add(pi)
            remaining = uncovered - pi.minterms
            search(chosen, remaining)
            chosen.remove(pi)
            if out_of_budget:
                return

    search(set(), set(chart))
    return remove_redundant(best_cover, set(chart)), not out_of_budget


def minimize(num_vars, minterms, dont_cares, verbose=False, node_budget=200_000):
    """
    Minimize a Boolean function with Quine-McCluskey (Stages 2 and 3).

    num_vars:   number of input variables (the first variable is the MSB)
    minterms:   rows where F = 1
    dont_cares: rows where F is unspecified
    verbose:    if True, print every merge level
    node_budget: maximum number of nodes to explore in the search for a minimal cover

    Returns a dict:
        "prime_implicants": list of all PIs, sorted by pattern
        "essential":        list of EPIs, sorted by pattern
        "cover":            list of PIs in the minimal SOP, sorted by pattern
        "cost":             (terms, literals) of the cover
        "cost_before":      (terms, literals) of the unminimized SOP
                            (one term per minterm, num_vars literals each)
        "proven_optimal":   True if the cover is guaranteed to be minimal,
                            False if the search ran out of nodes before proving optimality

    Example: 4 vars, m = 0,1,2,5,6,7,8,9,10,14, d = 4,15
             -> cover ['--10', '-00-', '01--'], cost (3, 6), cost_before (10, 40)
    """
    prime_implicants = find_prime_implicants(num_vars, minterms, dont_cares, verbose)
    chart = build_chart(minterms, prime_implicants)
    essential = find_essential(chart)

    covered_minterms = set()
    for pi in essential:
        covered_minterms.update(pi.minterms)
    remaining_chart = _remove_covered(chart, covered_minterms)
    remaining_cover, proven = find_min_cover(remaining_chart, node_budget)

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
        "proven_optimal": proven,
    }