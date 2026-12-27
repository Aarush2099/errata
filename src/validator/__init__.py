from collections import Counter
from jsonschema import ValidationError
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


def normalized(manifest):
    result = {}
    for name in ("train", "val", "test"):
        ids = manifest[name]
        if (
            not isinstance(ids, list)
            or not ids
            or any(type(x) not in (str, int) or not str(x).strip() for x in ids)
        ):
            raise ValueError
        result[name] = Counter(str(i).strip() for i in ids)
    return result


def groups(manifest):
    return {k: set(v) for k, v in normalized(manifest).items()}


def score(value):
    text = str(value).strip()
    number = Decimal(text.removesuffix("%"))
    if not number.is_finite() or not 0 <= number <= 100:
        raise ValueError
    factor = 100 if number <= 1 and not text.endswith("%") else 1
    places = -number.as_tuple().exponent
    if places == 0:
        places = 2  # fixture integer scores are typeset with two decimals
    return number * factor, Decimal(1).scaleb(-places) * factor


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
    values = [score(r[column])[0] for r in rows]
    if not all(v.is_finite() and 0 <= v <= 100 for v in values):
        raise ValueError
    avg = sum(values) / len(values)
    return avg, f"{column}: {sum(values)} / {len(values)}"


def audit(claims, rows, manifest):
    cards = []
    for claim in claims or [None]:
        try:
            check("ExtractedClaim", claim)
        except (ValidationError, ValueError, TypeError):
            cards.append(
                {
                    "claim": None,
                    "verdict": "ABSTAIN",
                    "rule": "UNREADABLE_CLAIM",
                    "severity": "warning",
                    "evidence": {
                        "source": "paper.pdf",
                        "detail": "Empty or unreadable extraction",
                    },
                }
            )
            continue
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
                value, unit = score(value)
                actual = (actual / unit).quantize(
                    Decimal(1), rounding=ROUND_HALF_UP
                ) * unit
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
    try:
        for group, counts in normalized(manifest).items():
            dup = {k: v for k, v in counts.items() if v > 1}
            if dup:
                cards.append(
                    {
                        "claim": next(
                            (c["claim"] for c in cards if c["rule"] == "SPLIT_LEAKAGE"),
                            None,
                        ),
                        "rule": "SPLIT_DUPLICATE",
                        "severity": "error",
                        "verdict": "DISCREPANCY",
                        "evidence": {
                            "source": "splits.json",
                            "detail": f"{group}: {dup}",
                        },
                    }
                )
    except (KeyError, ValueError, TypeError):
        pass
    verdict = max(
        (c["verdict"] for c in cards), key=["PASS", "ABSTAIN", "DISCREPANCY"].index
    )
    result = {"verdict": verdict, "cards": cards}
    check("ErrataReport", result)
    return result
