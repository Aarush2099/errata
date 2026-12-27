import csv, io, hashlib, json
from collections import Counter
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP
from statistics import stdev
from src.schemas import check
from src.validator import normalized


def card(c, rule, v, expected, proof, cols=(), tab="csv", hint=None):
    label = c.get("label", rule)
    item = dict(
        rule_id=rule,
        page=c.get("page", 1),
        source_type=c.get("source_type", "text"),
        bbox=c.get("bbox"),
        label=label,
        extracted_claim=str(c.get("reported_raw", "Unavailable")),
        expected_from_data=str(expected),
        raw_evidence=proof,
        reproduce_hint=hint
        or (
            "Inspect " + ", ".join(cols) + " in the CSV."
            if cols
            else "Review the source page and supplied files."
        ),
        columns=list(cols),
        tab=tab,
        verdict=v,
        severity={
            "PASS": "INFO",
            "ABSTAIN": "LOW",
            "DISCREPANCY": "HIGH" if rule.startswith("SPLIT") else "MEDIUM",
        }[v],
    )
    item["card_id"] = hashlib.sha256(
        json.dumps(item, sort_keys=True).encode()
    ).hexdigest()[:16]
    check("IssueCard", item)
    return item


class Rows(list):
    error = ""


def read_csv(raw):
    rows = Rows()
    try:
        reader = csv.reader(
            io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True
        )
        headers = [v.strip() for v in next(reader, [])]
        if not headers or not all(headers):
            raise ValueError("Missing CSV header")
        if len(set(headers)) != len(headers):
            raise ValueError("Duplicate CSV headers")
        if len(headers) > 256:
            raise ValueError("More than 256 columns")
        for line in reader:
            if not line:
                continue
            if len(line) != len(headers):
                raise ValueError("Unequal CSV row width")
            if len(rows) >= 50000:
                raise ValueError("More than 50000 rows")
            rows.append(dict(zip(headers, map(str.strip, line))))
        if not rows:
            raise ValueError("No CSV data rows")
    except (UnicodeError, csv.Error):
        rows.clear()
        rows.error = "Unreadable UTF-8 CSV"
    except ValueError as exc:
        rows.clear()
        rows.error = str(exc)
    return rows


def number(x):
    s = str(x).strip()
    v = D(s.removesuffix("%"))
    if not v.is_finite() or abs(v.adjusted()) > 100:
        raise ValueError("Non-finite or out-of-range number")
    return v / 100 if s.endswith("%") else v


from src.validator.mapping import resolve, scale


def evaluate(c, rows):
    c = dict(c)
    c.pop("_aggregates", None)
    result = _evaluate(c, rows)
    if c.get("_aggregates"):
        result["raw_evidence"] += "; normalized_aggregate_filter=" + repr(
            c["_aggregates"]
        )
    return result


def _evaluate(c, rows):
    if rows:
        try:
            c.update(resolve(c, list(rows[0])))
        except (ValueError, TypeError, KeyError) as exc:
            return card(c, "MAPPING", "ABSTAIN", "Unavailable", str(exc))
    m = c["metric"]
    col = c["column"]
    cols = [col]
    rule = m.upper()
    try:
        if getattr(rows, "error", ""):
            raise ValueError(rows.error)
        if c.get("reported_value") is None:
            raise ValueError("Unreadable reported value")
        from src.validator.mapping import scope

        filt, c["_aggregates"] = scope(c.get("filter", {}), rows)
        if rows and any(k not in rows[0] for k in filt):
            raise ValueError("Unknown filter column")
        subset = [r for r in rows if all(r.get(k) == v for k, v in filt.items())]
        n = len(subset)
        if not n:
            raise ValueError("Zero rows in denominator after filtering")

        def values(key):
            if key not in subset[0]:
                raise ValueError("Unmapped column: " + key)
            out = [r[key] for r in subset]
            for i, x in enumerate(out):
                if str(x).strip().lower() in (
                    "",
                    "na",
                    "n/a",
                    "--",
                    "nan",
                    "null",
                    "none",
                ):
                    raise ValueError(f"Missing {key} at selected row {i + 1}: {x}")
            return out

        xs = values(col)
        ratio = m in ("accuracy", "macro_f1", "proportion", "ratio")
        if m == "n":
            result = D(n)
            formula = f"count({col}) = {n}"
        elif m in ("mean", "std"):
            nums = list(map(number, xs))
            if m == "std" and n < 2:
                raise ValueError("Sample std requires at least two rows")
            if m == "mean":
                result = sum(nums) / n
                formula = f"sum({col}) / n = {sum(nums)} / {n}"
            else:
                result = stdev(nums)
                formula = f"sqrt(sum(({col} - {sum(nums) / n})^2) / {n - 1})"
        elif m in ("accuracy", "macro_f1"):
            pred = c.get("prediction", "")
            cols.append(pred)
            ys = values(pred)
            hits = Counter(x for x, y in zip(xs, ys) if x == y)
            if m == "accuracy":
                result = D(sum(hits.values())) / n
                formula = f"count({col} = {pred}) / n = {sum(hits.values())} / {n}"
            else:
                counts = Counter(xs) + Counter(ys)
                result = sum(D(2 * hits[k]) / counts[k] for k in counts) / len(counts)
                formula = (
                    f"mean of 2TP / (true + predicted) over {len(counts)} labels: "
                    + ", ".join(
                        f"{k}={2 * hits[k]}/{counts[k]}" for k in list(counts)[:20]
                    )
                )
        elif m in ("ratio", "proportion"):
            positive = c.get("positive", "1")
            numerator = xs.count(positive)
            denom = c.get("denominator", n) if m == "ratio" else n
            if denom <= 0:
                raise ValueError("Nonpositive denominator")
            if denom != n:
                return card(
                    c,
                    "DENOMINATOR",
                    "DISCREPANCY",
                    str(n),
                    f"Declared denominator {denom} differs from {n} selected rows; filter={filt}",
                    cols,
                )
            result = D(numerator) / denom
            formula = f"count({col} = {positive}) / n = {numerator} / {denom}"
        else:
            raise ValueError("Unsupported metric")
        raw = c["reported_raw"].strip()
        shown = D(raw.removesuffix("%"))
        if number(c["reported_value"]) != shown and number(
            c["reported_value"]
        ) != number(raw):
            raise ValueError("Reported value disagrees with transcription")
        if not shown.is_finite() or abs(shown.as_tuple().exponent) > 100:
            raise ValueError("Invalid reported precision")
        percent = raw.endswith("%") or c["unit"] in ("%", "percent")
        if percent:
            result *= 100 if ratio else scale(xs, c.get("csv_unit"))
            if not c["reported_raw"].endswith("%"):
                c = dict(c, reported_raw=c["reported_raw"] + "%")
        elif c["unit"] == "fraction" and not ratio and 1 < abs(result) <= 100:
            result /= 100
        if m == "n" and shown != shown.to_integral():
            raise ValueError("Count must be integral")
        rounded = result.quantize(
            D(1).scaleb(min(0, shown.as_tuple().exponent)), rounding=ROUND_HALF_UP
        )
        proof = f"{formula} = {result}; n={n}; filter={filt}; {col}[:5]={xs[:5]}"
        return card(
            c,
            rule,
            "PASS" if rounded == shown else "DISCREPANCY",
            (
                str(
                    result.quantize(
                        D(1).scaleb(min(-2, shown.as_tuple().exponent - 1)),
                        rounding=ROUND_HALF_UP,
                    )
                )
                + "%"
            )
            if percent
            else str(rounded),
            proof,
            cols,
        )
    except (DecimalException, ValueError, TypeError, KeyError) as exc:
        return card(
            c,
            rule,
            "ABSTAIN",
            "Unavailable",
            str(exc)
            if isinstance(exc, ValueError)
            else "Unreadable numeric cell or claim",
            cols,
        )


def integrity(rows, manifest):
    out = []

    def add(rule, status, expected, detail):
        out.append(
            card(
                {
                    "label": rule.replace("_", " ").title(),
                    "reported_raw": "Manifest check",
                },
                rule,
                status,
                expected,
                detail,
                ["id"] if rule == "SPLIT_ROW_MISMATCH" else [],
                "splits",
                "Compare normalized train, val and test IDs and seed metadata.",
            )
        )

    seeds = (
        [r.get("seed") for r in rows]
        if rows and "seed" in rows[0]
        else [manifest.get("seed")]
    )
    if "seed" in manifest:
        seeds.append(manifest["seed"])
    if any(
        s is None or not str(s).strip() or str(s).lower() in ("nan", "--", "n/a")
        for s in seeds
    ):
        add(
            "MISSING_SEED",
            "ABSTAIN",
            "Seed required",
            "Missing or blank seed in CSV or manifest",
        )
    try:
        groups = normalized(manifest)
    except (TypeError, ValueError, KeyError):
        add(
            "SPLIT_ROW_MISMATCH",
            "ABSTAIN",
            "Unavailable",
            "Missing or invalid train, val or test IDs",
        )
        return out
    counts = sum(groups.values(), Counter())
    shared = [k for k in counts if sum(k in ids for ids in groups.values()) > 1]
    duplicates = [k for ids in groups.values() for k in ids if ids[k] > 1]
    for ids, rule in [(shared, "SPLIT_LEAKAGE"), (duplicates, "SPLIT_DUPLICATE")]:
        if ids:
            add(rule, "DISCREPANCY", f"{len(ids)} IDs", str(ids))
    key = manifest.get("id_column", "id")
    if (
        not isinstance(key, str)
        or not rows
        or key not in rows[0]
        or any(r.get(key) is None or not str(r.get(key, "")).strip() for r in rows)
    ):
        add(
            "SPLIT_ROW_MISMATCH",
            "ABSTAIN",
            "Unavailable",
            "Missing observation ID column or blank ID",
        )
    else:
        raw = {str(r[key]).strip() for r in rows}
        mismatch = raw != set(counts) or len(rows) != len(counts)
        add(
            "SPLIT_ROW_MISMATCH",
            "DISCREPANCY" if mismatch else "PASS",
            f"{len(counts)} unique IDs",
            f"{len(rows)} rows; CSV only {sorted(raw - counts.keys())}; manifest only {sorted(counts.keys() - raw)}",
        )
    return out
