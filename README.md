# BioassayRef pilot

A small, working preview of **BioassayRef**: reference cases with independently known
answers for ELISA and ecotoxicology calculations, and a runner that checks any analysis
tool against them.

Research software is increasingly written with AI coding assistants, and the same
assistant often writes the tests. If it misunderstands a method, code and tests agree
with each other and are both wrong. A reference case whose answer comes from outside
that loop breaks the circle.

**Status: pilot.** Three cases, one runner, one adapter. The expected values were computed
by the author's script and have **not yet been checked by an independent statistician**;
that check, a larger case set, held-out cases and more tools are the planned project.

## What is here

| Folder | Content |
|---|---|
| `cases/` | Three reference cases. Each has its input data (CSV), a complete method description (`method.md`) and expected values with tolerances (`expected.json`). |
| `reference/` | The script that computes the expected values. It never calls a tested tool, and computes every value twice (exact rational or 50-digit decimal arithmetic, and ordinary floating point). |
| `runner/` | The runner and the adapters that connect tools to it. |
| `results/` | Reports from actual runs. |

| Case | What it tests | Where the answer comes from |
|---|---|---|
| `eco-001-pollution-indices` | Contamination factor, geoaccumulation index, Pollution Load Index | Closed-form formulas |
| `eco-002-dietary-risk` | Estimated daily intake, target hazard quotient, hazard index, cancer risk | Closed-form formulas |
| `elisa-001-4pl-exact` | 4PL curve fit, back-calculated concentrations, a signal that has no solution | Exact by construction (noise-free data) and closed-form inverse |

## Run it

Python 3.9 or later. No packages to install.

```
python runner/run.py --selftest
python runner/run.py --tool labreador-mcp
python reference/compute_reference.py --check
```

- `--selftest` runs a deliberately wrong tool with three planted faults (natural logarithm
  instead of log2, a factor-1,000 unit error, a number returned where no answer exists)
  and confirms that the runner reports each of them.
- `--tool labreador-mcp` checks [Labreador](https://labreador.com) through its public MCP
  server. This needs an internet connection and no access to Labreador's source code.
- `compute_reference.py --check` recomputes the expected values and confirms that the
  stored files match.

The runner exits with code 0 if every value is within tolerance and 1 otherwise, so it
can be used in automated checks.

## First result

On 5 December 2026 Labreador 1.7.0 returned all 29 checked values within tolerance. The
full report is in `results/`. Three cases with closed-form answers are a demonstration
that the approach works end to end, not a validation of the tool.

## Check another tool

Add a class to `runner/adapters.py` with a `name` and a `run(case, folder)` method that
reads the case inputs, runs the tool and returns its results under the names used in
`expected.json`. Register it in `TOOLS`. An adapter never reads the expected values.

## Limits of the pilot

- Tolerances were set by the author. In the planned project an external verifier approves
  and freezes them before any tool is run.
- All three cases have closed-form answers. Cases that need two independent reference
  implementations (noisy curves, confidence intervals, group comparisons) are not included
  yet.
- The runner works from the command line only. An MCP interface, so that an AI coding
  agent can call it while writing code, is planned.

## Licence and citation

Code: MIT (see `LICENSE`). Case data, expected values and method notes: CC0 1.0.

Results obtained from Labreador must cite it, as its terms of use require. The citation
is printed in every report produced with the `labreador-mcp` adapter.

Contact: labreador@gmail.com
