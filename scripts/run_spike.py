"""Dry by default. A live attempt reserves the entire batch before sending."""

import argparse
import json
import os
import sys
from decimal import Decimal as D
from pathlib import Path

from dotenv import dotenv_values
from jsonschema import ValidationError

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from fixtures.expected import cases
from src.extractor import CAP, CONTEXT, MODEL, parse, payload, render, request
from src.validator import ROOT, audit, read_data


def cost(i, o):
    return (D(".30") * i + D(".90") * o) / 1000000


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--verified-free-usd", type=D, default=D(0))
    args = parser.parse_args()
    batch = cases()
    reserve = cost(CONTEXT, CAP) * 5 * D("1.20")
    print(f"Requested {MODEL} | max input incl. image {CONTEXT} | output cap {CAP}")
    print(f"5 calls reserved incl. 20% cushion: ${reserve:.8f} | limit $2")
    if len(batch) != 5 or reserve > 2:
        sys.exit("Budget check failed")
    bodies = {case: payload(render(ROOT / case / "paper.pdf")) for case, _, _ in batch}
    if not args.live:
        print("DRY RUN | case | offline verdict | expected")
        for case, expected, truth in batch:
            verdict = audit(truth, *read_data(ROOT / case))["verdict"]
            print(f"{case} | {verdict} | {expected}")
            if verdict != expected:
                sys.exit("Offline mismatch")
        print("5 pages rendered | 0 requests | $0 spent | live metrics unavailable")
        return
    if not args.verified_free_usd.is_finite() or args.verified_free_usd < reserve:
        sys.exit("Verify usable free credit before running")
    key = os.getenv("NEBIUS_API_KEY") or dotenv_values(
        BASE / ".env", interpolate=False, encoding="utf-8-sig"
    ).get("NEBIUS_API_KEY")
    if not key or not key.isascii() or any(c.isspace() for c in key):
        sys.exit("Missing or invalid local key")
    local = BASE / "local"
    local.mkdir(exist_ok=True)
    try:
        (local / "day1.lock").open("x").close()
    except FileExistsError:
        sys.exit("Batch already reserved. Reconcile spend before another attempt.")
    total = D(0)
    correct = 0
    print(
        "case | HTTP | model | exact fields | verdict | expected | seconds | in | out | USD"
    )
    for case, expected, truth in batch:
        try:
            reply, elapsed = request(bodies[case], key)
            usage = reply["usage"]
            i, o = usage["prompt_tokens"], usage["completion_tokens"]
            if reply["model"] != MODEL or not (
                type(i) == type(o) == int and 0 < i <= CONTEXT and 0 <= o <= CAP
            ):
                raise ValueError
        except Exception as exc:
            sys.exit(
                str(exc)
                if type(exc) == RuntimeError and str(exc).startswith("HTTP ")
                else "Request or model/usage verification failed. Spend unknown. Stopped."
            )
        total += cost(i, o)
        score = "invalid"
        verdict = "EXTRACTION_ERROR"
        try:
            claims = parse(reply)
            hits = sum(c in truth for c in claims)
            score = f"{hits}/{max(len(claims), len(truth))}"
            if {c["field"] for c in claims} == {c["field"] for c in truth}:
                report = audit(claims, *read_data(ROOT / case))
                verdict = report["verdict"]
                (local / (case + ".json")).write_text(json.dumps(report, indent=2))
                if case == "clean_control":
                    print(
                        "Clean false positives:",
                        sum(c["verdict"] == "DISCREPANCY" for c in report["cards"]),
                    )
        except (KeyError, ValueError, IndexError, TypeError, ValidationError):
            pass
        correct += verdict == expected
        print(
            f"{case} | 200 | {MODEL} | {score} | {verdict} | {expected} | {elapsed:.2f} | {i} | {o} | {cost(i, o):.8f}",
            flush=True,
        )
    print(
        f"Verdicts {correct}/5 | estimated pre-tax ${total:.8f} | 50 projected ${total * 10:.8f}"
    )


if __name__ == "__main__":
    main()
