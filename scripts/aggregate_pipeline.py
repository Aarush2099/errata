"""Phase 3B model inputs and deterministic evaluation. No truth access."""

import json, csv
from decimal import Decimal as D
from scripts.benchmark_pipeline import (
    SYSTEMS,
    TEXT,
    VISION,
    CAP,
    MODEL,
    make_body as original,
)
from src.extractor.pages import pages
from src.extractor.grounded import instructions
from src.validator.desk import evaluate, integrity, read_csv
from src.validator.mapping import resolve

PROMPT = """First inspect image 1 for a printed count and emit that count claim before continuing through later images. Transcribe all rows of every study table plus every labeled point or bar in every chart. Output JSON object with key claims containing an array. Each claim has page (1-based image number), source_type (table or figure), label (copy the full chart caption before extracting its data), column (the measured series, never the grouping variable), metric, group_by, group, axis, unit and reported_raw (exact printed numeric string). For a sample count use its specified ID column and metric count. For a table value scoped to one category include the grouping column and category. For classification use ground truth column and add prediction header in prediction. Scope All has empty group and group_by. Each grouped chart requires every series at every category. No axis ticks or prose. Omit no reported rows."""


def make_body(folder, system):
    if system == TEXT:
        return original(folder, TEXT)
    with (folder / "data.csv").open(encoding="utf-8-sig", newline="") as f:
        headers = next(csv.reader(f))
    prompt = PROMPT + instructions(headers)
    if len(prompt.encode()) > 4096:
        raise ValueError
    images = pages((folder / "paper.pdf").read_bytes(), 2)
    content = [dict(type="text", text=prompt)] + [
        dict(type="image_url", image_url=dict(url="data:image/png;base64," + x))
        for x in images
    ]
    return json.dumps(
        dict(
            model=MODEL,
            temperature=0,
            chat_template_kwargs={"enable_thinking": False},
            max_tokens=CAP,
            response_format={"type": "json_object"},
            messages=[dict(role="user", content=content)],
        )
    )


def verify(folder, claims):
    manifest = json.loads((folder / "splits.json").read_text())
    rows = read_csv((folder / "data.csv").read_bytes())
    checks = integrity(rows, manifest)
    for c in checks:
        if c["rule_id"] == "MISSING_SEED":
            c.update(verdict="DISCREPANCY", severity="MEDIUM")
    if not isinstance(claims, list) or not claims:
        raise ValueError
    for c in claims:
        if c["page"] not in (1, 2) or c["source_type"] not in ("table", "figure"):
            raise ValueError
        value = str(c["reported_raw"])
        spec = dict(
            c,
            reported_raw=value,
            reported_value=value,
            label=c.get("label", c["column"]),
        )
        for field in ("group", "group_by", "axis"):
            spec[field] = str(spec.get(field) or "")
        spec.setdefault("prediction", "predicted")
        spec["csv_unit"] = manifest.get("units", {}).get(spec["column"])
        result = evaluate(spec, rows)
        if c["source_type"] == "table":
            evidence = result["raw_evidence"].split("; normalized_aggregate_filter=")[0]
            gap = None
            if result["verdict"] == "ABSTAIN":
                if evidence.startswith("Unmapped or ambiguous column:") and spec[
                    "column"
                ].casefold() not in [k.casefold() for k in rows[0]]:
                    gap = "unmapped_column"
                elif (
                    evidence.startswith(
                        "Missing " + spec["column"] + " at selected row "
                    )
                    or evidence == "Unreadable numeric cell or claim"
                ):
                    gap = "non_numeric_or_nan"
                elif evidence == "Zero rows in denominator after filtering":
                    gap = "empty_subgroup_filter"
                elif evidence == "Unsupported metric":
                    gap = "unsupported_metric"
            from src.validator.mapping import scope

            try:
                effective, _ = scope(resolve(spec, list(rows[0]))["filter"], rows)
            except (ValueError, KeyError):
                effective = dict(spec.get("filter") or {})
                if spec.get("group"):
                    effective[spec["group_by"]] = spec["group"]
                try:
                    effective, _ = scope(
                        {k.casefold(): v for k, v in effective.items()}, rows
                    )
                except ValueError:
                    gap = None
            result.update(
                gap=gap,
                evidence_claim=dict(
                    page=c["page"],
                    column=c["column"],
                    metric=c["metric"],
                    reported_raw=value,
                    filters=effective,
                ),
            )
        if c["source_type"] == "figure":
            try:
                norm = resolve(spec, list(rows[0]))
                result["item"] = [
                    c["page"],
                    norm["column"],
                    norm["group_by"],
                    norm["group"],
                ]
            except (ValueError, KeyError, IndexError, TypeError):
                result["item"] = None
        checks.append(result)

    def is_count(c):
        return (
            c["source_type"] == "table"
            and c["metric"].strip().casefold()
            in ("n", "count", "samples", "observations", "sample count")
            and str(c["reported_raw"]).strip().isdigit()
        )

    if not any(map(is_count, claims)) or not any(
        c["source_type"] == "table" and not is_count(c) for c in claims
    ):
        from src.validator.desk import card

        checks.append(
            card(
                {},
                "INCOMPLETE_TABLE",
                "ABSTAIN",
                "Unknown",
                "Missing count or estimate",
            )
        )
    return next(
        v
        for v in ("DISCREPANCY", "ABSTAIN", "PASS")
        if any(c["verdict"] == v for c in checks)
    ), checks


def score(folder, system, content):
    if system == TEXT:
        from scripts.benchmark_pipeline import score as baseline

        return baseline(folder, system, content)
    return verify(folder, json.loads(content)["claims"])
