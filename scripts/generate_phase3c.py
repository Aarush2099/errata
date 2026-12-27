"""Phase 3C optical instrumentation studies. Refuse to replace an existing split."""

import csv, json, random, statistics, io, os, sys
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
os.environ["MPLCONFIGDIR"] = str(BASE / ".cache")
from scripts.aggregate_measure import V3, passed
from scripts.run_phase3c import history
from matplotlib.figure import Figure
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

TOPICS = "aperture prism diffraction grating filter reflection spectrum interferometer polarizer mirror lens collimator telescope refraction scatter coating photoarray optical-fibre dispersion photon fluorescence luminance radiance photometry exposure wavefront sensor-noise shutter microscope contrast focus resolution baffle vignetting calibration speckle visibility spectral-line illumination alignment".split()
KINDS = (
    "axis near zero bom percent trace twin cleanf1 cleanstd cleanmean "
    "mean f1 count round mean2 f1b count2 round2 "
    "overlap val mixed duplicate drop missing null extra "
    "bar grouped line grouped2 line2 bar2 grouped3 line3 "
    "absent unavailable na dash empty external"
).split()


def rounded(v, d=2):
    return str(D(str(v)).quantize(D(1).scaleb(-d), rounding=ROUND_HALF_UP))


def generate(i, topic, kind):
    f = V3 / f"C{i + 1:02}"
    f.mkdir()
    seed = 560013 + i * 211
    rng = random.Random(seed)
    cat = next(
        c
        for n, c in zip(
            [10, 18, 26, 34, 40],
            ["clean", "table", "split", "figure_mismatch_bug", "insufficient"],
        )
        if i < n
    )
    two = kind.endswith("2") or kind in (
        "zero",
        "trace",
        "twin",
        "line3",
        "drop",
        "external",
        "null",
        "cleanmean",
        "count",
    )
    title = topic.capitalize() + " stability across optical cohorts"
    n = 27 + (i * 31 + 13) % 92
    if kind in ("near", "round", "round2"):
        n += n % 2
        center = 844 if kind == "near" else 846
        vals = [
            v
            for d in rng.sample(range(1, 108), n // 2)
            for v in (center + d, center - d)
        ]
        rng.shuffle(vals)
    else:
        center = rng.randint(651, 852)
        vals = [center + rng.randrange(-92, 93) for _ in range(n)]
    ids = list(range(seed, seed + n))
    rows = []
    for j, v in enumerate(vals):
        y = rng.choice(["bright", "dim"])
        rows.append(
            dict(
                trial_id=ids[j],
                cohort="PQR"[j % 3],
                target=y,
                output=y
                if rng.random() < 0.78
                else ("bright" if y == "dim" else "dim"),
                signal=f"{v / 1000:.3f}",
                standard=f"{rng.randint(462, 687) / 1000:.3f}",
            )
        )
    rng.shuffle(ids)
    m = dict(
        id_column="trial_id",
        seed=0 if kind == "zero" else seed,
        train=ids[: n // 2],
        val=ids[n // 2 : 3 * n // 4],
        test=ids[3 * n // 4 :],
        units=dict(signal="fraction", standard="fraction"),
    )
    if kind in ("overlap", "mixed", "val"):
        shared = m["val" if kind == "val" else "train"][2]
        m["test"].append(f" {shared} " if kind == "mixed" else shared)
    if kind == "duplicate":
        m["test"].append(m["test"][1])
    if kind == "drop":
        rows.pop()
    if kind == "extra":
        m["val"].pop()
    if kind == "missing":
        del m["seed"]
    if kind == "null":
        m["seed"] = None
    if kind in ("na", "dash"):
        rows[-2]["signal"] = "N/A" if kind == "na" else "--"
    with (f / "data.csv").open(
        "w", encoding="utf-8-sig" if kind == "bom" else "utf8", newline=""
    ) as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (f / "splits.json").write_text(json.dumps(m, indent=2) + "\n", encoding="ascii")
    claims = []

    def add(metric, col, raw, group="", fig=False):
        claims.append(
            dict(
                page=2 if two and metric != "count" else 1,
                source_type="figure" if fig else "table",
                metric=metric,
                column=col,
                reported_raw=raw,
                group_by="cohort" if group else "",
                group=group,
                unit="percent" if raw.endswith("%") else "number",
                prediction="output",
                label="Mean " + col + " by cohort (%)" if fig else col,
            )
        )

    add("count", "trial_id", str(len(rows) + (2 if kind.startswith("count") else 0)))
    if kind in ("cleanf1", "f1", "f1b"):
        avg = sum(
            D(sum(r["target"] == r["output"] == k for r in rows))
            / sum((r["target"] == k) + (r["output"] == k) for r in rows)
            for k in ["bright", "dim"]
        )
        add(
            "macro_f1",
            "target",
            rounded(avg + (D(".026") if kind != "cleanf1" else 0), 3),
        )
    elif kind == "cleanstd":
        add("std", "signal", rounded(statistics.stdev(vals) / 1000, 3))
    elif kind in ("near", "round", "round2"):
        add("mean", "signal", "0.84")
    elif kind in ("absent", "unavailable", "external"):
        add(
            "mean",
            dict(absent="farfield", unavailable="spectral", external="auxiliary")[kind],
            rounded(rng.random(), 3),
        )
    elif kind in ("cleanmean", "bom"):
        subset = [D(r["signal"]) for r in rows if r["cohort"] == "Q"]
        add("mean", "signal", rounded(sum(subset) / len(subset), 3), "Q")
    elif kind == "empty":
        add("mean", "signal", "0.71", "External")
    elif kind in ("na", "dash"):
        add("mean", "signal", rounded(center / 1000))
    else:
        avg = sum(D(r["signal"]) for r in rows) / len(rows)
        if kind.startswith("mean"):
            avg -= D(".031")
        add(
            "mean",
            "signal",
            rounded(avg * 100, 1) + "%"
            if kind in ("percent", "bar", "axis", "mean")
            else rounded(avg, 3),
        )
    graph = cat == "figure_mismatch_bug" or kind in (
        "axis",
        "trace",
        "twin",
        "zero",
        "percent",
        "mean",
        "count",
        "mixed",
        "missing",
        "absent",
    )
    bad = planted = None
    if graph:
        shape = (
            "line"
            if kind.startswith("line") or kind in ("trace", "mean")
            else "grouped"
            if kind.startswith("grouped") or kind in ("twin", "zero", "mixed")
            else "bar"
        )
        fig = Figure(figsize=(7.25, 3.25), layout="constrained")
        ax = fig.subplots()
        for k, col in enumerate(
            ["signal", "standard"] if shape == "grouped" else ["signal"]
        ):
            ys = []
            for j, g in enumerate("PQR"):
                subset = [D(r[col]) for r in rows if r["cohort"] == g]
                raw = rounded(sum(subset) * 100 / len(subset), 1)
                if (
                    cat == "figure_mismatch_bug"
                    and j == (i + 2) % 3
                    and k == ((i + 1) % 2 if shape == "grouped" else 0)
                ):
                    bad = rounded(D(raw) + D("5.3"), 1)
                    raw = bad
                    planted = [1 + int(two), col, "cohort", g]
                add("mean", col, raw + "%", g, True)
                ys.append(float(raw))
            if shape == "line":
                ax.plot(range(3), ys, "s-", color="#284e52")
                ax.set_xlim(-0.32, 2.32)
                for j, v in enumerate(ys):
                    ax.text(j, v + 3, f"{v:.1f}", ha="center")
            else:
                bars = ax.bar(
                    [
                        j + (k - 0.5) * 0.35 if shape == "grouped" else j
                        for j in range(3)
                    ],
                    ys,
                    width=0.33 if shape == "grouped" else 0.48,
                    color=["#7a381b", "#2b6871"][k],
                    label=col,
                )
                ax.bar_label(bars, fmt="%.1f", padding=4)
        ax.set(
            ylim=(0, 105),
            ylabel="Mean (%)",
            xticks=[0, 1, 2],
            xticklabels=list("PQR"),
            xlabel="Cohort",
        )
        if shape == "grouped":
            ax.legend(ncol=2, loc="lower center")
        ax.spines[["top", "right"]].set_visible(False)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=175)
    pdf = Canvas(str(f / "paper.pdf"), pagesize=(595, 842), invariant=1)
    pdf.setTitle(title)

    def text(x, y, s, size=11, font="Helvetica"):
        pdf.setFont(font, size)
        pdf.drawString(x, y, s)

    def header(p):
        pdf.setFillColorRGB(0.37, 0.17, 0.1)
        pdf.rect(25, 756, 5, 68, fill=1, stroke=0)
        pdf.setFillColorRGB(0.18, 0.13, 0.09)
        text(
            42,
            813,
            "OPTICS   /   INSTRUMENTATION                                   FIELD RECORD      "
            + str(p),
            10,
        )
        text(42, 774, title, 23, "Times-Bold")
        pdf.setFillColorRGB(0.10, 0.10, 0.12)
        text(40, 36, "Optical metrology     /     synthetic measurement series", 9)

    def table(y, idx, items):
        text(42, y, "Table " + str(idx) + "    /    Cohort summary", 16, "Times-Bold")
        pdf.setFillColorRGB(0.94, 0.92, 0.89)
        pdf.rect(42, y - 40, 508, 28, fill=1, stroke=0)
        pdf.setFillColorRGB(0.12, 0.12, 0.12)
        for j, row in enumerate(
            [("Statistic", "CSV field", "Cohort", "Value")] + items
        ):
            for x, s in zip([48, 190, 345, 454], row):
                text(x, y - 33 - 24 * j, s, 11, "Helvetica" if not j else "Courier")
        pdf.line(42, y - 45 - len(items) * 24, 550, y - 45 - len(items) * 24)

    header(1)
    text(42, 707, "Methods and replication", 17, "Times-Bold")
    for j, s in enumerate(
        [
            "Each CSV row represents one "
            + topic
            + " trial. Each trial_id must occur once in the file",
            "and exactly once across train, val and test. Compare IDs as trimmed strings.",
            "A non-null seed is mandatory. Zero is valid. Measurements use fractions unless marked %.",
            "Compare means across all rows or the indicated cohort. Use half-up rounding as printed.",
            "Missing cells prevent verification. Classification uses target and output for macro F1.",
        ]
    ):
        text(42, 680 - j * 17, s)
    scope = ["All", "Overall", "Total", "Combined"][i % 4]
    items = [
        (
            {
                "mean": "Mean",
                "count": ["Count", "N", "Samples", "n"][i % 4],
                "std": "Sample std",
                "macro_f1": "Macro F1",
            }[c["metric"]],
            c["column"],
            c["group"] or scope,
            c["reported_raw"],
        )
        for c in claims[:2]
    ]
    table(563, 1, items[:1] if two else items)
    if two:
        text(42, 428, "Cohort analysis", 16, "Times-Bold")
        text(
            42,
            403,
            "We retained the original trial order and aggregated without weighting by run duration.",
        )
        text(
            42,
            384,
            "The second page contains the performance estimate and any cohort-specific breakdown.",
        )
        pdf.showPage()
        header(2)
        table(695, 2, items[1:])
    if graph:
        y = 534 if two else 412
        text(
            42,
            y,
            "Figure 1   /   Mean signal"
            + (" and standard" if shape == "grouped" else "")
            + " by cohort (%)",
            16,
            "Times-Bold",
        )
        pdf.drawImage(ImageReader(buf), 42, y - 252, width=508, height=228)
        text(
            42,
            y - 280,
            "Read the numerical labels above the marks. Values are percentages for each cohort.",
            10,
        )
    else:
        text(42, 390, "Scope of inference", 16, "Times-Bold")
        text(
            42,
            364,
            "These observations describe one optical series. Independent runs may differ.",
        )
    pdf.save()
    gap = {
        "na": "non_numeric_or_nan",
        "dash": "non_numeric_or_nan",
        "empty": "empty_subgroup_filter",
        "absent": "unmapped_column",
        "unavailable": "unmapped_column",
        "external": "unmapped_column",
    }.get(kind)
    t = dict(
        gap=gap,
        title=title,
        seed=seed,
        category=cat,
        kind=kind,
        verdict={"clean": "PASS", "insufficient": "ABSTAIN"}.get(cat, "DISCREPANCY"),
        claims=claims,
        bad=bad,
        planted=planted,
    )
    (f / "truth.json").write_text(json.dumps(t, indent=2) + "\n", encoding="ascii")


if __name__ == "__main__":
    if not passed(history()):
        raise SystemExit("Development gate failed")
    V3.mkdir(parents=True, exist_ok=False)
    for i, (topic, kind) in enumerate(zip(TOPICS, KINDS, strict=True)):
        generate(i, topic, kind)
