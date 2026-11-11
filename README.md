# Boolean Synthesizer — Quine-McCluskey Minimizer

A Python tool that takes a Boolean function (variables, minterms, don't-cares), minimizes it with the Quine-McCluskey method, and then:

1. prints the QM grouping table, all prime implicants (PI) and essential prime implicants (EPI),
2. prints the minimal Sum-of-Products expression and the gate-cost savings,
3. generates a SystemVerilog module (`output/minimized_circuit.sv`),
4. simulates the circuit with OOP logic gates, checks it against the full truth table, and reports the critical-path delay.

> Status: work in progress (Stage 0 — project setup).

## Project structure

```
boolean-synthesizer/
├── implicant.py        # Implicant class (cube with 0, 1, -)
├── qm_solver.py        # prime implicants + cover chart (EPI, Petrick / branch-and-bound)
├── gate_sim.py         # NOT/AND/OR gate classes, testbench, timing analysis
├── verilog_gen.py      # SystemVerilog generator
├── main.py             # runs the whole pipeline
├── conftest.py         # lets tests import the modules above
├── tests/
│   └── cases.py        # golden test cases with verified answers
├── output/             # generated .sv files
└── docs/report.md      # plan, session journal, self-review
```

## Conventions

Every module follows these rules.

| Convention | Rule | Example |
| --- | --- | --- |
| Bit order | The first variable is the most significant bit | With A, B, C, D: 9 = `1001` = AB'C'D |
| Cube notation | A string of length N using `'1'` (variable), `'0'` (complemented variable), `'-'` (eliminated) | `'0-10'` = A'CD' |
| Cost | Tuple `(number of terms, number of literals)`, compared left to right | `(3, 6) < (3, 7) < (4, 6)` |
| Don't-cares | Used when merging implicants, never required in the cover | m = 7, d = 0–6 gives F = 1 |
| Edge cases | No minterms → F = 0; every row covered → F = 1 (pattern of all `'-'`) | m = 0–7 over A, B, C gives F = 1 |
| Gate delays | NOT 1.0 ns, AND 2.0 ns, OR 1.5 ns, regardless of the number of inputs | B → NOT → AND → OR = 4.5 ns |

## Requirements

- Python 3.10+
- pytest (`pip install pytest`)
- Icarus Verilog for checking the generated `.sv` files (`brew install icarus-verilog`)

## Running the tests

```bash
pytest
```