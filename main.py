"""
Command-line entry point for the Quine-McCluskey minimizer.

Usage:
    python3 main.py --vars A,B,C,D --minterms 0,1,2,5,6,7,8,9,10,14 --dont-cares 4,15

Prints Output 1 (the merge levels, all prime implicants and the essential ones)
and Output 2 (the minimal SOP and the cost saving).
"""

import argparse

from qm_solver import minimize, to_sop


def parse_numbers(text):
    """Turn '0, 1,2' into [0, 1, 2] and '' into []. Raise ValueError on bad input."""
    numbers = []
    for piece in text.split(','):
        piece = piece.strip()
        if piece:
            numbers.append(int(piece))      # int('x') raises ValueError
    return numbers


def parse_inputs(args):
    """Check the command-line values and return (var_names, minterms, dont_cares)."""
    var_names = [name.strip() for name in args.vars.split(',') if name.strip()]
    if not var_names:
        raise ValueError("--vars needs at least one variable name")
    if len(set(var_names)) != len(var_names):
        raise ValueError(f"variable names must be different: {', '.join(var_names)}")
    for name in var_names:
        if not name.isidentifier():
            raise ValueError(f"'{name}' is not a valid variable name")

    try:
        minterms = parse_numbers(args.minterms)
        dont_cares = parse_numbers(args.dont_cares)
    except ValueError:
        raise ValueError("minterms and don't-cares must be whole numbers, e.g. 0,1,2")

    rows = 2 ** len(var_names)
    for value in minterms + dont_cares:
        if not 0 <= value < rows:
            raise ValueError(f"row {value} does not exist with {len(var_names)} "
                             f"variables (rows are 0 to {rows - 1})")

    overlap = set(minterms) & set(dont_cares)
    if overlap:
        raise ValueError(f"rows {sorted(overlap)} are both minterms and don't-cares")

    return var_names, minterms, dont_cares


def print_report(var_names, result):
    """Print the prime implicants, the minimal SOP and the cost saving."""
    def patterns(implicants):
        return [pi.pattern for pi in implicants]

    print()
    print(f"All Prime Implicants: {patterns(result['prime_implicants'])}")
    print(f"Essential Prime Implicants: {patterns(result['essential'])}")
    print()

    label = "proven optimal" if result["proven_optimal"] else "near-minimal"
    function = f"F({', '.join(var_names)})"
    print(f"Minimal SOP: {function} = {to_sop(result['cover'], var_names)}   ({label})")

    terms_before, literals_before = result["cost_before"]
    terms_after, literals_after = result["cost"]
    print(f"Gate Cost Savings: Reduced from {terms_before} terms ({literals_before} literals)"
          f" -> {terms_after} terms ({literals_after} literals)")


def main():
    parser = argparse.ArgumentParser(description="Quine-McCluskey logic minimizer")
    parser.add_argument("--vars", required=True, help="variable names, MSB first, e.g. A,B,C,D")
    parser.add_argument("--minterms", default="", help="rows where F = 1, e.g. 0,1,2,5")
    parser.add_argument("--dont-cares", default="", help="rows where F does not matter, e.g. 4,15")
    args = parser.parse_args()

    try:
        var_names, minterms, dont_cares = parse_inputs(args)
    except ValueError as error:
        parser.error(str(error))            # one clean line, no traceback

    print("=== QUINE-MCCLUSKEY MINIMIZATION REPORT ===")
    print(f"Variables: {', '.join(var_names)}")
    result = minimize(len(var_names), minterms, dont_cares, verbose=True)
    print_report(var_names, result)


if __name__ == "__main__":
    main()
