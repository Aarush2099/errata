"""Phase 3B electronics and energy studies. Refuse to replace an existing split."""

import csv, json, random, statistics, io, os, sys
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
os.environ["MPLCONFIGDIR"] = str(BASE / ".cache")
from scripts.chart_measure import V2, passed
from scripts.run_phase3b import history
from matplotlib.figure import Figure
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

TOPICS = "turbine inverter rectifier flywheel capacitor battery transformer insulation charger relay oscillator generator converter diode microgrid resistor thermistor photovoltaic regulator meter sensor actuator compressor turbine-blade resonator electrode heater transducer amplifier switchgear heat-pump boiler membrane magnet rotor busbar circuit-breaker winding storage antenna".split()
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
    f = V2 / f"V{i + 1:02}"
    f.mkdir()
    seed = 873001 + i * 137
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
    title = topic.capitalize() + " response at variable loads"
    n = 26 + (i * 23 + 7) % 94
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
        center = rng.randint(680, 862)
        vals = [center + rng.randrange(-92, 93) for _ in range(n)]
    ids = list(range(seed, seed + n))
    rows = []
    for j, v in enumerate(vals):
        y = rng.choice(["on", "off"])
        rows.append(
            dict(
                sample=ids[j],
                load="KLM"[j % 3],
                observed=y,
                estimated=y if rng.random() < 0.78 else ("on" if y == "off" else "off"),
                yieldrate=f"{v / 1000:.3f}",
                control=f"{rng.randint(498, 730) / 1000:.3f}",
            )
        )
    rng.shuffle(ids)
    m = dict(
        id_column="sample",
        seed=0 if kind == "zero" else seed,
        train=ids[: n // 2],
        val=ids[n // 2 : 3 * n // 4],
        test=ids[3 * n // 4 :],
        units=dict(yieldrate="fraction", control="fraction"),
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
        rows[-2]["yieldrate"] = "N/A" if kind == "na" else "--"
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
                group_by="load" if group else "",
                group=group,
                unit="percent" if raw.endswith("%") else "number",
                prediction="estimated",
                label="Mean " + col + " by load (%)" if fig else col,
            )
        )

    add("count", "sample", str(len(rows) + (2 if kind.startswith("count") else 0)))
    if kind in ("cleanf1", "f1", "f1b"):
        avg = sum(
            D(sum(r["observed"] == r["estimated"] == k for r in rows))
            / sum((r["observed"] == k) + (r["estimated"] == k) for r in rows)
            for k in ["on", "off"]
        )
        add(
            "macro_f1",
            "observed",
            rounded(avg + (D(".026") if kind != "cleanf1" else 0), 3),
        )
    elif kind == "cleanstd":
        add("std", "yieldrate", rounded(statistics.stdev(vals) / 1000, 3))
    elif kind in ("near", "round", "round2"):
        add("mean", "yieldrate", "0.84")
    elif kind in ("absent", "unavailable", "external"):
        add(
            "mean",
            dict(absent="offgrid", unavailable="backup", external="outdoor")[kind],
            rounded(rng.random(), 3),
        )
    elif kind == "empty":
        add("mean", "yieldrate", "0.71", "N")
    elif kind in ("na", "dash"):
        add("mean", "yieldrate", rounded(center / 1000))
    else:
        avg = sum(D(r["yieldrate"]) for r in rows) / len(rows)
        if kind.startswith("mean"):
            avg -= D(".031")
        add(
            "mean",
            "yieldrate",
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
            ["yieldrate", "control"] if shape == "grouped" else ["yieldrate"]
        ):
            ys = []
            for j, g in enumerate("KLM"):
                subset = [D(r[col]) for r in rows if r["load"] == g]
                raw = rounded(sum(subset) * 100 / len(subset), 1)
                if (
                    cat == "figure_mismatch_bug"
                    and j == (i + 1) % 3
                    and k == (i % 2 if shape == "grouped" else 0)
                ):
                    bad = rounded(D(raw) + D("4.0"), 1)
                    raw = bad
                    planted = [1 + int(two), col, "load", g]
                add("mean", col, raw + "%", g, True)
                ys.append(float(raw))
            if shape == "line":
                ax.plot(range(3), ys, "s-", color="#913f27")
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
                    color=["#21445d", "#dc914a"][k],
                    label=col,
                )
                ax.bar_label(bars, fmt="%.1f", padding=4)
        ax.set(
            ylim=(0, 105),
            ylabel="Mean (%)",
            xticks=[0, 1, 2],
            xticklabels=list("KLM"),
            xlabel="Load",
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
        pdf.setFillColorRGB(0.12, 0.24, 0.30)
        pdf.rect(0, 753, 595, 89, fill=1, stroke=0)
        pdf.setFillColorRGB(1, 1, 1)
        text(
            42,
            813,
            "BENCH LOG    /    ENERGY SYSTEMS                                        TECHNICAL NOTE     "
            + str(p),
            10,
        )
        text(42, 774, title, 23, "Times-Bold")
        pdf.setFillColorRGB(0.10, 0.10, 0.12)
        text(
            40, 36, "Experimental engineering     /     synthetic measurement series", 9
        )

    def table(y, idx, items):
        text(42, y, "Table " + str(idx) + "    /    Bench estimates", 16, "Times-Bold")
        pdf.line(42, y - 12, 550, y - 12)
        for j, row in enumerate(
            [("CSV column", "Statistic", "Load", "Estimate")] + items
        ):
            for x, s in zip([48, 190, 345, 454], row):
                text(x, y - 33 - 24 * j, s, 11, "Helvetica" if not j else "Courier")
        pdf.line(42, y - 45 - len(items) * 24, 550, y - 45 - len(items) * 24)

    header(1)
    text(42, 707, "Measurement protocol", 17, "Times-Bold")
    for j, s in enumerate(
        [
            "Each CSV row represents one "
            + topic
            + " trial. Each sample ID must occur once in the file",
            "and exactly once across train, val and test. Compare IDs as trimmed strings.",
            "A non-null seed is mandatory. Zero is valid. Measurements use fractions unless marked %.",
            "Compare means across all rows or the indicated load. Use half-up rounding as printed.",
            "Missing cells prevent verification. Classification uses observed and estimated for macro F1.",
        ]
    ):
        text(42, 680 - j * 17, s)
    items = [
        (
            c["column"],
            {
                "mean": "Mean",
                "count": "Count",
                "std": "Sample std",
                "macro_f1": "Macro F1",
            }[c["metric"]],
            c["group"] or "All",
            c["reported_raw"],
        )
        for c in claims[:2]
    ]
    table(563, 1, items[:1] if two else items)
    if two:
        text(42, 428, "Load analysis", 16, "Times-Bold")
        text(
            42,
            403,
            "We retained the original trial order and aggregated without weighting by run duration.",
        )
        text(
            42,
            384,
            "The second page contains the performance estimate and any load-specific breakdown.",
        )
        pdf.showPage()
        header(2)
        table(695, 2, items[1:])
    if graph:
        y = 534 if two else 412
        text(
            42,
            y,
            "Figure 1   /   Mean yieldrate"
            + (" and control" if shape == "grouped" else "")
            + " by load (%)",
            16,
            "Times-Bold",
        )
        pdf.drawImage(ImageReader(buf), 42, y - 252, width=508, height=228)
        text(
            42,
            y - 280,
            "Read the numerical labels above the marks. Values are percentages for each load.",
            10,
        )
    else:
        text(42, 390, "Scope of inference", 16, "Times-Bold")
        text(
            42,
            364,
            "These observations describe one bench series. Independent runs may differ.",
        )
    pdf.save()
    t = dict(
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
    V2.mkdir(parents=True, exist_ok=False)
    for i, (topic, kind) in enumerate(zip(TOPICS, KINDS, strict=True)):
        generate(i, topic, kind)
