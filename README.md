# Errata

Every table, figure, and split checked against the raw data.

## Live demo

[Open the Errata audit desk](https://errata-audit.onrender.com/). Allow 30–60 seconds for a [Render Free](https://render.com/docs/free) cold start. Open Figure mismatch and expand the proof. All five samples and Reverify cost $0. The desk displays historical inference receipts. Only optional live uploads use visitor credits.

### Screenshots from the live desk

[Figure mismatch](docs/screenshots/01-figure-discrepancy-desk.png) · [Split leakage](docs/screenshots/02-split-leakage-audit.png) · [Missing evidence](docs/screenshots/03-fail-closed-abstain.png) · [Benchmark](docs/screenshots/04-frozen-benchmark-evidence.png)

## How a claim is checked

```mermaid
flowchart LR
  A[Rendered pages + CSV headers] --> B[Direct Nebius Token Factory · Nemotron VL]
  B --> C[Pure Python validator]
  D[Raw CSV + splits] --> C
  C --> E[Reproducible issue cards]
```

The extractor calls `nvidia/Nemotron-3.5-Super-VL` directly. A deterministic rule checks each claim against the raw data and returns PASS, DISCREPANCY or ABSTAIN. The web server never needs the project key.

## Frozen synthetic benchmark

| Study | Errata accuracy | Same model, text only | Errata clean false positives |
|---|---:|---:|---:|
| v1 | 29/40 (72.5%) | 26/40 (65.0%) | 1/10 |
| v2 | 22/40 (55.0%) | 24/40 (60.0%) | 0/10 |
| v3 | 37/40 (92.5%) | 22/40 (55.0%) | 0/10 |

Each row uses different papers. On v3, Errata found 22/24 discrepancies with 22/22 precision, localized 8/8 planted chart errors and explained 6/6 evidence gaps. C08, C12 and C16 abstained because macro-F1 extraction omitted the prediction mapping for `output`. See the [frozen report](docs/benchmark_report.md) for limitations and receipts.

## Run the audit desk locally

From C:\dev\errata in PowerShell with Python 3.14 and uv installed:

    uv venv --python 3.14
    uv pip install -r requirements.txt
    .venv\Scripts\python -m src.web.app

Open http://127.0.0.1:8000/ . HOST and PORT override these defaults.
The five sample bundles use the original direct Nemotron responses stored
in docs/first_pass and usage recorded in docs/day1_spike_report.md.
Reverify reads the source files again and runs deterministic Python checks.
No key or network inference is needed. The highlighted regions for preloads
come from known fixture geometry. Live regions depend on model output.

## Verification

    .venv\Scripts\python -m unittest discover -s tests -v
    .venv\Scripts\python scripts/run_spike.py

The second command is the offline Phase 1 reproduction. To regenerate the
synthetic inputs, run .venv\Scripts\python scripts/generate.py first.
The existing five-call live batch has already been used. Keep the local lock.
Only for a separately approved run in a fresh checkout, after checking free
credit and the current rate, set NEBIUS_API_KEY privately and use
`python scripts/run_spike.py --live --verified-free-usd AMOUNT` in the venv,
replacing AMOUNT with the verified free credit. This command spends credits.

Browser smoke test on Windows with Edge and Node, using two terminals.
In the first terminal start the server:

    $env:PORT='8761'
    .venv\Scripts\python -m src.web.app

In the second terminal:

    npm.cmd install --prefix local --ignore-scripts --no-audit --no-fund playwright
    node tests/desk.cjs

The browser test blocks external URLs and live submissions. The API suite
mocks the Nebius transport, including successful multi-page and truncated
responses. The visible Phase 1 JSON files are only 921 to 1,032 bytes and
lack a reasoning-token breakdown, so the reason for the 1,922.8 completion
tokens per page cannot be established from those receipts.

## Live input contract

Use public or synthetic documents. Submit multipart fields paper.pdf,
data.csv and splits.json. The web process never reads the spike .env.
Session keys travel in X-Nebius-Api-Key for one submission and are never
written to disk. Only page PNGs, CSV headers and extraction instructions go to Nebius.
Use HTTPS outside localhost. The direct endpoint is
https://api.tokenfactory.nebius.com/v1/chat/completions.

CSV headers must be unique. Use one row per observation, with id and seed
columns or a seed in the manifest. Use train, val and test arrays of IDs
in the manifest and optionally id_column. The Phase 1 samples instead store
one aggregate row per seed, so their dedicated validator compares n_test
to the manifest and does not treat run IDs as observation IDs.

PageClaim.json defines mappings. The page must identify exact column names
for live mapping. Missing mappings abstain. For accuracy and macro F1,
column is the true label and prediction is the predicted label header.
Macro F1 averages over the union of observed and predicted labels. Standard
deviation uses n minus one. Proportions count positive (default "1") among
filtered rows. A ratio also checks the declared denominator against that
row count. Filter keys match CSV headers and values match trimmed strings.
Scores are rounded half up to reported precision. Use % explicitly for
percentages. The viewer previews the first 100 rows and up to 1,000 IDs
per split. Validation processes up to 50,000 rows and 256 columns.

## Deployment

Dockerfile uses requirements-web.txt and a restricted build context.
Run locally with Docker:

    docker build -t errata-desk .
    docker run --rm -p 127.0.0.1:8000:8000 errata-desk

render.yaml prepares a free Docker web service with automatic deployment
off. Use /healthz to verify server_key_enabled is false.
Do not add a service key to the public service. Non-loopback HOST or RENDER
disables server-key use. The local-only opt-in variable ERRATA_SERVER_KEY
is separate from the spike key. Local server-key calls require ERRATA_ALLOW_SERVER_KEY=true. By default,
ERRATA_MAX_SERVER_SPEND_USD defaults to 1.00. A SQLite ledger at
local/usage.sqlite3 (override ERRATA_LEDGER) reserves one maximum-context
request plus 20% before each call and releases unused headroom after valid
usage. Failed or unknown usage retains its reservation. The ledger must
persist across restarts. BYOK uses the visitor's own account. No retries.
MAX_LIVE_PAGES can lower the four-page cap. Five live submissions per
minute per connecting IP are allowed. With proxy headers disabled, clients
behind one proxy may share the limit. Use one worker.

Fonts are local Latin WOFF2 assets from Fontsource (Newsreader, Inter and
IBM Plex Mono). Their individual OFL notices are in src/web/static/fonts.
