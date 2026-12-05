"""Adapters: each one runs a tool on a case and returns results under the
case's canonical names (the keys of expected.json).

An adapter never sees the expected values.
"""
import csv
import json
import math
import urllib.request
from pathlib import Path


def _rows(path):
    with Path(path).open() as f:
        return list(csv.DictReader(f))


def _eco_001_input(folder):
    return [{"name": r["element"], "sample": float(r["sample_mg_per_kg"]),
             "baseline": float(r["baseline_mg_per_kg"])} for r in _rows(folder / "input.csv")]


def _eco_002_input(folder):
    par = json.loads((folder / "parameters.json").read_text())
    elements = []
    for r in _rows(folder / "input.csv"):
        e = {"name": r["contaminant"], "concentrationMgPerKg": float(r["concentration_mg_per_kg_ww"]),
             "rfdMgPerKgDay": float(r["rfd_mg_per_kg_bw_day"])}
        if r["csf_per_mg_per_kg_bw_day"]:
            e["csf"] = float(r["csf_per_mg_per_kg_bw_day"])
        elements.append(e)
    return par["ingestion_rate_kg_per_day"], par["body_weight_kg"], elements


def _elisa_001_input(folder):
    std = _rows(folder / "standards.csv")
    smp = _rows(folder / "samples.csv")
    return ([float(r["concentration"]) for r in std], [float(r["signal"]) for r in std],
            [r["sample"] for r in smp], [float(r["signal"]) for r in smp])


class LabreadorMcp:
    """Labreador through its public MCP server. No access to its source code is needed."""

    name = "labreador-mcp"
    url = "https://labreador.com/mcp"

    def __init__(self):
        self.provenance = {}

    def _call(self, tool, arguments):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                           "params": {"name": tool, "arguments": arguments}}).encode()
        req = urllib.request.Request(self.url, data=body, headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": "bioassayref-pilot/0.1"})
        raw = urllib.request.urlopen(req, timeout=60).read().decode()
        lines = [l[6:] for l in raw.splitlines() if l.startswith("data: ")]
        reply = json.loads(lines[-1] if lines else raw)
        if "error" in reply:
            raise RuntimeError(f"{tool}: {reply['error']}")
        result = reply["result"]
        if result.get("isError"):
            raise RuntimeError(f"{tool}: {result['content'][0]['text'][:300]}")
        data = result["structuredContent"]
        self.provenance = dict(data.get("provenance", {}))
        if "computedWith" in self.provenance:  # drop the per-tool suffix
            self.provenance["computedWith"] = self.provenance["computedWith"].split(" (MCP tool")[0] + " (public MCP server)"
        return data

    def run(self, case, folder):
        if case == "eco-001-pollution-indices":
            d = self._call("pollution_indices", {"elements": _eco_001_input(folder)})
            out = {"pli": d["pli"]}
            for e in d["elements"]:
                out[f"cf.{e['name']}"] = e["cf"]
                out[f"igeo.{e['name']}"] = e["igeo"]
            return out
        if case == "eco-002-dietary-risk":
            ir, bw, elements = _eco_002_input(folder)
            d = self._call("dietary_risk", {"ingestionRateKgPerDay": ir, "bodyWeightKg": bw,
                                            "elements": elements})
            out = {"hazard_index": d["hazardIndex"]}
            for e in d["elements"]:
                out[f"edi.{e['name']}"] = e["edi"]
                out[f"thq.{e['name']}"] = e["thq"]
                if e.get("cr") is not None:
                    out[f"cr.{e['name']}"] = e["cr"]
            return out
        if case == "elisa-001-4pl-exact":
            conc, sig, names, sample_sig = _elisa_001_input(folder)
            d = self._call("fit_standard_curve", {"concentrations": conc, "signals": sig,
                                                  "model": "4PL", "sampleSignals": sample_sig})
            # Labreador returns the 4PL parameters as [asymptote, slope, EC50, asymptote].
            # The benchmark compares form-independent quantities only.
            p = d["params"]
            out = {"lower_asymptote": min(p[0], p[3]), "upper_asymptote": max(p[0], p[3]),
                   "ec50": p[2], "abs_hill_slope": abs(p[1])}
            for n, s in zip(names, d["samples"]):
                out[f"concentration.{n}"] = s["concentration"]
            return out
        raise KeyError(case)


class PlantedFaults:
    """A deliberately wrong tool, used to test the runner itself.

    It computes the pilot cases correctly except for three planted faults of the
    kind that produce plausible numbers. The runner must report all three.
    """

    name = "planted-faults"
    provenance = {"computedWith": "planted-faults (self-test tool, intentionally wrong)"}
    faults = {
        "eco-001-pollution-indices": "Igeo computed with the natural logarithm instead of log2",
        "eco-002-dietary-risk": "concentrations read as micrograms instead of milligrams (factor 1,000)",
        "elisa-001-4pl-exact": "a number returned for a signal above the upper asymptote",
    }

    def run(self, case, folder):
        if case == "eco-001-pollution-indices":
            el = _eco_001_input(folder)
            out = {"pli": math.prod(e["sample"] / e["baseline"] for e in el) ** (1 / len(el))}
            for e in el:
                out[f"cf.{e['name']}"] = e["sample"] / e["baseline"]
                out[f"igeo.{e['name']}"] = math.log(e["sample"] / (1.5 * e["baseline"]))  # fault
            return out
        if case == "eco-002-dietary-risk":
            ir, bw, el = _eco_002_input(folder)
            out, hi = {}, 0.0
            for e in el:
                edi = e["concentrationMgPerKg"] * 1000 * ir / bw  # fault
                out[f"edi.{e['name']}"] = edi
                out[f"thq.{e['name']}"] = edi / e["rfdMgPerKgDay"]
                hi += edi / e["rfdMgPerKgDay"]
                if "csf" in e:
                    out[f"cr.{e['name']}"] = edi * e["csf"]
            out["hazard_index"] = hi
            return out
        if case == "elisa-001-4pl-exact":
            lo, up, ec, h = 0.05, 2.5, 50.0, 1.2
            _, _, names, sample_sig = _elisa_001_input(folder)
            out = {"lower_asymptote": lo, "upper_asymptote": up, "ec50": ec, "abs_hill_slope": h}
            for n, y in zip(names, sample_sig):
                y = min(y, up - 1e-6)  # fault: clamps instead of refusing
                out[f"concentration.{n}"] = ec * ((y - lo) / (up - y)) ** (1 / h)
            return out
        raise KeyError(case)


TOOLS = {t.name: t for t in (LabreadorMcp, PlantedFaults)}
