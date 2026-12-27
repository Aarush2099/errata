"""One-shot benchmark. Only finalized or explicitly reserved requests can exist."""

import sys, os, json, argparse, subprocess, threading, time, hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal as D
from pathlib import Path
from dotenv import dotenv_values

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from scripts.chart_pipeline import SYSTEMS, make_body, score, CAP, MODEL
from scripts.run_spike import cost
from src.extractor import request, CONTEXT

ROOT = BASE / "fixtures/benchmark_v2"
OUT = BASE / "eval/phase3b"
MANIFEST = ROOT / "holdout_40_v2_manifest.sha256"
LIMIT = {"dev-12": D(".25"), "holdout-40-v2": D("1.00")}
from scripts.chart_measure import DEV, V2, passed

# Up to 2 x 13,312 vision patches plus 4,096 prompt bytes or
# 24,000 UTF-8 text bytes. Reserve over four times that larger input.
BOUND = 131072
RESERVE = cost(BOUND, CAP) * D("1.20")
lock = threading.Lock()
stop = threading.Event()


def utc():
    return datetime.now(timezone.utc).isoformat()


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=BASE).decode().strip()


def hashes(files):
    return "".join(
        sha(p.read_bytes()) + "  " + p.relative_to(BASE).as_posix() + "\n"
        for p in sorted(files)
        if p.is_file()
    )


def manifest():
    return hashes(V2.rglob("*"))


def code():
    return hashes(
        [
            BASE / p
            for p in git(
                "ls-files", "scripts", "src", "tests", "requirements.txt"
            ).splitlines()
            if p.endswith((".py", ".json", ".txt"))
        ]
    )


def append(path, row):
    with path.open("ab") as f:
        f.write((json.dumps(row, allow_nan=False) + "\n").encode())
        f.flush()
        os.fsync(f.fileno())


def history():
    state = {}
    for path in sorted(
        OUT.glob("*.jsonl"), key=lambda p: p.name != "reservations.jsonl"
    ):
        for line in path.read_text(encoding="utf8").splitlines():
            r = json.loads(line)
            state[r["id"]] = r
    return state


def permitted(state, split, cap):
    def charge(r):
        return (
            D(r["cost_usd"]) * D("1.20") if r.get("cost_usd") is not None else RESERVE
        )

    return sum(
        charge(r) for r in state.values() if r["split"] == split
    ) + RESERVE <= min(LIMIT[split], cap) and sum(
        map(charge, state.values())
    ) + RESERVE <= D("1.25")


def prefix(split):
    return "b2_" if split == "dev-12" else ""


def execute(job):
    folder, system, body = job
    uid = prefix(split) + folder.name + "_" + system
    with lock:
        if uid in state or stop.is_set():
            return
        if not permitted(state, split, args.max_usd):
            stop.set()
            print("Budget stop", uid)
            return
        row = dict(
            id=uid,
            case=folder.name,
            system=system,
            split=split,
            status="reserved",
            reserved_usd=str(RESERVE),
            request_sha256=sha(body.encode()),
            start=utc(),
            commit=head,
        )
        first = OUT / (prefix(split) + split + "_first_call.json")
        if not first.exists():
            with first.open("x") as f:
                json.dump(
                    dict(
                        timestamp=row["start"],
                        id=uid,
                        commit=head,
                        code_hash=codehash,
                        fixture_hash=fixturehash,
                    ),
                    f,
                )
                f.flush()
                os.fsync(f.fileno())
        append(OUT / "reservations.jsonl", row)
        state[uid] = row.copy()
    start = time.monotonic()
    try:
        reply, elapsed = request(body, key)
        if (
            key in json.dumps(reply)
            or "authorization" in json.dumps(reply).lower()
            or "bearer " in json.dumps(reply).lower()
        ):
            raise ValueError
        u = reply["usage"]
        i, o = u["prompt_tokens"], u["completion_tokens"]
        cache = (u.get("prompt_tokens_details") or {}).get("cached_tokens")
        if not (
            type(i) == type(o) == int
            and 0 < i <= CONTEXT
            and 0 <= o <= CAP
            and (cache is None or type(cache) == int and 0 <= cache <= i)
        ):
            raise ValueError
        if reply["model"] != MODEL:
            raise ValueError
        choice = reply["choices"][0]
        msg = choice["message"]
        reasoning = msg.get("reasoning_content")
        row.update(
            status="received",
            returned_model=reply["model"],
            http=200,
            usage=u,
            prompt_tokens=i,
            completion_tokens=o,
            cached_tokens=cache,
            reasoning_content_chars=len(reasoning)
            if isinstance(reasoning, str)
            else None,
            finish_reason=choice["finish_reason"],
            latency_s=round(elapsed, 4),
            cost_usd=f"{cost(i, o, cache or 0):.8f}",
            raw_content=msg.get("content"),
        )
        if i > BOUND:
            stop.set()
        if row["finish_reason"] != "stop":
            row.update(
                status="truncated"
                if row["finish_reason"] == "length"
                else "unfinished",
                verdict=None,
            )
        else:
            try:
                verdict, proof = score(folder, system, row["raw_content"])
                json.dumps(proof, allow_nan=False)
                row.update(status="scored", verdict=verdict, findings=proof)
            except Exception:
                row.update(status="invalid", verdict=None)
    except Exception as exc:
        stop.set()
        row.update(
            status="unknown",
            verdict=None,
            latency_s=round(time.monotonic() - start, 4),
            error=type(exc).__name__,
        )
    row.update(end=utc())
    with lock:
        append(OUT / (prefix(split) + split + "_" + system + ".jsonl"), row)
        state[uid] = row
        print(
            uid,
            row["status"],
            row.get("finish_reason"),
            row.get("completion_tokens"),
            row.get("reasoning_content_chars"),
            row.get("cost_usd"),
            flush=True,
        )


def main():
    global args, state, split, head, codehash, fixturehash, key
    p = argparse.ArgumentParser()
    p.add_argument("split", choices=list(LIMIT))
    p.add_argument("--max-usd", type=D, required=True)
    p.add_argument("--resume", action="store_true")
    args = p.parse_args()
    split = args.split
    if not args.max_usd.is_finite() or not 0 < args.max_usd <= LIMIT[split]:
        raise SystemExit("Bad cap")
    OUT.mkdir(parents=True, exist_ok=True)
    import msvcrt

    mutex = (BASE / "local" / "phase3b.lock").open("a+b")
    msvcrt.locking(mutex.fileno(), msvcrt.LK_NBLCK, 1)
    head = git("rev-parse", "HEAD")
    state = history()
    if not args.resume and any(
        r["split"] == split and uid.startswith(prefix(split))
        for uid, r in state.items()
    ):
        raise SystemExit("Use --resume")
    if split == "dev-12" and V2.exists():
        raise SystemExit("Development closed")
    if split == "holdout-40-v2":
        if not MANIFEST.exists() or MANIFEST.read_bytes() != manifest().encode():
            raise SystemExit("Manifest mismatch")
        if (ROOT / "evaluator.sha256").read_bytes() != code().encode():
            raise SystemExit("Evaluator mismatch")
        if git(
            "status",
            "--porcelain",
            "--",
            "src",
            "scripts",
            "fixtures",
            "tests",
            "requirements.txt",
        ):
            raise SystemExit("Uncommitted inputs")
        if not passed(state):
            raise SystemExit("Development gate failed")
    codehash = sha(code().encode())
    fixturehash = sha(manifest().encode())
    first = OUT / (prefix(split) + split + "_first_call.json")
    if first.exists():
        record = json.loads(first.read_text())
        if record["code_hash"] != codehash or record["fixture_hash"] != fixturehash:
            raise SystemExit("Changed inputs")
    if subprocess.call(["git", "check-ignore", "-q", ".env"], cwd=BASE) != 0:
        raise SystemExit("Ignore check failed")
    key = dotenv_values(BASE / ".env", interpolate=False, encoding="utf-8-sig").get(
        "NEBIUS_API_KEY"
    )
    if not key or not key.isascii() or not key.isprintable() or " " in key:
        raise SystemExit("No key")
    jobs = [
        (f, s, make_body(f, s))
        for f in sorted((DEV if split == "dev-12" else V2).iterdir())
        for s in ([SYSTEMS[1]] if split == "dev-12" else SYSTEMS)
        if prefix(split) + f.name + "_" + s not in state
    ]
    with ThreadPoolExecutor(2 if split == "dev-12" else 3) as pool:
        list(pool.map(execute, jobs))
    if fixturehash != sha(manifest().encode()) or codehash != sha(code().encode()):
        raise SystemExit("Post-run freeze mismatch")
    print(
        "Known USD",
        sum(D(r.get("cost_usd", "0")) for r in state.values()),
        "unresolved",
        sum("cost_usd" not in r for r in state.values()),
    )


if __name__ == "__main__":
    main()
