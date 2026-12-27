"""Deterministic study factory. Never regenerate a frozen split."""

import csv, io, json, os, random, statistics
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP

ROOT = Path(__file__).resolve().parents[1] / "fixtures/benchmark_52"
os.environ["MPLCONFIGDIR"] = str(ROOT.parents[1] / ".cache")
from matplotlib.figure import Figure
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

DEV = "canopy rainfall peatland turbidity frost runoff pollen estuary snowfall watershed wetland drought".split()
HOLD = "tram freight metro bicycle highway bridge tunnel bus rail ferry parcel airport pavement crane harbour elevator scooter taxi depot warehouse conveyor runway cargo sidewalk turnstile platform dispatch routing traffic junction tollway parking crossing viaduct shuttle sidewalk-access monorail vehicle fleet shipping".split()
KINDS = [
    "standard near zero mean count round mixed missing bar line absent na".split(),
    "standard near zero bom percent cleanline cleanbars cleanpair cleanf1 cleanstd mean f1 count round mean2 f1b count2 round2 overlap val mixed duplicate drop missing null extra bar grouped line line2 grouped2 bar2 line3 grouped3 absent unavailable na dash empty external".split(),
]


def rounded(x, d=2):
    return str(D(str(x)).quantize(D(1).scaleb(-d), rounding=ROUND_HALF_UP))


def write_case(group, index, topic, kind):
    split = ["dev-12", "holdout-40"][group]
    seed = 401 + index + group * 10000
    rng = random.Random(seed)
    folder = ROOT / split / f"{'HD'[1 - group]}{index + 1:02}"
    folder.mkdir(parents=True, exist_ok=True)
    n = (
        [32, 50, 74, 40, 36, 50, 52, 67, 56, 65, 28, 34][index]
        if not group
        else 25 + (index * 37) % 96
    )
    if group and index == 9:
        n = 120
    if group and kind in ["near", "round", "round2"]:
        n = 60 + 2 * index
    cat = next(
        name
        for cutoff, name in zip(
            ([3, 6, 8, 10, 12], [10, 18, 26, 34, 40])[group],
            ["clean", "table", "split", "figure_mismatch_bug", "insufficient"],
        )
        if index < cutoff
    )
    target = {"clean": "PASS", "insufficient": "ABSTAIN"}.get(cat, "DISCREPANCY")
    two = kind.endswith("2") or kind == "zero" or index % 3 == 1 and kind != "standard"
    title = topic.capitalize() + (
        " monitoring under seasonal drift"
        if not group
        else " demand under network shift"
    )
    metric = "reliability" if not group else "confidence"
    center = rng.randint(640, 860)
    nums = [rng.randint(center - 95, center + 95) for _ in range(n)]
    if kind in ("near", "round", "round2"):
        mid = 844 if kind == "near" else 846
        deltas = [rng.randint(5, 98) for _ in range(n // 2)]
        nums = [mid + d for d in deltas] + [mid - d for d in deltas]
        rng.shuffle(nums)
    ids = list(range(seed * 10, seed * 10 + n))
    rows = []
    for j, x in enumerate(nums):
        y = rng.randrange(2)
        rows.append(
            dict(
                id=ids[j],
                zone="ABC"[j % 3],
                actual=y,
                predicted=y if rng.random() < 0.8 else 1 - y,
                **{
                    metric: f"{x / 1000:.3f}",
                    "reference": f"{rng.randint(510, 780) / 1000:.3f}",
                },
            )
        )
    shuffled = ids.copy()
    rng.shuffle(shuffled)
    m = dict(
        train=shuffled[: n * 6 // 10],
        val=shuffled[n * 6 // 10 : n * 8 // 10],
        test=shuffled[n * 8 // 10 :],
        seed=0 if kind == "zero" else seed,
    )
    if kind in ("mixed", "overlap", "val"):
        victim = m["val" if kind == "val" else "train"][1]
        m["test"].append(" " + str(victim) + " " if kind == "mixed" else victim)
    if kind == "duplicate":
        m["val"].append(m["val"][0])
    if kind == "drop":
        rows.pop()
    if kind == "extra":
        m["train"].pop()
    if kind == "missing":
        del m["seed"]
    if kind == "null":
        m["seed"] = None
    if kind in ("na", "dash"):
        rows[2][metric] = "N/A" if kind == "na" else "--"
    (folder / "splits.json").write_text(
        json.dumps(m, indent=2) + "\n", encoding="ascii"
    )
    with (folder / "data.csv").open(
        "w", encoding="utf-8-sig" if kind == "bom" else "utf8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    claims = []

    def add(name, value, col, op="mean", zone="", source="table"):
        claims.append(
            dict(
                label=name,
                reported_raw=str(value),
                column=col,
                metric=op,
                zone=zone,
                source_type=source,
                page=2 if two and op != "n" else 1,
            )
        )

    add("Observations", len(rows) + (3 if kind.startswith("count") else 0), "id", "n")
    if kind in ("cleanf1", "f1", "f1b"):
        f1 = sum(
            sum(r["actual"] == r["predicted"] == k for r in rows)
            / sum((r["actual"] == k) + (r["predicted"] == k) for r in rows)
            for k in [0, 1]
        )
        add(
            "Macro F1",
            rounded(f1 + (0 if kind == "cleanf1" else 0.037), 3),
            "actual",
            "macro_f1",
        )
    elif kind == "cleanstd":
        add("Sample std", rounded(statistics.stdev(nums) / 1000, 3), metric, "std")
    elif kind in ("near", "round", "round2"):
        add("Mean", "0.84", metric)
    elif kind in ("absent", "unavailable", "external"):
        add(
            "Mean",
            rounded(rng.uniform(0.5, 0.8)),
            ["ablation", "transfer", "external"][
                ["absent", "unavailable", "external"].index(kind)
            ],
        )
    elif kind == "empty":
        add("Mean", "0.72", metric, "mean", "D")
    elif kind in ("na", "dash"):
        add("Mean", rounded(center / 1000), metric)
    else:
        avg = sum(D(r[metric]) for r in rows) / len(rows)
        if kind.startswith("mean"):
            avg += D(".043")
        add(
            "Mean",
            rounded(avg * 100, 1) + "%"
            if kind == "percent" or index % 4 == 0
            else rounded(avg, 3),
            metric,
        )
    graph = cat == "figure_mismatch_bug" or kind in (
        "cleanline",
        "cleanbars",
        "cleanpair",
        "standard",
        "zero",
        "mean",
        "f1",
        "overlap",
        "extra",
        "missing",
        "external",
    )
    bad = None
    if graph:
        shape = (
            "line"
            if "line" in kind or kind in ("mean", "zero")
            else "grouped"
            if "group" in kind or kind in ("cleanpair", "f1")
            else "bar"
        )
        fig = Figure(figsize=(7, 3.1), layout="constrained")
        ax = fig.subplots()
        for k, col in enumerate(
            [metric, "reference"] if shape == "grouped" else [metric]
        ):
            ys = []
            for j, z in enumerate("ABC"):
                group_rows = [D(r[col]) for r in rows if r["zone"] == z]
                raw = rounded(sum(group_rows) * 100 / len(group_rows), 1)
                if (
                    cat == "figure_mismatch_bug"
                    and k == (1 if shape == "grouped" else 0)
                    and j == index % 3
                ):
                    bad = rounded(D(raw) + D("7.3"), 1)
                    raw = bad
                add("Mean", raw + "%", col, "mean", z, "figure")
                ys.append(float(raw))
            if shape == "line":
                ax.plot(range(3), ys, "o-", color="#194b55")
                for j, v in enumerate(ys):
                    ax.text(j, v + 3, f"{v:.1f}", ha="center")
                ax.set_xlim(-0.28, 2.28)
            else:
                bars = ax.bar(
                    [
                        j + (k - 0.5) * 0.36 if shape == "grouped" else j
                        for j in range(3)
                    ],
                    ys,
                    width=0.34 if shape == "grouped" else 0.55,
                    color=["#194b55", "#ad7349"][k],
                    label=col,
                )
                ax.bar_label(bars, fmt="%.1f", padding=3)
        ax.set(
            ylim=(0, 110),
            ylabel="Mean (%)",
            xlabel="Zone",
            xticks=[0, 1, 2],
            xticklabels=list("ABC"),
        )
        if shape == "grouped":
            ax.legend(ncol=2, loc="lower center")
        ax.spines[["top", "right"]].set_visible(False)
        buf = io.BytesIO()
        fig.savefig(buf, dpi=175, format="png")
    doc = Canvas(str(folder / "paper.pdf"), pagesize=(612, 792), invariant=1)
    doc.setTitle(title)

    def text(y, s, size=12, x=48, bold=False):
        doc.setFont(
            ("Helvetica" if group else "Times")
            + ("-Bold" if bold else "" if group else "-Roman"),
            size,
        )
        doc.drawString(x, y, s)

    def header(p):
        text(
            746,
            (
                "OPERATIONS RESEARCH    /    MOBILITY"
                if group
                else "ENVIRONMENTAL METHODS    /    FIELD NOTES"
            )
            + f"                                      {p}",
            10,
        )
        doc.line(48, 735, 564, 735)
        text(700, title, 19, bold=True)
        text(35, "Synthetic study   /   audit copy", 9)

    def table(y, number, items):
        text(y, f"Table {number}    |    Cohort estimates", 14, bold=True)
        doc.line(48, y - 10, 564, y - 10)
        for j, row in enumerate(
            [("Statistic", "CSV field", "Scope", "Reported")] + items
        ):
            for x, v in zip(
                ([54, 196, 328, 484] if group else [54, 180, 350, 465]), row
            ):
                text(y - 30 - j * 23, v, 11, x, j == 0)
        doc.line(48, y - 40 - len(items) * 23, 564, y - 40 - len(items) * 23)

    header(1)
    text(657, "Study design" if group else "Sampling protocol", 14, bold=True)
    text(
        634,
        "We evaluated independent observations from three zones in the "
        + topic
        + " study.",
        11,
    )
    text(
        616,
        "Each ID must appear exactly once across train, val and test and once in the CSV.",
        11,
    )
    text(
        598,
        "The split file must record a non-null seed. Zero is valid. IDs are trimmed strings.",
        11,
    )
    text(
        580,
        "All estimates use the full cohort unless a zone is specified. Missing values preclude",
        11,
    )
    text(
        562,
        "verification. Means use fractions, percentages scale by 100. Round half up as printed.",
        11,
    )
    text(
        544,
        "For classification use actual and predicted, averaging class F1 equally.",
        11,
    )
    items = [
        (
            c["label"],
            c["column"],
            "zone " + c["zone"] if c["zone"] else "All",
            c["reported_raw"],
        )
        for c in claims[:2]
    ]
    table(500, 1, items[:1] if two else items)
    if two:
        text(370, "Analysis plan", 15, bold=True)
        text(
            345,
            "We retained individual observations to inspect variation between geographic strata.",
        )
        text(
            325,
            "The following page reports the pooled estimate and any regional comparisons.",
        )
        doc.showPage()
        header(2)
        table(630, 2, items[1:])
    if graph:
        top = 485 if two else 365
        text(
            top,
            "Figure 1    |    Mean "
            + metric
            + (" and reference" if shape == "grouped" else "")
            + " by zone (%)",
            13,
            bold=True,
        )
        doc.drawImage(ImageReader(buf), 50, top - 244, width=510, height=226)
        text(
            top - 267,
            "Values above marks are the reported estimates. Each zone uses its own rows.",
            10,
        )
    else:
        text(330, "Interpretation", 15, bold=True)
        text(
            305,
            "The reported estimate summarizes the specified cohort without reweighting.",
            11,
        )
        text(
            286,
            "The results describe this sample only. No extrapolation to new sites is intended.",
            11,
        )
    doc.save()
    truth = dict(
        title=title,
        seed=seed,
        category=cat,
        kind=kind,
        verdict=target,
        bad=bad,
        pages=1 + int(two),
        claims=claims,
    )
    (folder / "truth.json").write_text(
        json.dumps(truth, indent=2) + "\n", encoding="ascii"
    )


if __name__ == "__main__":
    if (ROOT / "holdout_40_manifest.sha256").exists():
        raise SystemExit("Frozen")
    for g, topics in enumerate((DEV, HOLD)):
        for i, (topic, kind) in enumerate(zip(topics, KINDS[g], strict=True)):
            write_case(g, i, topic, kind)
