"""Scoring attached after execution; never imported by the input builder."""

from scripts.chart_measure import BASE, DEV, truth, localized
from decimal import Decimal as D, InvalidOperation

V3 = BASE / "fixtures/benchmark_v3/holdout_40_v3"


def exact_gap(r, t):
    if r.get("verdict") != "ABSTAIN" or t["category"] != "insufficient":
        return False
    issues = [c for c in r["findings"] if c["verdict"] != "PASS"]
    if len(issues) != 1:
        return False
    issue = issues[0]
    expected = t.get(
        "gap", {"absent": "unmapped_column", "na": "non_numeric_or_nan"}.get(t["kind"])
    )
    if not expected or issue.get("gap") != expected or issue["source_type"] != "table":
        return False
    plant = t["claims"][t.get("gap_index", 1)]
    observed = issue["evidence_claim"]
    if (
        observed["page"],
        observed["column"].casefold(),
        observed["metric"].casefold(),
    ) != (plant["page"], plant["column"].casefold(), plant["metric"]):
        return False
    filters = {plant["group_by"]: plant["group"]} if plant.get("group") else {}
    if observed["filters"] != filters:
        return False
    try:
        a, b = observed["reported_raw"], plant["reported_raw"]
        return a.endswith("%") == b.endswith("%") and D(a.rstrip("%")) == D(
            b.rstrip("%")
        )
    except InvalidOperation:
        return False


def gate(state, prefix=""):
    hits = fp = exact = gaps = 0
    for folder in sorted(DEV.iterdir()):
        r = state.get(prefix + folder.name + "_vlm_deterministic", {})
        t = truth(folder)
        hits += r.get("verdict") == t["verdict"]
        fp += t["verdict"] == "PASS" and r.get("verdict") == "DISCREPANCY"
        exact += t["category"] == "figure_mismatch_bug" and localized(r, t)
        gaps += exact_gap(r, t)
    return hits, fp, exact, gaps


def passed(state):
    return gate(state) == (12, 0, 2, 2)
