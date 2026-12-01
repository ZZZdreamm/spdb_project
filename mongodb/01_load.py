"""Import wspólnych CSV do baz MongoDB przeznaczonych na benchmark."""
import argparse
import csv
import hashlib
import sys
from pathlib import Path

from pymongo import MongoClient
from shapely import from_wkt

from queries import ROOT, SCALES, geojson

COLLECTIONS = ("pois", "roads", "areas")


def load(db_client, source):
    csv.field_size_limit(sys.maxsize)
    manifest = (source / "MANIFEST.txt").read_text()
    for table in COLLECTIONS:
        with (source / f"{table}.csv").open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        if not any(line.startswith(f"{table}.csv ") and line.endswith(f"sha256={digest}")
                   for line in manifest.splitlines()):
            raise ValueError(f"Niezgodna suma SHA-256 dla {table}.csv")

    for scale in SCALES:
        db_client[scale].benchmark_meta.delete_one({"_id": "ready"})
    for table in COLLECTIONS:
        # Publikacja kolekcji następuje dopiero po imporcie i utworzeniu indeksów.
        batches = {scale: [] for scale in SCALES}
        for scale in SCALES:
            db_client[scale].drop_collection(f"import_{table}")
            db_client[scale].create_collection(f"import_{table}")
        valid = rejected = 0
        with (source / f"{table}.csv").open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                geom = from_wkt(row.pop("wkt"))
                if not geom.is_valid:
                    rejected += 1
                    continue
                bucket = int(row.pop("bucket"))
                doc = {"_id": int(row.pop("id")), **row, "geom": geojson(geom)}
                if table == "areas":
                    doc["area_m2"] = geom.area
                else:
                    doc["wkb2180"] = geom.wkb
                for scale, cutoff in SCALES.items():
                    if bucket < cutoff:
                        batch = batches[scale]
                        batch.append(doc)
                        if len(batch) == 1000:
                            db_client[scale][f"import_{table}"].insert_many(batch)
                            batch.clear()
                valid += 1
        for scale, batch in batches.items():
            coll = db_client[scale][f"import_{table}"]
            if batch:
                coll.insert_many(batch)
            if not scale.endswith("_noidx"):
                coll.create_index([("geom", "2dsphere")])
                if table in ("pois", "areas"):
                    coll.create_index("category" if table == "pois" else "kind")
            coll.rename(table, dropTarget=True)
        print(f"{table}: przyjęto {valid}, odrzucono {rejected}", flush=True)
    for scale in SCALES:
        db_client[scale].benchmark_meta.insert_one({"_id": "ready", "manifest": manifest})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--uri", default="mongodb://localhost:27017")
    parser.add_argument("--data", type=Path, default=ROOT / "data/processed")
    args = parser.parse_args()
    with MongoClient(args.uri) as client:
        load(client, args.data)
