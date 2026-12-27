# Errata

Every table, figure, and split checked against the raw data.

## Inspiration

A reviewer can search for a typo in a paragraph. How do you search for a bar drawn five points too high? In our Figure 1 example, the control and the faulty paper share the same text layer. Only the chart changes. We wanted a student researcher to find the error and show a coauthor exactly how to reproduce it.

## What it does

Open Figure mismatch, select the red finding and expand its proof. The proposed method shows 95%. Its three observations average 90%. Switch to Split leakage to see id001 and id002 shared between training and test. When an ablation lacks supporting data, the desk returns ABSTAIN. Export Markdown or JSON to keep the evidence with the review.

## How we built it

We render PDF pages and send the images and CSV headers directly to `nvidia/Nemotron-3.5-Super-VL` on Nebius Token Factory, with zero inference routers. The model extracts claims and locations. Pure Python recomputes metrics and checks the split manifest. Each card ties a verdict to a rule, source and calculation. The five examples replay recorded extractions, so anyone can rerun validation for free. A live upload requires a personal Nebius key held in memory for that request. Use public or synthetic material only.

## Challenges we ran into

Each study used a fresh SHA-256-locked set of 40 synthetic papers. Errata and the text-only baseline scored 72.5% and 65.0% on v1. Chart titles confused column mapping, and percent signs on axes confused precision. We fixed both. On v2, exact chart localization reached 8/8, yet overall accuracy fell to 55.0% against 60.0%. Treating “All” as a literal category produced empty tables. We added guarded aggregate handling and explicit count extraction.

On v3, C08, C12 and C16 returned ABSTAIN because the macro-F1 extraction omitted `prediction_column` when the CSV used `output`. This cost one clean verdict and two missed discrepancies. The frozen results retain all three.

## Accomplishments

On v3, Errata scored 37/40 (92.5%) versus 22/40 (55.0%) for the same model judging PDF text, CSV and splits directly. Errata found 22 of 24 discrepancies with 22/22 precision. It flagged 0/10 clean papers versus 10/10 for the baseline, isolated the exact wrong mark in 8/8 charts and identified the right evidence gap in 6/6 cases. The comparison tests vision and deterministic verification together. Synthetic papers cannot establish performance on arbitrary published research.

## Nebius Token Factory partner feedback

Across 329 direct calls, three things stood out.

- Our initial spike averaged 1,923 completion tokens per page. Those receipts lack a reasoning breakdown. In calibration, three text-baseline responses truncated with reasoning enabled. Disabling it eliminated truncations on the repeat. A structured JSON vision example showing reasoning controls and token accounting would help.
- Direct vision inference made interactive review practical. The v3 Errata arm averaged 2.35 seconds and about $0.0012 per paper ($0.0487 for 40 before tax).
- Balance deductions appeared before itemized usage during rapid tests. A visible last-updated time for the usage table would make reconciliation easier.

## What we learned and what’s next

Measure whether a reviewer can locate the exact wrong mark and explain each abstention. A correct verdict alone can conceal the wrong reason. Next we would test author-supplied column mappings and more varied public papers.

## Built With

Python, FastAPI, PDFium, JavaScript, Docker, Render, Nebius Token Factory, NVIDIA Nemotron.

## Try it and reproduce

[MIT repository](https://github.com/Aarush2099/errata) · [Frozen report](benchmark_report.md)

[Open the Errata audit desk](https://errata-audit.onrender.com/). Allow 30–60 seconds for a Render Free cold start. Choose a sample and click Reverify. The recorded model cost is historical.

```sh
git clone https://github.com/Aarush2099/errata.git
cd errata
uv venv --python 3.12
uv pip install -r requirements.txt
uv run --no-project --offline python -m unittest discover -s tests -v
uv run --no-project --offline python -m src.web.app
```

Open http://127.0.0.1:8000/ and select Benchmark. These commands run offline checks and the desk without repeating paid inference.
