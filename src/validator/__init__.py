import csv
import json
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from itertools import combinations
from pathlib import Path

from src.schemas import check

ROOT = Path(__file__).resolve().parents[2] / "fixtures" / "spike_5"


def read_data(folder):
    try:
        with (folder / "metrics.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream, strict=True))
    except (OSError, csv.Error, UnicodeError):
        rows = []
    try:
        manifest = json.loads((folder / "splits.json").read_text())
    except (ValueError, OSError):
        manifest = None
    return rows, manifest


def groups(manifest):
    result = {}
    for key in ("train", "val", "test"):
        ids = manifest[key]
        if (
            not isinstance(ids, list)
            or not ids
            or not all(isinstance(i, str) and i.strip() == i and i for i in ids)
        ):
            raise ValueError
        result[key] = set(ids)
        if len(result[key]) != len(ids):
            raise ValueError
    return result


def compute(field, rows, manifest):
    if field == "evaluation":
        if manifest["evaluation"] != "macro_f1_unweighted":
            raise ValueError
        return manifest["evaluation"], "evaluation rule"
    if field == "disjoint":
        sets = groups(manifest)
        pairs = []
        for a, b in combinations(sets, 2):
            shared = sorted(sets[a] & sets[b])
            pairs.append(f"{a}/{b}: {len(shared)} {shared}")
        return sum(map(len, sets.values())) == len(
            set.union(*sets.values())
        ), ", ".join(pairs)
    if not rows:
        raise ValueError
    if field == "n_test":
        n = len(groups(manifest)["test"])
        if any(int(row["n_test"]) != n for row in rows):
            raise ValueError
        return n, "unique test IDs and per-run n_test"
    seeds = sorted(int(r["seed"]) for r in rows)
    if len(set(seeds)) != len(rows):
        raise ValueError
    if field == "seeds":
        return seeds, "seed column"
    if field == "runs":
        return len(rows), "distinct seeds"
    column = {"mean_f1": "macro_f1", "proposed": "accuracy"}.get(field, field)
    values = [Decimal(r[column]) for r in rows]
    if not all(v.is_finite() and 0 <= v <= 100 for v in values):
        raise ValueError
    avg = (sum(values) / len(values)).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
    return avg, f"{column}: {sum(values)} / {len(values)}"


def audit(claims, rows, manifest):
    cards = []
    for claim in claims:
        check("ExtractedClaim", claim)
        field = claim["field"]
        rule = {
            "disjoint": "SPLIT_LEAKAGE",
            "proposed": "FIGURE_DATA_MISMATCH",
            "baseline": "FIGURE_DATA_MISMATCH",
            "runs": "DENOMINATOR",
        }.get(field, field.upper())
        source = {
            "disjoint": "splits.json",
            "evaluation": "splits.json",
            "n_test": "metrics.csv + splits.json",
        }.get(field, "metrics.csv")
        try:
            actual, detail = compute(field, rows, manifest)
            value = claim["value"]
            if isinstance(actual, Decimal):
                value = Decimal(str(value))
            if field == "seeds":
                value = sorted(value)
            verdict = "PASS" if actual == value else "DISCREPANCY"
            detail += f" -> {actual}"
        except (ValueError, KeyError, TypeError, InvalidOperation):
            verdict = "ABSTAIN"
            detail = f"Missing, inconsistent or invalid evidence for {field}"
        cards.append(
            {
                "claim": claim,
                "verdict": verdict,
                "rule": rule,
                "severity": {
                    "PASS": "info",
                    "DISCREPANCY": "error",
                    "ABSTAIN": "warning",
                }[verdict],
                "evidence": {"source": source, "detail": detail},
            }
        )
    verdict = max(
        (c["verdict"] for c in cards), key=["PASS", "ABSTAIN", "DISCREPANCY"].index
    )
    result = {"verdict": verdict, "cards": cards}
    check("ErrataReport", result)
    return result
