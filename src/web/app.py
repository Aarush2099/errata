from contextlib import closing
import os, json, time, sqlite3
from collections import Counter
from decimal import Decimal as D
from pathlib import Path
from threading import Lock
from functools import lru_cache
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.formparsers import MultiPartParser
from starlette.concurrency import run_in_threadpool
from src.extractor import MODEL, request, CAP, CONTEXT
from src.extractor.pages import pages, decode, body, MAX_LIVE_PAGES
from src.validator import ROOT, audit, read_data
from src.validator.desk import card, read_csv, evaluate, integrity
from scripts.run_spike import cost

STATIC = Path(__file__).parent / "static"
DOCS = ROOT.parents[1] / "docs"
SAMPLES = {p.stem for p in (DOCS / "first_pass").glob("*.json")}
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=STATIC))
windows = {}
lock = Lock()
LIMIT = "Live allowance unavailable. Use a verified preload or provide a session Nebius key."


@app.middleware("http")
async def protect(req, call_next):
    response = await call_next(req)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'"
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/api/samples")
def samples():
    return sorted(SAMPLES)


def pack(name, images, rows, manifest, cards, receipt, claims):
    counts = Counter(c["verdict"] for c in cards)
    groups = {}
    for k in ["train", "val", "test"]:
        ids = manifest.get(k)
        groups[k] = [str(x).strip() for x in ids] if isinstance(ids, list) else []
    ids = Counter(x for values in groups.values() for x in values)
    seeds = list(dict.fromkeys(r["seed"] for r in rows if "seed" in r)) or [
        manifest.get("seed")
    ]
    for i, c in enumerate(cards):
        c["card_id"] += f"-{i}"
    return dict(
        name=name,
        model=MODEL,
        receipt=receipt,
        pages=images,
        rows=rows[:100],
        row_count=len(rows),
        claims=claims,
        splits=groups,
        overlap=[x for x in ids if ids[x] > 1],
        seeds=seeds[:30],
        cards=cards,
        counts=counts,
        verdict=next(v for v in ["DISCREPANCY", "ABSTAIN", "PASS"] if counts[v]),
    )


@lru_cache(maxsize=5)
def sample_image(case):
    return pages((ROOT / case / "paper.pdf").read_bytes())


def preload(case):
    if case not in SAMPLES:
        raise HTTPException(404)
    claims = json.loads((DOCS / "first_pass" / (case + ".json")).read_text())["claims"]
    rows, manifest = read_data(ROOT / case)
    items = []
    for item in audit(claims, rows, manifest)["cards"]:
        c = item["claim"]
        field = c["field"]
        region = c["region"]
        tab = (
            "splits"
            if field in ("n_test", "disjoint", "seeds", "evaluation")
            else "csv"
        )
        box = {
            "Methods": [85, 244, 915, 315],
            "Table 1": [85, 397, 915, 477],
            "Figure 1": [90, 510, 910, 842],
        }[region]
        if field == "external":
            box = [85, 313, 915, 337]
        if field == "mean_f1":
            box = [640, 399, 910, 475]
        if field == "runs":
            box = [425, 399, 610, 475]
        if field == "baseline":
            box = [180, 510, 446, 838]
        if field == "proposed":
            box = [620, 510, 884, 838]
        col = {
            "proposed": "accuracy",
            "mean_f1": "macro_f1",
            "runs": "seed",
            "seeds": "seed",
        }.get(field, field)
        actual, _, expected = item["evidence"]["detail"].partition(" -> ")
        value = c["value"]
        if field in ("proposed", "baseline", "mean_f1", "external"):
            value = f"{value:.2f}%"
            if expected:
                expected = f"{float(expected):.2f}%"
        if field == "disjoint":
            value = "Disjoint" if value else "Overlap"
            expected = (
                "Disjoint"
                if expected == "True"
                else str(len(set(manifest["train"]) & set(manifest["test"])))
                + " shared IDs"
            )
        label = {
            "mean_f1": "Mean macro-F1",
            "proposed": "Proposed accuracy",
            "baseline": "Baseline accuracy",
            "n_test": "Test sample size",
            "disjoint": "Split independence",
            "evaluation": "Evaluation rule",
            "seeds": "Random seeds",
            "runs": "Run count",
            "external": "External ablation",
        }[field]
        meta = dict(
            page=c["page"],
            source_type=region.split()[0].lower() if region != "Methods" else "text",
            label=label,
            reported_raw=str(value),
            bbox=box,
        )
        items.append(
            card(
                meta,
                item["rule"],
                item["verdict"],
                expected or "Unavailable",
                item["evidence"]["detail"],
                [col],
                tab,
                "Compare "
                + region
                + " with "
                + item["evidence"]["source"]
                + " ("
                + col
                + ").",
            )
        )
    log = (DOCS / "day1_spike_report.md").read_text(encoding="utf-8")
    parts = next(
        line for line in log.splitlines() if line.startswith(case + " | ")
    ).split(" | ")
    return pack(
        case,
        sample_image(case),
        rows,
        manifest,
        items,
        dict(
            seconds=float(parts[4]),
            input=int(parts[5]),
            output=int(parts[6]),
            usd=parts[7],
        ),
        claims,
    )


@app.get("/api/samples/{case}")
@app.post("/api/samples/{case}/reverify")
def sample(case: str):
    return preload(case)


@app.get("/api/samples/{case}/export")
def export(case: str, format: str = "json"):
    data = preload(case)
    del data["pages"]
    if format == "json":
        return data
    if format != "md":
        raise HTTPException(400)
    return PlainTextResponse(
        "# Errata / "
        + case
        + "\n"
        + MODEL
        + "\n"
        + json.dumps(data["receipt"])
        + "\n"
        + "\n".join(
            f"## {c['verdict']} / {c['rule_id']} / p. {c['page']}\n{c['label']}: {c['extracted_claim']} vs {c['expected_from_data']}\n\n{c['raw_evidence']}\n\n{c['reproduce_hint']}\n"
            for c in data["cards"]
        ),
        media_type="text/markdown",
    )


def ledger(delta):
    cap = D(os.getenv("ERRATA_MAX_SERVER_SPEND_USD", "1.00"))
    if not cap.is_finite() or cap <= 0:
        raise HTTPException(429, LIMIT)
    path = Path(os.getenv("ERRATA_LEDGER", "local/usage.sqlite3"))
    path.parent.mkdir(exist_ok=True)
    with lock, closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS spend (id INTEGER PRIMARY KEY, usd TEXT)"
        )
        row = db.execute("SELECT usd FROM spend WHERE id=1").fetchone()
        total = (D(row[0]) if row else D(0)) + delta
        if not 0 <= total <= cap:
            raise HTTPException(429, LIMIT)
        db.execute("INSERT OR REPLACE INTO spend VALUES (1,?)", (str(total),))


def req_public():
    return os.getenv("HOST", "127.0.0.1") not in (
        "127.0.0.1",
        "localhost",
        "::1",
    ) or bool(os.getenv("RENDER"))


def server_key_enabled():
    return (
        not req_public()
        and os.getenv("ERRATA_ALLOW_SERVER_KEY", "false").lower() == "true"
        and bool(os.getenv("ERRATA_SERVER_KEY"))
    )


@app.get("/healthz")
def health():
    return dict(status="ok", model=MODEL, server_key_enabled=server_key_enabled())


def run_live(files, byok):
    try:
        images = pages(files["paper.pdf"])
        rows = read_csv(files["data.csv"])
        manifest = json.loads(
            files["splits.json"].decode("utf-8-sig"), parse_constant=lambda _: None
        )
        if not isinstance(manifest, dict):
            raise ValueError
        json.dumps(manifest, allow_nan=False, ensure_ascii=False).encode()
    except Exception:
        raise HTTPException(400, "Check PDF, page limit and split JSON.") from None
    key = byok or (os.getenv("ERRATA_SERVER_KEY") if server_key_enabled() else None)
    if not key:
        raise HTTPException(429, LIMIT)
    if not key.isascii() or not key.isprintable() or " " in key:
        raise HTTPException(400, "Invalid key format")
    hold = cost(CONTEXT, CAP) * D("1.20")
    cards = []
    claims = []
    seconds = inputs = outputs = 0
    usd = D(0)
    for page, image in enumerate(images, 1):
        if not byok:
            ledger(hold)
        try:
            reply, t = request(body(image, page, list(rows[0]) if rows else []), key)
            usage = reply["usage"]
            i, o = usage["prompt_tokens"], usage["completion_tokens"]
            if (
                reply["model"] != MODEL
                or type(i) != int
                or type(o) != int
                or not 0 < i <= CONTEXT
                or not 0 <= o <= CAP
            ):
                raise ValueError
            if key in json.dumps(reply):
                raise ValueError
            price = cost(i, o)
            if not byok:
                ledger(price * D("1.20") - hold)
            seconds += t
            inputs += i
            outputs += o
            usd += price
            extracted, errors = decode(reply, page)
            claims.extend(extracted)
            cards.extend(errors)
            cards.extend(evaluate(c, rows) for c in extracted)
        except Exception:
            raise HTTPException(
                502, "Direct extraction failed. No retry was made."
            ) from None
    cards.extend(integrity(rows, manifest))
    return pack(
        "live",
        images,
        rows,
        manifest,
        cards,
        dict(seconds=round(seconds, 3), input=inputs, output=outputs, usd=f"{usd:.8f}"),
        claims,
    )


class MemoryForm(MultiPartParser):
    spool_max_size = 10000000


@app.post("/api/audit/live")
async def live(req: Request):
    if req.headers.get("sec-fetch-site") in ("cross-site", "same-site") or (
        req.headers.get("origin")
        and req.headers["origin"]
        not in ("https://" + req.headers["host"], "http://" + req.headers["host"])
    ):
        raise HTTPException(403)
    ip = req.client.host
    now = time.monotonic()
    for k in list(windows):
        if windows[k][-1] < now - 60:
            del windows[k]
    history = [t for t in windows.get(ip, []) if t > now - 60]
    if len(history) >= 5:
        raise HTTPException(429, "Five uploads per minute. Use a verified preload.")
    windows[ip] = history + [now]
    limit = 9100000
    if int(req.headers.get("content-length", "0")) > limit:
        raise HTTPException(413, "Upload too large")

    async def stream():
        size = 0
        async for chunk in req.stream():
            size += len(chunk)
            if size > limit:
                raise HTTPException(413, "Upload too large")
            yield chunk

    try:
        form = await MemoryForm(
            req.headers, stream(), max_files=3, max_fields=0
        ).parse()
        files = {}
        try:
            for name, maximum in [
                ("paper.pdf", 5000000),
                ("data.csv", 2000000),
                ("splits.json", 2000000),
            ]:
                file = form[name]
                if file.size > maximum:
                    raise HTTPException(413, "File too large")
                files[name] = await file.read()
        finally:
            await form.close()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            400, "Expected paper.pdf, data.csv and splits.json"
        ) from None
    try:
        return await run_in_threadpool(
            run_live, files, req.headers.get("X-Nebius-Api-Key")
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "Unable to audit these files.") from None


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8000")),
        access_log=False,
        proxy_headers=False,
    )
