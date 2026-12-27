# Errata

Every table, figure, and split checked against the raw data.

Day 1 covers five synthetic single-page studies only. Each paper is paired with
per-seed percentages in metrics.csv and split IDs in splits.json. The schema
uses page, named region and field as the cell or bar reference. The chart is
a raster image. Expected claims in fixtures/expected.py stay local.

## Offline reproduction (PowerShell, Python 3.14)

    uv venv --python 3.14
    uv pip install -r requirements.txt
    .venv\Scripts\python scripts/generate.py
    .venv\Scripts\python -m unittest discover -s tests
    .venv\Scripts\python scripts/run_spike.py

The dry run renders the PDFs and evaluates structured reference claims.
Only live mode measures extraction. See docs/day1_spike_report.md.

## Live safeguards

Verify current serverless rates, usable free Token Factory balance, expiry
and absence of paid fallback before running. Never provision Cloud compute.
Use a process-local NEBIUS_API_KEY or an ignored .env file. Never enter a
secret as a command argument. Add --live and --verified-free-usd followed by
the verified available free amount to the dry command. This amount is a
manual attestation. The runner has no billing API access.

The runner sends only instructions and rendered images directly to Nebius.
It reserves the batch with local/day1.lock and makes no retries. Keep the lock
after any attempt, including timeouts. Reconcile charges before further use.
Local JSON reports are ignored. Never commit credentials or raw responses.

## Design tokens

Preprint Ivory #FAF9F6, Typeset Ink #18181B, Fine Margin Rule #E4E2DC,
Reviewer Red Pencil #DC2626, Verified Match #15803D, Abstain #6B7280.
Newsreader headings, Inter controls and IBM Plex Mono data. Reserve the red
caret and crop-mark grid cell for Phase 2.
