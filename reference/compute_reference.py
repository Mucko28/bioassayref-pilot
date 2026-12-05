#!/usr/bin/env python3
"""Compute the expected values of the pilot cases.

This script is the reference side of BioassayRef. It never calls a tested tool.
Every value is computed twice, by exact rational or 50-digit decimal arithmetic
and by ordinary floating point, and the two results must agree.

Usage:  python reference/compute_reference.py          (rewrites cases/*/expected.json)
        python reference/compute_reference.py --check  (verifies the stored files)
"""
import csv
import json
import math
import sys
from decimal import Decimal, getcontext
from fractions import Fraction
from pathlib import Path

getcontext().prec = 50
CASES = Path(__file__).resolve().parent.parent / "cases"
AGREE = 1e-12


def agree(exact, floating, label):
    exact = float(exact)
    scale = max(abs(exact), 1e-300)
    if abs(exact - floating) / scale > AGREE:
        raise SystemExit(f"reference computations disagree for {label}: {exact} vs {floating}")
    return exact


def entry(value, rel_tol):
    return {"value": value, "rel_tol": rel_tol}


def eco_001():
    rows = list(csv.DictReader((CASES / "eco-001-pollution-indices" / "input.csv").open()))
    out = {}
    product_exact, product_float = Fraction(1), 1.0
    for r in rows:
        name = r["element"]
        c_x, b_x = Fraction(r["sample_mg_per_kg"]), Fraction(r["baseline_mg_per_kg"])
        c_f, b_f = float(r["sample_mg_per_kg"]), float(r["baseline_mg_per_kg"])
        cf_x = c_x / b_x
        out[f"cf.{name}"] = entry(agree(cf_x, c_f / b_f, f"cf.{name}"), 1e-9)
        ratio = cf_x / Fraction(3, 2)
        igeo_x = (Decimal(ratio.numerator) / Decimal(ratio.denominator)).ln() / Decimal(2).ln()
        out[f"igeo.{name}"] = entry(agree(igeo_x, math.log2(c_f / (1.5 * b_f)), f"igeo.{name}"), 1e-9)
        product_exact *= cf_x
        product_float *= c_f / b_f
    n = len(rows)
    pli_x = (Decimal(product_exact.numerator) / Decimal(product_exact.denominator)).ln() / n
    out["pli"] = entry(agree(pli_x.exp(), product_float ** (1.0 / n), "pli"), 1e-9)
    return "eco-001-pollution-indices", out


def eco_002():
    folder = CASES / "eco-002-dietary-risk"
    par = json.loads((folder / "parameters.json").read_text())
    rows = list(csv.DictReader((folder / "input.csv").open()))
    ir_x, bw_x = Fraction(str(par["ingestion_rate_kg_per_day"])), Fraction(str(par["body_weight_kg"]))
    ir_f, bw_f = float(par["ingestion_rate_kg_per_day"]), float(par["body_weight_kg"])
    out = {}
    hi_x, hi_f = Fraction(0), 0.0
    for r in rows:
        name = r["contaminant"]
        c_x, rfd_x = Fraction(r["concentration_mg_per_kg_ww"]), Fraction(r["rfd_mg_per_kg_bw_day"])
        c_f, rfd_f = float(r["concentration_mg_per_kg_ww"]), float(r["rfd_mg_per_kg_bw_day"])
        edi_x, edi_f = c_x * ir_x / bw_x, c_f * ir_f / bw_f
        out[f"edi.{name}"] = entry(agree(edi_x, edi_f, f"edi.{name}"), 1e-9)
        out[f"thq.{name}"] = entry(agree(edi_x / rfd_x, edi_f / rfd_f, f"thq.{name}"), 1e-9)
        hi_x += edi_x / rfd_x
        hi_f += edi_f / rfd_f
        if r["csf_per_mg_per_kg_bw_day"]:
            csf = r["csf_per_mg_per_kg_bw_day"]
            out[f"cr.{name}"] = entry(agree(edi_x * Fraction(csf), edi_f * float(csf), f"cr.{name}"), 1e-9)
    out["hazard_index"] = entry(agree(hi_x, hi_f, "hazard_index"), 1e-9)
    return "eco-002-dietary-risk", out


# Generating parameters of elisa-001 and the sample signals to back-calculate.
L, U, EC50, H = "0.05", "2.5", "50", "1.2"
STANDARDS = [Fraction(25, 16) * 2 ** i for i in range(10)]  # 1.5625 ... 800
SAMPLES = ["0.5", "1.0", "2.0", "3.0"]


def dec_pow(base, exponent):
    return (Decimal(exponent) * base.ln()).exp()


def elisa_001(write_inputs):
    folder = CASES / "elisa-001-4pl-exact"
    lo, up, ec, h = Decimal(L), Decimal(U), Decimal(EC50), Decimal(H)
    if write_inputs:
        with (folder / "standards.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["concentration", "signal"])
            for x in STANDARDS:
                xd = Decimal(x.numerator) / Decimal(x.denominator)
                y = lo + (up - lo) / (1 + dec_pow(ec / xd, h))
                w.writerow([float(xd), repr(float(y))])
        with (folder / "samples.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["sample", "signal"])
            for i, s in enumerate(SAMPLES, 1):
                w.writerow([f"S{i}", s])
    out = {
        "lower_asymptote": entry(float(lo), 1e-4),
        "upper_asymptote": entry(float(up), 1e-4),
        "ec50": entry(float(ec), 1e-4),
        "abs_hill_slope": entry(float(h), 1e-4),
    }
    for i, s in enumerate(SAMPLES, 1):
        y = Decimal(s)
        if lo < y < up:
            x_exact = ec * dec_pow((y - lo) / (up - y), 1 / h)
            x_float = float(EC50) * ((float(s) - float(L)) / (float(U) - float(s))) ** (1 / float(H))
            out[f"concentration.S{i}"] = entry(agree(x_exact, x_float, f"concentration.S{i}"), 1e-4)
        else:
            out[f"concentration.S{i}"] = {"not_computable": True}
    return "elisa-001-4pl-exact", out


def main():
    check = "--check" in sys.argv
    ok = True
    for name, values in (eco_001(), eco_002(), elisa_001(write_inputs=not check)):
        path = CASES / name / "expected.json"
        doc = {
            "case": name,
            "verification_status": "pilot: computed by the applicant's script, not yet checked by the external verifier",
            "expected": values,
        }
        text = json.dumps(doc, indent=2) + "\n"
        if check:
            same = path.exists() and path.read_text() == text
            ok &= same
            print(("ok       " if same else "DIFFERS  ") + name)
        else:
            path.write_text(text)
            print("written  " + name)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
