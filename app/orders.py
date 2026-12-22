import json

from fastapi import HTTPException
from sqlalchemy import text

from app.city import network
from app.planner import plan

CAPACITY = 20


def calculate(db, start, end, energy):
    city = network(db)
    for field, value in (("start", start), ("end", end)):
        if value not in city.roads:
            raise HTTPException(
                422, detail={"field": field, "message": "Xəritədə belə məntəqə yoxdur"}
            )
    return plan(city, start, end, energy, CAPACITY)


def create(db, start, end, energy):
    result = calculate(db, start, end, energy)
    params = {
        "start": start,
        "end": end,
        "energy": energy,
        "result": json.dumps(result, ensure_ascii=False),
        "found": bool(result["route"]),
    }
    order_id = db.execute(
        text(
            "INSERT INTO orders (origin, destination, energy, result, found) "
            "VALUES (:start, :end, :energy, :result, :found) RETURNING id"
        ),
        params,
    ).scalar_one()
    db.commit()
    return {"id": order_id, "start": start, "end": end, "energy": energy, "result": result}


def get(db, order_id):
    row = (
        db.execute(text("SELECT * FROM orders WHERE id=:id"), {"id": order_id})
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise HTTPException(404, "Sifariş tapılmadı")
    return {
        "id": row["id"],
        "start": row["origin"],
        "end": row["destination"],
        "energy": row["energy"],
        "result": json.loads(row["result"]),
    }


def history(db):
    rows = db.execute(
        text("SELECT id, origin, destination, found FROM orders ORDER BY id DESC")
    ).mappings()
    return [
        {"id": r["id"], "start": r["origin"], "end": r["destination"], "found": bool(r["found"])}
        for r in rows
    ]
