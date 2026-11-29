"""Customers, measurement history and orders."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from .. import db
from ..nlu.dates import today_ist
from ..nlu.lexicon import GARMENTS
from ..schemas import CustomerIn, OrderCreate, OrderUpdate

router = APIRouter(prefix="/api", tags=["records"])


@router.get("/customers")
def customers(q: str | None = Query(None, max_length=80)) -> list[dict]:
    if q:
        return db.find_customers(q, limit=8)
    return db.list_customers()


@router.post("/customers", status_code=201)
def create_customer(body: CustomerIn) -> dict:
    return db.create_customer(body.name or body.spoken or "", body.phone, body.spoken)


@router.get("/customers/{customer_id}")
def customer(customer_id: int) -> dict:
    c = db.get_customer(customer_id)
    if not c:
        raise HTTPException(404, detail={"message": "Customer not found"})
    c["measurements"] = db.measurement_history(customer_id)
    c["orders"] = db.list_orders(customer_id=customer_id)
    return c


@router.get("/customers/{customer_id}/latest")
def latest(customer_id: int, garment: str = Query("blouse")) -> dict:
    if garment not in GARMENTS:
        raise HTTPException(422, detail={"message": "Unknown garment"})
    found = db.latest_values(customer_id, garment)
    if not found:
        return {"garment": garment, "values": {}, "taken_at": None}
    values, when = found
    return {"garment": garment, "values": values, "taken_at": when}


@router.get("/orders")
def orders(status: str | None = Query(None)) -> list[dict]:
    if status and status not in db.STATUSES:
        raise HTTPException(422, detail={"message": "Unknown status"})
    return db.list_orders(status=status)


@router.post("/orders", status_code=201)
def create_order(body: OrderCreate) -> dict:
    c = body.customer
    if c.id:
        customer = db.get_customer(c.id)
        if not customer:
            raise HTTPException(404, detail={"message": "Customer not found"})
        if c.phone and c.phone != customer.get("phone"):
            db.update_customer_phone(c.id, c.phone)
    else:
        customer = db.create_customer(c.name or c.spoken or "", c.phone, c.spoken)
    sources = {line.engine for line in body.transcript if line.engine}
    order = db.create_order(
        customer["id"], body.garment, body.measurements,
        delivery_date=body.delivery_date.isoformat() if body.delivery_date else None,
        price=body.price, advance=body.advance, notes=(body.notes or "").strip() or None, source=body.source,
        transcript=[line.model_dump() for line in body.transcript],
    )
    order["engines"] = sorted(sources)
    return order


@router.get("/orders/{order_id}")
def order(order_id: int) -> dict:
    o = db.get_order(order_id)
    if not o:
        raise HTTPException(404, detail={"message": "Order not found"})
    return o


@router.patch("/orders/{order_id}")
def update_order(order_id: int, body: OrderUpdate) -> dict:
    if not db.get_order(order_id):
        raise HTTPException(404, detail={"message": "Order not found"})
    fields = body.model_dump(exclude_unset=True)
    if "delivery_date" in fields and fields["delivery_date"] is not None:
        fields["delivery_date"] = fields["delivery_date"].isoformat()
    updated = db.update_order(order_id, fields)
    assert updated is not None
    return updated


@router.get("/summary")
def summary() -> dict:
    out = db.summary(today_ist())
    out["today"] = today_ist().isoformat()
    return out
