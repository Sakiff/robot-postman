import json
import logging
import time
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import city, orders
from app.db import session

api = FastAPI(title="Robot poçtalyon")
FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
api.mount("/static", StaticFiles(directory=FRONTEND), name="frontend-static")
DB = Annotated[Session, Depends(session)]
audit = logging.getLogger("postman.requests")
audit.setLevel(logging.INFO)
audit.addHandler(logging.StreamHandler())
audit.propagate = False


class Energy(BaseModel):
    energy: int = Field(ge=0, le=orders.CAPACITY, strict=True)


class Order(Energy):
    start: str = Field(min_length=1)
    end: str = Field(min_length=1)


@api.middleware("http")
async def log_request(request: Request, call_next):
    started = time.monotonic()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        audit.info(
            json.dumps(
                {
                    "event": "http_request",
                    "method": request.method,
                    "path": request.url.path,
                    "status": status,
                    "duration_ms": round((time.monotonic() - started) * 1000),
                }
            )
        )


@api.get("/", include_in_schema=False)
def web_app():
    return FileResponse(FRONTEND / "index.html")


@api.get("/health")
def health(db: DB):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Baza əlçatan deyil") from exc
    return {"status": "ok"}


@api.get("/map")
def map_view(db: DB):
    return city.read_map(db)


@api.post("/orders", status_code=201)
def new_order(body: Order, db: DB):
    return orders.create(db, body.start, body.end, body.energy)


@api.get("/orders")
def order_history(db: DB):
    return orders.history(db)


@api.get("/orders/{order_id}")
def get_order(order_id: int, db: DB):
    return orders.get(db, order_id)


@api.post("/orders/{order_id}/preview")
def preview(order_id: int, body: Energy, db: DB):
    order = orders.get(db, order_id)
    return orders.calculate(db, order["start"], order["end"], body.energy)
