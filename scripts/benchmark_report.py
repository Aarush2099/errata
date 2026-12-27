"""Generate tables from all scheduled cases. Missing observations stay in denominators."""

import json, math, statistics, sys
from pathlib import Path
from decimal import Decimal as D
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.run_benchmark import (
    OUT,
    ROOT,
    SYSTEMS,
    history,
    git,
    manifest,
    code,
    sha,
    RESERVE,
    MANIFEST,
)
from scripts.benchmark_pipeline import TEXT, VISION


def table(header, rows):
    lines = [
        "| " + " | ".join(map(str, r)) + " |"
        for r in [header, ["---"] * len(header), *rows]
    ]
    return "\n".join(lines) + "\n"


def frac(a, b):
    return f"{a}/{b} ({a / b:.1%})" if b else "n/a"


def breakdown(s):
    n = len(s)
    count = lambda g, p: sum(
        (g is None or r["truth"]["verdict"] == g)
        and (p is None or r.get("verdict") == p)
        for r in s
    )
    tp = count("DISCREPANCY", "DISCREPANCY")
    found = count(None, "DISCREPANCY")
    bugs = count("DISCREPANCY", None)
    return [
        frac(sum(r["truth"]["verdict"] == r.get("verdict") for r in s), n),
        frac(tp, found),
        frac(tp, bugs),
        f"{2 * tp / (found + bugs):.3f}" if found + bugs else "n/a",
        frac(count("PASS", "DISCREPANCY"), count("PASS", None)),
        frac(count("ABSTAIN", "ABSTAIN"), count("ABSTAIN", None)),
        sum(r["status"] != "scored" for r in s),
    ]


def usage(s):
    times = sorted(r["latency_s"] for r in s if "latency_s" in r)
    times = (
        [
            f"{x:.3f}"
            for x in (
                statistics.mean(times),
                statistics.median(times),
                times[math.ceil(0.95 * len(times)) - 1],
            )
        ]
        if times
        else ["NA"] * 3
    )
    return [
        *times,
        sum(r.get("finish_reason") == "length" for r in s),
        sum(r["status"] == "invalid" for r in s),
        sum(r.get("prompt_tokens", 0) for r in s),
        sum(r.get("completion_tokens", 0) for r in s),
        f"{sum(D(r.get('cost_usd', 0)) for r in s):.8f}",
    ]


def reason(r):
    if r["status"] != "scored":
        return r["status"] + " / " + str(r.get("finish_reason", "no receipt"))
    if r["system"] == TEXT:
        return "See baseline JSONL findings"
    claims = json.loads(r["raw_content"])["claims"]

    def view(c):
        return (
            c["page"],
            c["source_type"],
            c["metric"],
            c["column"],
            c.get("zone", ""),
            c["reported_raw"],
        )

    a = Counter(view(c) for c in r["truth"]["claims"])
    b = Counter(view(c) for c in claims)
    proof = [
        c["rule_id"] + " " + c["raw_evidence"]
        for c in r["findings"]
        if c["verdict"] != "PASS"
    ]
    return f"missing {list((a - b).elements())}, unexpected {list((b - a).elements())}, findings {proof}"


def report():
    records = history()
    overview = []
    times = []
    categories = []
    errors = []
    total = []
    for split in ("dev-12", "dev-12-cal2", "holdout-40"):
        for arm in SYSTEMS:
            s = []
            for folder in sorted((ROOT / split.removesuffix("-cal2")).iterdir()):
                row = dict(
                    records.get(
                        ("cal2_" if split.endswith("-cal2") else "")
                        + folder.name
                        + "_"
                        + arm,
                        dict(case=folder.name, status="unattempted", system=arm),
                    )
                )
                row["truth"] = json.loads((folder / "truth.json").read_text())
                s.append(row)
                if (
                    row["truth"]["verdict"] != row.get("verdict")
                    or row["status"] != "scored"
                ):
                    errors.append(
                        [
                            split,
                            arm,
                            folder.name,
                            row["truth"]["kind"],
                            row["truth"]["verdict"],
                            row.get("verdict") or "UNSCORED",
                            reason(row),
                        ]
                    )
            overview.append([split, arm, *breakdown(s)])
            times.append([split, arm, *usage(s)])
            total.extend(s)
            if split == "holdout-40":
                for cat in (
                    "clean",
                    "table",
                    "split",
                    "figure_mismatch_bug",
                    "insufficient",
                ):
                    group = [r for r in s if r["truth"]["category"] == cat]
                    categories.append(
                        [
                            cat,
                            arm,
                            breakdown(group)[0],
                            *[
                                sum(r.get("verdict") == v for r in group)
                                for v in ("PASS", "DISCREPANCY", "ABSTAIN")
                            ],
                            sum(r["status"] != "scored" for r in group),
                        ]
                    )
    money = sum(D(r.get("cost_usd", 0)) for r in total)
    unknown = sum("cost_usd" not in r and r["status"] != "unattempted" for r in total)
    reasoning = [
        r["reasoning_content_chars"]
        for r in total
        if r.get("reasoning_content_chars") is not None
    ]
    tokens = sum(r.get("completion_tokens", 0) for r in total)
    receipt_count = sum("cost_usd" in r for r in total)
    first = json.loads((OUT / "holdout-40_first_call.json").read_text())
    assert MANIFEST.read_bytes() == manifest().encode()
    assert code().encode() == (ROOT / "evaluator.sha256").read_bytes()
    assert (
        sha(code().encode()) == first["code_hash"]
        and sha(manifest().encode()) == first["fixture_hash"]
    )
    freeze = git("show", "-s", "--format=%cI", first["commit"])
    diag = []
    for key in ("dev-12", "dev-12-cal2", "holdout-40"):
        group = [
            r
            for r in records.values()
            if r["split"] == key.removesuffix("-cal2")
            and r["id"].startswith("cal2_") == key.endswith("-cal2")
        ]
        chars = [
            r["reasoning_content_chars"]
            for r in group
            if r.get("reasoning_content_chars") is not None
        ]
        diag.append(
            [
                key,
                len(group),
                len(chars),
                sum(chars),
                sum(r.get("completion_tokens", 0) for r in group),
            ]
        )
    out = [
        "# Errata / Phase 3 paired synthetic benchmark",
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
            ],
            overview,
        ),
        table(
            [
                "Holdout category",
                "System",
                "Correct",
                "PASS",
                "DISCREPANCY",
                "ABSTAIN",
                "Unscored",
            ],
            categories,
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
            times,
        ),
        table(
            [
                "Stage",
                "Calls",
                "Reasoning fields",
                "Reasoning chars",
                "Completion tokens",
            ],
            diag,
        ),
        f"Known usage USD {money:.8f} across {receipt_count}/128 scheduled calls. Unknown reservations {unknown} (USD {unknown * RESERVE:.8f}).",
        f"Reasoning content was returned on {len(reasoning)}/{receipt_count} receipts ({sum(reasoning):,} characters). Mean completion tokens were {tokens / max(receipt_count, 1):.1f}. Phase 1 retained only visible JSON, so its 1,922.8 average cannot be apportioned retrospectively.",
        "## First-pass exceptions",
        table(
            ["Split", "System", "Case", "Variant", "Expected", "Actual", "Evidence"],
            errors,
        )
        if errors
        else "None.",
        "## Freeze",
        f"Commit {first['commit']} at {freeze}. First holdout request reserved at {first['timestamp']}.",
        f"Holdout manifest SHA-256 before and after: {first['fixture_hash']}. Evaluator digest before and after: {first['code_hash']}.",
        "## Protocol",
        "Both arms used nvidia/Nemotron-3.5-Super-VL directly at https://api.tokenfactory.nebius.com/v1/chat/completions at temperature zero. Calibration 1 used default reasoning. After length stops we requested chat_template_kwargs.enable_thinking=false equally in both arms for calibration 2 and holdout, retaining the same 12,288 cap and tasks. Both calibrations are shown. The reasoning setting may affect baseline arithmetic as well as latency. One request per case per arm per stage, including both pages when present. The text arm receives PDF text, CSV and split JSON. The vision arm receives only page images, then Python checks the transcription against the files. The paired comparison changes both vision and verification. It cannot isolate their separate effects.",
        "A missing required seed is a discrepancy under the printed protocol. Incomplete evidence abstains. Contradictions take precedence. Unscored attempts stay in accuracy denominators and cannot be true positives. Precision and recall target DISCREPANCY. FPR counts only clean controls predicted DISCREPANCY. Latency measures HTTP round trips, p50 is median and p95 nearest rank.",
        "Usage pricing in USD per million tokens: 0.30 input, 0.06 cached when identified, 0.90 completion. Costs exclude tax. The runner encumbers a full context and output ceiling with a 20% cushion before each send. Unresolved attempts retain that amount. No paid fallback or deployment. Raw visible outputs, usage and reasoning lengths are in eval/results. No private reasoning text is retained.",
        "Synthetic benchmark only. The studies use controlled templates and simplified records. The deliberately enriched error prevalence does not estimate production prevalence. A correct verdict alone does not prove every claim was recovered.",
    ]
    Path("docs/benchmark_report.md").write_text(
        "\n\n".join(out) + "\n", encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    report()
