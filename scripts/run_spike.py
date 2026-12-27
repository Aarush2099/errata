"""One direct request per fixture. Never replay an attempt."""

import argparse, base64, json, os, sys, struct
from decimal import Decimal as D
from pathlib import Path
from dotenv import dotenv_values

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from fixtures.expected import cases
from src.extractor import (
    MODEL,
    CONTEXT,
    CAP,
    PROMPT,
    StatusError,
    check_chart,
    render,
    payload,
    request,
    parse,
)
from src.validator import ROOT, audit, read_data

INPUT = 13312 + len(PROMPT.encode()) + 2048


def cost(i, o, cached=0):
    return (D(".30") * (i - cached) + D(".06") * cached + D(".90") * o) / 1000000


def reserve(n):
    return cost(INPUT, CAP) * n * D("1.20")


def allowed(spent, n, free):
    # Reserve the remaining expected workload. Independently bound a single
    # unexpected oversized response before allowing the next HTTP request.
    return free.is_finite() and spent * D("1.20") + max(
        reserve(n), cost(CONTEXT, CAP) * D("1.20")
    ) <= min(D(2), free)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--verified-free-usd", type=D, default=D(0))
    args = parser.parse_args()
    batch = cases()
    check_chart()
    print(
        f"{MODEL} | USD/M input 0.30 cached 0.06 output 0.90 | input allowance {INPUT} | output cap {CAP}"
    )
    print(
        f"5-page reserve incl. 20% cushion ${reserve(5):.8f} | hard limit $2 | chart separation OK"
    )
    if len(batch) != 5 or reserve(5) > 2:
        sys.exit("Budget check failed")
    bodies = {}
    for case, expected, truth in batch:
        image = render(ROOT / case / "paper.pdf")
        w, h = struct.unpack(">II", base64.b64decode(image)[16:24])
        if not 0 < min(w, h) <= max(w, h) <= 1600:
            sys.exit("Unsafe dimensions")
        bodies[case] = payload(image), f"{w}x{h}"
        verdict = audit(truth, *read_data(ROOT / case))["verdict"]
        if verdict != expected:
            sys.exit("Offline mismatch")
        if not args.live:
            print(case, verdict, bodies[case][1])
    if not args.live:
        print("Offline only | 0 calls")
        return
    if not allowed(D(0), 5, args.verified_free_usd):
        sys.exit("Insufficient verified credit")
    key = os.getenv("NEBIUS_API_KEY") or dotenv_values(
        BASE / ".env", interpolate=False, encoding="utf-8-sig"
    ).get("NEBIUS_API_KEY")
    if (
        not key
        or not key.isascii()
        or not key.isprintable()
        or any(c.isspace() for c in key)
    ):
        sys.exit("Missing or invalid local key")
    local = BASE / "local"
    local.mkdir(exist_ok=True)
    try:
        (local / "day1.lock").open("x").close()
    except FileExistsError:
        sys.exit("Already attempted")
    total = D(0)
    correct = 0
    print(
        "case_id | expected | live_verdict | match | latency_s | prompt_tokens | completion_tokens | actual_cost_usd | pixels | cached | exact | returned_model"
    )
    for index, (case, expected, truth) in enumerate(batch):
        if not allowed(total, 5 - index, args.verified_free_usd):
            sys.exit("Budget stop")
        body, size = bodies[case]
        try:
            reply, elapsed = request(body, key)
            usage = reply["usage"]
            i, o = usage["prompt_tokens"], usage["completion_tokens"]
            cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
            if not (
                type(i) == type(o) == type(cached) == int
                and 0 < i <= CONTEXT
                and 0 <= o <= CAP
                and 0 <= cached <= i
            ):
                raise ValueError
        except StatusError as exc:
            code = exc.args[0]
            sys.exit(
                f"HTTP {code} | spend unknown"
                if type(code) == int
                else "HTTP error | spend unknown"
            )
        except Exception:
            sys.exit("Request or usage failure | spend unknown")
        price = cost(i, o, cached)
        total += price
        if reply.get("model") != MODEL or i > INPUT:
            sys.exit(
                f"Model or input bound mismatch | usage {i}/{o} | cumulative USD {total}"
            )
        score = "invalid"
        verdict = "ABSTAIN"
        raw = reply["choices"][0]["message"].get("content") or ""
        if key in raw or any(t in raw.lower() for t in ["authorization", "bearer "]):
            sys.exit("Unsafe response withheld")
        (local / (case + ".txt")).write_text(raw, encoding="utf-8")
        try:
            claims = parse(reply)
        except Exception:
            print(case, "invalid, truncated or empty extraction")
            claims = []
        fields = {c["field"] for c in claims}
        wanted = {c["field"] for c in truth}
        hits = sum(c in truth for c in claims)
        score = f"{hits}/{max(len(claims), len(truth))}"
        report = audit(claims, *read_data(ROOT / case))
        if fields == wanted:
            verdict = report["verdict"]
        else:
            print(
                case,
                "missing",
                sorted(wanted - fields),
                "unexpected",
                sorted(fields - wanted),
            )
        (local / (case + ".json")).write_text(json.dumps(report, indent=2))
        if index == 0:
            print(
                "Clean false positives:", int(report["verdict"] == "DISCREPANCY"), "/1"
            )
        match = verdict == expected and fields == wanted
        correct += match
        print(
            f"{case} | {expected} | {verdict} | {match} | {elapsed:.3f} | {i} | {o} | {price:.8f} | {size} | {cached} | {score} | {reply['model']}",
            flush=True,
        )
    print(
        f"Verdicts {correct}/5 | usage USD ${total:.8f} | 50 projected ${total * 10:.8f}"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit("Stopped safely. No retries.")
