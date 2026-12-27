"""Generate the five synthetic studies without network access."""

import json
import os
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ["MPLCONFIGDIR"] = str(ROOT / ".cache")
from matplotlib.figure import Figure
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas


def generate(case):
    folder = ROOT / "fixtures" / "spike_5" / case
    folder.mkdir(exist_ok=True)
    (folder / "metrics.csv").write_text(
        "seed,macro_f1,baseline,accuracy,n_test\n11,82,79,89,200\n22,84,80,90,200\n33,86,81,91,200\n",
        encoding="ascii",
    )
    ids = [f"id{i:03}" for i in range(1000)]
    test = ids[800:]
    if case == "split_leakage_bug":
        test[:2] = ids[1:3]
    (folder / "splits.json").write_text(
        json.dumps(
            {
                "train": ids[:700],
                "val": ids[700:800],
                "test": test,
                "evaluation": "macro_f1_unweighted",
            },
            indent=2,
        )
        + "\n",
        encoding="ascii",
    )
    pdf = Canvas(str(folder / "paper.pdf"), pagesize=(612, 792), invariant=1)
    pdf.setTitle("Calibration under label imbalance")

    def line(y, width=0.55):
        pdf.setLineWidth(width)
        pdf.line(56, y, 556, y)

    def label(y, s, size=12, font="Times-Roman", x=56):
        pdf.setFont(font, size)
        pdf.drawString(x, y, s)

    pdf.setFillColorRGB(0.095, 0.095, 0.106)
    label(
        738,
        "SYNTHETIC STUDY     /     CLASSIFICATION                                         RESEARCH NOTE     01",
        10,
        "Helvetica",
    )
    line(725)
    label(683, "Calibration under label imbalance", 29, "Times-Bold")
    label(
        658,
        "A paired evaluation of two classifiers on a fixed synthetic cohort",
        15,
        "Times-Italic",
    )
    label(612, "1    Methods", 17, "Times-Bold")
    label(
        588,
        "We compared a linear baseline with a calibrated classifier. Train, validation and test IDs were",
    )
    label(
        570,
        "disjoint. Each run used the same test set (n = 200) and one of three random seeds (11, 22, 33).",
    )
    label(
        552,
        "We report the unweighted mean of per-run macro-F1 scores. All metrics are percentages.",
    )
    if case == "insufficient_evidence_abstain":
        label(
            532, "An external ablation achieved 76.00% accuracy on a separate cohort."
        )
    label(488, "Table 1.   Calibrated classifier performance", 14, "Times-Bold")
    line(476, 1)
    for x, h, v in [
        (64, "Estimator", "Calibrated"),
        (273, "Runs", "3"),
        (
            398,
            "Mean macro-F1 (%)",
            "87.00" if case == "table_arithmetic_bug" else "84.00",
        ),
    ]:
        label(455, h, 12, "Times-Italic", x)
        label(427, v, 12, "Times-Roman", x)
    line(446)
    line(416, 1)
    fig = Figure(figsize=(6.8, 3.55), layout="constrained")
    ax = fig.subplots()
    vals = [80, 95 if case == "figure_mismatch_bug" else 90]
    bars = ax.bar(
        ["Baseline", "Proposed"], vals, width=0.52, color=["#83858b", "#25282b"]
    )
    ax.set(ylim=(0, 105), ylabel="Mean accuracy (%)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#e4e2dc")
    ax.bar_label(bars, fmt="%.2f", padding=3, fontsize=12)
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=220)
    pdf.drawImage(ImageReader(buf), 56, 128, width=500, height=261)
    label(
        102,
        "Figure 1.   Test accuracy averaged across the paired runs.",
        13,
        "Times-Italic",
    )
    line(64)
    label(44, "Synthetic data only", 10, "Times-Italic")
    label(44, "1", 10, x=549)
    pdf.save()


if __name__ == "__main__":
    for case in (
        "clean_control",
        "table_arithmetic_bug",
        "split_leakage_bug",
        "figure_mismatch_bug",
        "insufficient_evidence_abstain",
    ):
        generate(case)
