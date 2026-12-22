from sqlalchemy import text

from app.planner import MapData


def read_map(db):
    nodes = db.execute(text("SELECT name, charger FROM nodes ORDER BY name")).mappings().all()
    roads = (
        db.execute(text("SELECT origin, destination, cost FROM roads ORDER BY origin, destination"))
        .mappings()
        .all()
    )
    return {
        "nodes": [{"name": n["name"], "charger": bool(n["charger"])} for n in nodes],
        "roads": [dict(r) for r in roads],
    }


def network(db):
    data = read_map(db)
    roads = {n["name"]: [] for n in data["nodes"]}
    for road in data["roads"]:
        roads[road["origin"]].append((road["destination"], road["cost"]))
    return MapData({n["name"] for n in data["nodes"] if n["charger"]}, roads)
