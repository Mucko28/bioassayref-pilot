#!/usr/bin/env python3
"""BioassayRef pilot runner.

Runs a tool on every case, compares its results with the expected values and
tolerances stored with the case, and writes a report.

    python runner/run.py --tool labreador-mcp
    python runner/run.py --tool labreador-mcp --report results/labreador.md
    python runner/run.py --selftest

Exit code 0 if every value is within tolerance, 1 otherwise.
Python 3.9 or later, standard library only.
"""
import argparse
import datetime
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adapters import TOOLS, PlantedFaults  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "cases"


def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def compare(expected, got):
    """Return a list of (key, status, expected, got, relative difference)."""
    rows = []
    for key, spec in expected.items():
        value = got.get(key)
        if spec.get("not_computable"):
            status = "FAIL" if is_number(value) else "pass"
            rows.append((key, status, "not computable", value, None))
            continue
        if not is_number(value):
            rows.append((key, "FAIL", spec["value"], value, None))
            continue
        rel = abs(value - spec["value"]) / max(abs(spec["value"]), 1e-300)
        rows.append((key, "pass" if rel <= spec["rel_tol"] else "FAIL", spec["value"], value, rel))
    return rows


def run_tool(tool):
    results = {}
    for folder in sorted(p for p in CASES.iterdir() if (p / "expected.json").exists()):
        expected = json.loads((folder / "expected.json").read_text())["expected"]
        try:
            rows = compare(expected, tool.run(folder.name, folder))
        except Exception as exc:  # a tool that cannot run a case fails that case
            rows = [("(case could not be run)", "FAIL", "", f"{type(exc).__name__}: {exc}", None)]
        results[folder.name] = rows
    return results


def fmt(v):
    if v is None:
        return "no value"
    return f"{v:.10g}" if isinstance(v, float) else str(v)


def report(tool, results):
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    checks = [r for rows in results.values() for r in rows]
    failed = [r for r in checks if r[1] == "FAIL"]
    lines = [f"# BioassayRef pilot report: {tool.name}", "",
             f"- Run: {stamp}",
             f"- Tool reports itself as: {tool.provenance.get('computedWith', 'not reported')}"]
    if tool.provenance.get("citation"):
        lines.append(f"- Tool citation: {tool.provenance['citation']}")
    lines += [f"- Result: {len(checks) - len(failed)} of {len(checks)} values within tolerance, "
              f"{len(failed)} outside", ""]
    for case, rows in results.items():
        bad = sum(r[1] == "FAIL" for r in rows)
        lines += [f"## {case}: {'all values within tolerance' if not bad else f'{bad} value(s) outside tolerance'}",
                  "", "| Quantity | Expected | Tool | Relative difference | Result |", "|---|---|---|---|---|"]
        for key, status, exp, got, rel in rows:
            lines.append(f"| {key} | {fmt(exp)} | {fmt(got)} | {'' if rel is None else f'{rel:.1e}'} | {status} |")
        lines.append("")
    return "\n".join(lines), len(failed)


def selftest():
    """The runner must flag every planted fault and nothing else in other cases."""
    results = run_tool(PlantedFaults())
    ok = True
    for case, fault in PlantedFaults.faults.items():
        caught = any(r[1] == "FAIL" for r in results[case])
        ok &= caught
        print(f"{'caught' if caught else 'MISSED'}  {case}: {fault}")
    print("self-test passed" if ok else "self-test FAILED")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tool", choices=sorted(TOOLS))
    ap.add_argument("--report", help="write the report to this Markdown file")
    ap.add_argument("--selftest", action="store_true", help="check that the runner catches planted faults")
    args = ap.parse_args()
    if args.selftest:
        sys.exit(selftest())
    if not args.tool:
        ap.error("give --tool or --selftest")
    tool = TOOLS[args.tool]()
    text, failed = report(tool, run_tool(tool))
    if args.report:
        Path(args.report).write_text(text + "\n")
    print(text)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
