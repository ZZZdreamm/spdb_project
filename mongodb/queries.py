"""Zapytania MongoDB. execute() zwraca pełny wynik, explain zapisuje operacje serwera."""
import heapq
from pathlib import Path

from pyproj import Transformer
from shapely import contains, distance, from_wkb, from_wkt
from shapely.geometry import Point, mapping, shape
from shapely.ops import transform

ROOT = Path(__file__).resolve().parents[1]
SCALES = {"s10": 10, "s25": 25, "s50": 50, "s100": 100, "s10_noidx": 10}
QUERIES = "Q1a Q1b Q2a Q2b Q3a Q3b Q4a Q4b Q5a Q5b Q6 Q7a Q7b Q7c".split()
WGS84 = Transformer.from_crs(2180, 4326, always_xy=True)


def geojson(geometry):
    return mapping(transform(WGS84.transform, geometry))


def parameters(raw):
    point = Point(raw["px"], raw["py"])
    return {**raw, **{key: geojson(from_wkt(value)) for key, value in raw.items()
                      if key.startswith("wkt_")}, "point": geojson(point), "planar": point}


def spatial(operator, geometry):
    return {"geom": {operator: {"$geometry": geometry}}}


def select(predicate, *fields):
    return [{"$match": predicate}, {"$project": {field: 1 for field in ("_id", *fields)}}]


def execute(db, query, p, plans=None):
    # W planie korelacji zapisujemy zewnętrzny plan i pierwszy reprezentatywny podplan.
    def aggregate(collection, pipeline):
        if plans is not None:
            command = {"aggregate": collection, "pipeline": pipeline, "cursor": {}}
            plans.append(db.command("explain", command, verbosity="executionStats"))
        return list(db[collection].aggregate(pipeline))

    def nearest(collection, origin, planar, predicate, fields, limit=None, radius=None):
        if db.name.endswith("_noidx"):
            # $geoNear wymaga indeksu. Mierzymy pobranie kandydatów i odległość w 2180.
            rows = aggregate(collection, select(predicate, "wkb2180", *fields))
            geometries = from_wkb([bytes(row.pop("wkb2180")) for row in rows])
            for row, dist in zip(rows, distance(geometries, planar)):
                row["dist"] = float(dist)
            if radius is not None:
                rows = [r for r in rows if r["dist"] <= radius]
            if limit:
                return heapq.nsmallest(limit, rows, key=lambda r: r["dist"])
            return sorted(rows, key=lambda r: r["dist"])
        near = {"near": origin, "key": "geom", "distanceField": "dist",
                "spherical": True, "query": predicate}
        if radius is not None:
            near["maxDistance"] = radius
        pipeline = [{"$geoNear": near}]
        if limit:
            pipeline.append({"$limit": limit})
        pipeline.append({"$project": {field: 1 for field in ("_id", "dist", *fields)}})
        return aggregate(collection, pipeline)

    big = spatial("$geoWithin", p["wkt_rect_big"])
    small = spatial("$geoWithin", p["wkt_rect_small"])
    category = {"category": p["category"]}
    if query == "Q1a":
        return aggregate("areas", select(spatial("$geoIntersects", p["point"]), "kind", "subtype"))
    if query == "Q1b":
        rows = nearest("roads", p["point"], p["planar"], {}, ["highway"], radius=5)
        return [{"_id": r["_id"], "highway": r["highway"]} for r in rows]
    if query == "Q2a":
        return aggregate("roads", select(spatial("$geoIntersects", p["wkt_seg"]), "highway"))
    if query == "Q2b":
        return aggregate("areas", select(spatial("$geoIntersects", p["wkt_rect_small"]), "kind"))
    if query == "Q3a":
        return aggregate("pois", select(big, "category"))
    if query == "Q3b":
        return aggregate("areas", select({"kind": "building", **spatial("$geoWithin", p["wkt_container"])}))
    if query == "Q4a":
        return nearest("pois", p["point"], p["planar"], category, ["name"], limit=p["k"])
    if query == "Q4b":
        circle = {"geom": {"$geoWithin": {"$centerSphere": [p["point"]["coordinates"], p["radius"] / 6378100]}}}
        return aggregate("pois", select({**category, **circle}, "name"))
    if query == "Q5a":
        rows = aggregate("areas", [{"$match": {"kind": "building", **big}},
                                   {"$group": {"_id": None, "n": {"$sum": 1},
                                               "total_area_m2": {"$sum": "$area_m2"}}}])
        return rows or [{"_id": None, "n": 0, "total_area_m2": 0}]
    if query == "Q5b":
        return aggregate("areas", select({"kind": "building"}, "area_m2")
                         + [{"$sort": {"area_m2": -1}}, {"$limit": 10}])
    if query == "Q6":
        return nearest("roads", p["point"], p["planar"], {}, ["highway"], radius=1000)

    if query == "Q7c":
        outer = aggregate("areas", select({"kind": "building", **small}, "geom"))
    elif query in ("Q7a", "Q7b"):
        kind = "school" if query == "Q7a" else "pharmacy"
        outer = aggregate("pois", select({"category": kind, **big}, "geom", "wkb2180"))
    else:
        raise ValueError(query)
    if outer and db.name.endswith("_noidx") and query == "Q7b":
        roads = aggregate("roads", select({}, "wkb2180"))
        if not roads:
            return []
        geometries = from_wkb([bytes(r["wkb2180"]) for r in roads])
        result = []
        for doc in outer:
            distances = distance(geometries, from_wkb(doc["wkb2180"]))
            i = distances.argmin()
            result.append({"_id": doc["_id"], "road_id": roads[i]["_id"], "dist": float(distances[i])})
        return result
    if outer and db.name.endswith("_noidx") and query == "Q7c":
        # Każdy rozpatrywany budynek mieści się w tym oknie.
        candidates = aggregate("pois", select(small, "geom"))
        points = [shape(r["geom"]) for r in candidates]
        return [{"_id": doc["_id"], "pois_inside": int(contains(shape(doc["geom"]), points).sum())}
                for doc in outer]
    result = []
    for doc in outer[:1] if plans is not None else outer:
        if query == "Q7b":
            roads = nearest("roads", doc["geom"], from_wkb(doc["wkb2180"]), {}, [], limit=1)
            if roads:
                result.append({"_id": doc["_id"], "road_id": roads[0]["_id"], "dist": roads[0]["dist"]})
            continue
        if query == "Q7a":
            predicate = {"category": "restaurant", "geom": {"$geoWithin": {
                "$centerSphere": [doc["geom"]["coordinates"], 300 / 6378100]}}}
            field = "restaurants_300m"
        else:
            predicate = spatial("$geoWithin", doc["geom"])
            field = "pois_inside"
        counts = aggregate("pois", [{"$match": predicate}, {"$count": "n"}])
        result.append({"_id": doc["_id"], field: counts[0]["n"] if counts else 0})
    return result


if __name__ == "__main__":
    import argparse
    import json

    from bson import json_util
    from pymongo import MongoClient

    parser = argparse.ArgumentParser(description="Wykonaj zapytanie i wypisz dokumenty jako JSON.")
    parser.add_argument("query", choices=QUERIES)
    parser.add_argument("--scale", choices=SCALES, default="s100")
    parser.add_argument("--param-idx", type=int, choices=range(20), default=0)
    parser.add_argument("--uri", default="mongodb://localhost:27017")
    args = parser.parse_args()
    raw = json.loads((ROOT / "params/params.json").read_text())
    with MongoClient(args.uri) as client:
        db = client[args.scale]
        if not db.benchmark_meta.find_one({"_id": "ready"}):
            parser.error(f"Brak kompletnego importu w {args.scale}")
        print(json_util.dumps(execute(db, args.query, parameters(raw[args.param_idx])), indent=2))
