# Boolean Synthesizer: Quine-McCluskey Minimizer

A Python command-line tool that minimizes Boolean functions with the
Quine-McCluskey method. Give it variable names, minterms and don't-cares, and
it prints the full grouping table, the prime implicants, and the minimal
Sum-of-Products expression with its cost saving.

It goes past the 4–6 variable limit of Karnaugh maps, and it shows the kind of
two-level optimization that logic synthesis tools such as Yosys perform before
mapping a design to gates.

> **Status: v0.1.** Minimization works (Outputs 1 and 2 below).
> Gate-level simulation and SystemVerilog output are in progress.

## Quick start

Requires Python 3.10 or newer. It uses only the standard library.

```bash
git clone https://github.com/mkhanhntu/boolean-synthesizer.git
cd boolean-synthesizer
python3 main.py --vars A,B,C,D --minterms 0,1,2,5,6,7,8,9,10,14 --dont-cares 4,15
```

Output (merge levels shortened):

```text
=== QUINE-MCCLUSKEY MINIMIZATION REPORT ===
Variables: A, B, C, D
Level 0 (0-D cubes): 12 cubes
  group 0: 0000 [0]
  group 1: 0001 [1], 0010 [2], 0100 [4], 1000 [8]
  ...
Level 2 (2-D cubes): 7 cubes
  group 0: -0-0 [0, 2, 8, 10] *, -00- [0, 1, 8, 9] *, 0--0 [0, 2, 4, 6] *, 0-0- [0, 1, 4, 5] *
  group 1: --10 [2, 6, 10, 14] *, 01-- [4, 5, 6, 7] *
  group 2: -11- [6, 7, 14, 15] *
No more merges -> 7 prime implicants (*)

All Prime Implicants: ['--10', '-0-0', '-00-', '-11-', '0--0', '0-0-', '01--']
Essential Prime Implicants: ['-00-']

Minimal SOP: F(A, B, C, D) = CD' + B'C' + A'B   (proven optimal)
Gate Cost Savings: Reduced from 10 terms (40 literals) -> 3 terms (6 literals)
```

A `*` marks a cube that merged with nothing, which makes it a prime implicant.

### Options

| Option | Meaning | Example |
| --- | --- | --- |
| `--vars` (required) | Variable names, most significant bit first | `A,B,C,D` |
| `--minterms` | Rows where F = 1 | `0,1,2,5` |
| `--dont-cares` | Rows where F does not matter | `4,15` |

Invalid input gives a one-line error and no traceback:

```text
$ python3 main.py --vars A,B --minterms 7
main.py: error: row 7 does not exist with 2 variables (rows are 0 to 3)
```

## How it works

1. **Prime implicants (Quine-McCluskey).** Each minterm and don't-care starts
   as a cube such as `0101`. Cubes are grouped by their number of 1s, and any
   two cubes that differ in exactly one bit merge into a bigger one
   (`0101` + `0111` → `01-1`). This repeats until nothing merges. The cubes
   that never merged are the prime implicants.
2. **Essential prime implicants.** A prime implicant that is the only cover
   of some minterm must be in every solution. Don't-cares are used for merging
   but never need to be covered.
3. **Minimum cover (branch and bound).** The remaining minterms are covered at
   the lowest cost: fewest terms first, then fewest literals. The search starts
   from a greedy answer, always branches on the minterm with the fewest choices,
   and abandons any branch that already costs as much as the best cover found.
   A node budget (200,000 by default) keeps large inputs fast. If the budget runs
   out, the result is labelled `near-minimal`: it is still a valid cover, no
   worse than greedy and without redundant terms, but it is not proven minimal.

## Performance

Measured on a laptop:

| Input | Time | Result |
| --- | --- | --- |
| The example above (4 variables) | well under 0.1 s | 3 terms, proven optimal |
| Prime implicants of a random 10-variable function (~500 minterms) | about 0.2 s | |
| Full minimization of a random 8-variable function | about 1 s | near-minimal |

## Conventions

| Convention | Rule | Example |
| --- | --- | --- |
| Bit order | The first variable is the most significant bit | With A, B, C, D: 9 = `1001` = AB'C'D |
| Cube notation | `'1'` = variable, `'0'` = complemented variable, `'-'` = eliminated | `'0-10'` = A'CD' |
| Cost | `(terms, literals)`, compared left to right | `(3, 6) < (3, 7) < (4, 6)` |
| Don't-cares | Used when merging, never required in the cover | m = 7, d = 0–6 gives F = 1 |
| Constants | No minterms gives F = 0; every row covered gives F = 1 | m = 0–7 over A, B, C gives F = 1 |

## Project structure

```text
boolean-synthesizer/
├── implicant.py        # Implicant class: a cube such as '01-0' and the minterms it covers
├── qm_solver.py        # prime implicants, cover chart, minimum cover, SOP string
├── main.py             # command-line interface
├── gate_sim.py         # (in progress) NOT/AND/OR gate simulation and timing
├── verilog_gen.py      # (in progress) SystemVerilog generator
├── test_implicant.py   # tests for implicant.py
├── test_qm_solver.py   # tests for prime implicant generation
├── test_cover.py       # tests for the cover search and minimize()
├── tests/cases.py      # 13 golden cases with hand-verified answers
├── output/             # generated files
└── docs/report.md      # project plan, session journal and self-review
```

## Testing

```bash
python3 test_implicant.py
python3 test_qm_solver.py
python3 test_cover.py
```

or `pytest` if you have it installed. All 45 tests pass. They include:

- 13 golden cases with hand-verified answers: a cyclic chart with no essential
  prime implicants, F = 0, F = 1, a 5-variable and a 6-variable function, and a
  case where a greedy cover gives 5 terms but the minimum is 4.
- Several hundred random functions checked against brute-force reference
  solutions that know nothing about Quine-McCluskey.
- Speed checks for 8 and 10 variables.

## Roadmap

- [x] **Output 1:** grouping table, prime implicants, essential prime implicants
- [x] **Output 2:** minimal SOP expression and cost saving
- [ ] **Output 3:** SystemVerilog module (`output/minimized_circuit.sv`) and a self-checking testbench
- [ ] **Output 4:** gate-level simulation with NOT/AND/OR objects, checking all 2^N rows against
      the truth table and reporting the critical-path delay

## Author

Hoang Pham Minh Khanh, EEE student at NTU.
