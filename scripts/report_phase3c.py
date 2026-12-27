"""Append only a separate, frozen Phase 3C analysis to the original report."""

import sys, json, subprocess
from pathlib import Path
from decimal import Decimal as D

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.run_phase3c import (
    BASE,
    OUT,
    ROOT,
    MANIFEST,
    DEV,
    V3,
    SYSTEMS,
    history,
    sha,
    manifest,
    code,
    git,
    RESERVE,
)
from scripts.benchmark_report import table, breakdown, usage
from scripts.aggregate_measure import truth, localized, exact_gap


def records(s, folder, arm, prefix=""):
    for case in sorted(folder.iterdir()):
        row = s.get(
            prefix + case.name + "_" + arm, dict(status="unattempted", case=case)
        )
        yield dict(row, truth=truth(case))


def figures(rows):
    f = [r for r in rows if r["truth"]["category"] == "figure_mismatch_bug"]
    return f"{sum(localized(r, r['truth']) for r in f)}/{len(f)}" if f else "n/a"


def gaps(rows):
    g = [r for r in rows if r["truth"]["category"] == "insufficient"]
    return f"{sum(exact_gap(r, r['truth']) for r in g)}/{len(g)}" if g else "n/a"


def exceptions(rows):
    for r in rows:
        t = r["truth"]
        if (
            r.get("verdict") == t["verdict"]
            and (t["category"] != "figure_mismatch_bug" or localized(r, t))
            and (t["category"] != "insufficient" or exact_gap(r, t))
        ):
            continue
        errors = [c for c in r.get("findings", []) if c["verdict"] != "PASS"]
        detail = " / ".join(
            dict.fromkeys(
                c["rule_id"]
                + " "
                + str(c.get("item") or "")
                + " "
                + c["extracted_claim"]
                + " vs "
                + c["expected_from_data"]
                + " "
                + c["raw_evidence"]
                for c in errors
            )
        )
        yield [
            r["case"],
            t["kind"],
            t["verdict"],
            r.get("verdict") or "UNSCORED",
            detail or r["status"],
        ]


def main():
    s = history()
    first = json.loads((OUT / "holdout-40-v3_first_call.json").read_text())
    assert (
        MANIFEST.read_bytes() == manifest().encode()
        and (ROOT / "evaluator.sha256").read_bytes() == code().encode()
    )
    assert first["code_hash"] == sha(code().encode()) and first["fixture_hash"] == sha(
        manifest().encode()
    )
    overall = []
    timing = []
    category = []
    allrows = []
    for label, folder, system, prefix in [
        ("dev-12", DEV, SYSTEMS[1], ""),
        ("holdout-40-v3", V3, SYSTEMS[0], ""),
        ("holdout-40-v3", V3, SYSTEMS[1], ""),
    ]:
        rows = list(records(s, folder, system, prefix))
        allrows.extend(rows)
        vision = system == SYSTEMS[1]
        overall.append(
            [
                label,
                system,
                *breakdown(rows),
                figures(rows) if vision else "n/a",
                gaps(rows) if vision else "n/a",
            ]
        )
        timing.append([label, system, *usage(rows)])
        if folder == V3:
            for cat in (
                "clean",
                "table",
                "split",
                "figure_mismatch_bug",
                "insufficient",
            ):
                group = [r for r in rows if r["truth"]["category"] == cat]
                category.append(
                    [
                        cat,
                        system,
                        *breakdown(group)[:4],
                        *[
                            sum(r.get("verdict") == v for r in group)
                            for v in ["PASS", "DISCREPANCY", "ABSTAIN"]
                        ],
                        sum(r["status"] != "scored" for r in group),
                    ]
                )
            if vision:
                errors = list(exceptions(rows))
            else:
                baseline = [
                    r["case"] for r in rows if r.get("verdict") != r["truth"]["verdict"]
                ]

    def amounts(rows):
        return f"{sum(D(r.get('cost_usd', 0)) for r in rows):.8f}"

    pending = sum("cost_usd" not in r and r["status"] != "unattempted" for r in allrows)
    report = [
        "# Section C / Unseen holdout-40-v3",
        "Phase 3C compared the same model and reasoning-off setting across both arms. The VLM saw the page images and CSV headers only. The text-only arm received the PDF text, CSV and manifest. These are different synthetic cases from v1 and v2. The change in scores is descriptive and cannot by itself isolate the effect of the repair.",
        table(
            [
                "Split",
                "System",
                "Accuracy",
                "Precision",
                "Recall",
                "F1",
                "Clean FPR",
                "Abstain accuracy",
                "Unscored",
                "Exact localization",
                "Exact abstention",
            ],
            overall,
        ),
        table(
            [
                "Category",
                "System",
                "Correct",
                "Precision",
                "Recall",
                "F1",
                "PASS",
                "DISCREPANCY",
                "ABSTAIN",
                "Unscored",
            ],
            category,
        ),
        table(
            [
                "Split",
                "System",
                "Mean s",
                "p50 s",
                "p95 s",
                "Length",
                "Invalid",
                "Input",
                "Output",
                "USD",
            ],
            timing,
        ),
        f"Dev USD {amounts(allrows[:12])}. Holdout USD {amounts(allrows[12:])}. Total USD {amounts(allrows)}. Unresolved reservations {pending}, held USD {pending * RESERVE:.8f}. Costs are pre-tax using response usage. Missing cache counts are billed at the full input rate in this estimate.",
        "The v2 V13 response stopped normally but contained only page 2 claims, omitting the page 1 count of 29 before parsing. A successful evidence abstention requires the planted page, field, operation, value, filter and cause, without other failing checks. Exact localization requires complete one-to-one recovery of the printed page, series, group field, group value and plotted numbers. Only the planted item may be flagged. Every other chart item must pass. The baseline has no structured mark-level output. Undefined ratios are n/a.",
        "## Errata verdict or localization failures",
        table(["Case", "Variant", "Expected", "Actual", "Finding evidence"], errors)
        if errors
        else "0 errors",
        "Baseline verdict errors: " + (", ".join(baseline) or "none") + ".",
        "## Integrity",
        f"Freeze {first['commit']} at {git('show', '-s', '--format=%cI', first['commit'])}. First v3 reservation {first['timestamp']}.",
        f"Fixture SHA-256 before and after {first['fixture_hash']}. Evaluator SHA-256 before and after {first['code_hash']}.",
        "Receipts and reservations are in eval/phase3c. Run python scripts/report_phase3c.py to reproduce this report from local files without inference.",
    ]
    old = subprocess.check_output(
        ["git", "show", "5d0dc08:docs/benchmark_report.md"], cwd=BASE
    )
    path = BASE / "docs/benchmark_report.md"
    path.write_bytes(old + b"\n\n" + "\n\n".join(report).encode() + b"\n")
    assert old in path.read_bytes()


if __name__ == "__main__":
    main()
