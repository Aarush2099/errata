"""Resolve only syntactically explicit names and units."""

import re
from decimal import Decimal as D

PERCENT = re.compile(r"%|\bpercent(?:age)?\b", re.I)


def resolve(c, headers):
    c = dict(c)

    def exact(name):
        matches = [h for h in headers if h.casefold() == name.strip().casefold()]
        if len(matches) != 1:
            raise ValueError("Unmapped or ambiguous column: " + name)
        return matches[0]

    def strip(title):
        title = re.sub(
            r"\s*(?:\(\s*%\s*\)|%|\(?percent(?:age)?\)?)\s*$",
            "",
            title.strip(),
            flags=re.I,
        )
        fields = re.split(r"\s+by\s+", title, flags=re.I)
        return re.sub(r"^mean\s+", "", fields[0], flags=re.I), fields[1] if len(
            fields
        ) == 2 else ""

    raw = c["column"]
    label = c.get("axis", "") + " " + c.get("label", "")
    title = label + " " + raw
    col, group = strip(raw)
    if not group:
        group = strip(c.get("label", ""))[1]
    if raw.strip().casefold() in [h.casefold() for h in headers]:
        col = raw
    if (
        c.get("source_type") == "figure"
        and c.get("group_by")
        and col.casefold() == c["group_by"].casefold()
    ):
        caption = re.sub(r"^.*?\bmean\s+", "Mean ", c.get("label", ""), flags=re.I)
        series, by = strip(caption)
        if not by or exact(by) != exact(col) or exact(series) == exact(col):
            raise ValueError("Unresolved series")
        col = series
    col = exact(col)
    m = c["metric"].lower().strip()
    if m in ("count", "samples", "observations", "sample count"):
        m = "n"
    if m == col.casefold() and re.search(r"\bmean\b", title, re.I):
        m = "mean"
    filters = {}
    for name, value in (c.get("filter") or {}).items():
        key = exact(name)
        if key in filters:
            raise ValueError("Conflicting filter")
        filters[key] = value
        c["group_by"] = key
        c["group"] = value
    key = c.get("group_by", "")
    value = c.get("group", "")
    if group and key and exact(group) != exact(key):
        raise ValueError("Conflicting grouping")
    if value or key or group:
        key = exact(key or group)
        if not value:
            value = filters.get(key)
        if not value or filters.get(key, value) != value:
            raise ValueError("Missing or conflicting group")
        filters[key] = value
    unit = c.get("unit", "").lower()
    percent = bool(
        PERCENT.search(title)
        or str(c["reported_raw"]).endswith("%")
        or unit in ("%", "percent", "percentage")
    )
    if percent and unit == "fraction":
        raise ValueError("Conflicting unit")
    if unit not in ("", "%", "percent", "percentage", "number", "fraction", "count"):
        raise ValueError("Unknown unit")
    if (
        c.get("source_type") == "figure"
        and not percent
        and unit in ("", "number")
        and m in ("mean", "std")
        and not c.get("axis")
    ):
        raise ValueError("Chart scale not specified")
    return dict(
        c, column=col, metric=m, filter=filters, unit="percent" if percent else unit
    )


def scale(values, unit):
    flags = [str(x).strip().endswith("%") for x in values]
    if any(flags) and not all(flags):
        raise ValueError("Mixed CSV units")
    if all(flags):
        return D(100)
    nums = [D(str(x)) for x in values]
    if not all(x.is_finite() and 0 <= x <= 100 for x in nums):
        raise ValueError("Invalid percentage domain")
    if unit == "fraction":
        if max(nums) > 1:
            raise ValueError("Fraction outside unit interval")
        return D(100)
    if unit == "percent":
        return D(1)
    if unit:
        raise ValueError("Unknown CSV unit")
    if max(nums) <= 1:
        return D(100)
    if any(0 < x < 1 for x in nums):
        raise ValueError("Ambiguous CSV units")
    return D(1)


SENTINELS = frozenset({"all", "overall", "total", "combined", "full", "pooled", "*"})


def scope(filters, rows):
    keep = {}
    dropped = {}
    for key, value in filters.items():
        if not rows or any(key not in r for r in rows):
            raise ValueError("Unknown filter column")
        distinct = {
            str(r[key]).strip()
            for r in rows
            if r[key] is not None and str(r[key]).strip()
        }
        val = str(value).strip()
        if val not in distinct and val.casefold() in SENTINELS:
            dropped[key] = val
        else:
            keep[key] = val
    return keep, dropped
