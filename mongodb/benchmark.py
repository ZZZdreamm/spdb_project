import argparse
import csv
import hashlib
import json
import platform
import time
from pathlib import Path

import pymongo
from bson import json_util

from queries import QUERIES, ROOT, SCALES, execute, parameters


def metadata(client, args, manifest, params_hash):
    args.out.mkdir(parents=True, exist_ok=True)
    status = client.admin.command("serverStatus")
    host = client.admin.command("hostInfo")["system"]
    cache = status["wiredTiger"]["cache"]["maximum bytes configured"]
    lines = [f"MongoDB {status['version']}", f"WiredTiger cache bytes = {cache}",
             f"server CPU = {host['cpuArch']} ({host['numCores']} logicznych rdzeni)",
             f"server RAM MiB = {host['memSizeMB']}", f"client = {platform.platform()}",
             f"PyMongo = {pymongo.version}",
             f"params SHA-256 = {params_hash}",
             f"manifest SHA-256 = {hashlib.sha256(manifest.encode()).hexdigest()}", manifest.strip()]
    for scale in SCALES:
        if scale in args.scales or (args.explain and scale == "s100"):
            counts = [client[scale][c].estimated_document_count() for c in ("pois", "roads", "areas")]
            lines.append(f"liczności {scale} (POI / drogi / obszary) = " + " / ".join(map(str, counts)))
    (args.out / "env.txt").write_text("\n".join(lines) + "\n")
    if args.explain or "s100" in args.scales:
        stats = [client.s100.command("collStats", coll) for coll in ("pois", "roads", "areas")]
        with (args.out / "sizes.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["scale", "variant", "data_mb", "index_mb"])
            w.writerow([100, "idx", *(round(sum(r[key] for r in stats) / 2**20, 1)
                                      for key in ("storageSize", "totalIndexSize"))])


def timed(db, query, p, timeout):
    start = time.perf_counter()
    try:
        with pymongo.timeout(timeout):
            rows = len(execute(db, query, p))
    except pymongo.errors.PyMongoError as error:
        if not error.timeout:
            raise
        return timeout * 1000, -1
    ms = (time.perf_counter() - start) * 1000
    return (timeout * 1000, -1) if ms >= timeout * 1000 else (ms, rows)


def bench(client, args, params):
    path = args.out / "results.csv"
    new = args.fresh or not path.exists()
    first_run = 1
    if not new:
        with path.open(newline="") as f:
            first_run += max((int(r["run"]) for r in csv.DictReader(f)), default=0)
    with path.open("w" if new else "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow("dbms scale variant query param_idx rep time_ms rows run".split())
        for run in range(first_run, first_run + args.runs):
            for scale in args.scales:
                variant = "noidx" if scale.endswith("_noidx") else "idx"
                count = min(args.nparams, 10) if variant == "noidx" else args.nparams
                for query in args.queries:
                    for i, p in enumerate(params[:count]):
                        ms, rows = timed(client[scale], query, p, args.timeout)
                        for rep in range(args.reps):
                            if rows != -1:
                                ms, rows = timed(client[scale], query, p, args.timeout)
                            w.writerow(["mongodb", SCALES[scale], variant, query, i,
                                        rep, f"{ms:.3f}", rows, run])
                            if rows == -1:
                                break
                    f.flush()
                    print(run, scale, query, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--uri", default="mongodb://localhost:27017")
    ap.add_argument("--scales", nargs="+", choices=SCALES, default=list(SCALES))
    ap.add_argument("--queries", nargs="+", choices=QUERIES, default=QUERIES)
    ap.add_argument("--nparams", type=int, choices=range(1, 21), default=20)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--explain", action="store_true")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--out", type=Path, default=ROOT / "results/mongodb")
    args = ap.parse_args()
    if min(args.runs, args.reps, args.timeout) < 1:
        ap.error("runs, reps i timeout muszą być dodatnie")
    raw = (ROOT / "params/params.json").read_bytes()
    params = [parameters(r) for r in json.loads(raw)]
    params_hash = hashlib.sha256(raw).hexdigest()
    with pymongo.MongoClient(args.uri, serverSelectionTimeoutMS=5000) as client:
        manifests = set()
        for scale in (["s100"] if args.explain else args.scales):
            ready = client[scale].benchmark_meta.find_one({"_id": "ready"})
            if not ready:
                ap.error(f"Brak kompletnego importu {scale}. Uruchom 01_load.py.")
            manifests.add(ready["manifest"])
        if len(manifests) != 1:
            ap.error("Skale pochodzą z różnych importów")
        manifest = manifests.pop()
        if (args.out / "results.csv").exists() and (args.explain or not args.fresh):
            env = (args.out / "env.txt").read_text()
            if params_hash not in env or manifest.strip() not in env:
                ap.error("Inna migawka lub parametry. Wybierz oddzielny --out.")
        metadata(client, args, manifest, params_hash)
        if args.explain:
            folder = args.out / "plans"
            folder.mkdir(exist_ok=True)
            for query in args.queries:
                plans = []
                with pymongo.timeout(args.timeout):
                    execute(client.s100, query, params[0], plans)
                (folder / f"{query}_s100.txt").write_text(json_util.dumps(plans, indent=2) + "\n")
        else:
            bench(client, args, params)


if __name__ == "__main__":
    main()
