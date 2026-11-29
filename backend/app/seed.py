"""Demo shop data so a judge sees a working business on first launch.

Dates are relative to today, so "due today" and "overdue" always make sense.
"""

from __future__ import annotations

from datetime import datetime, time, timedelta

from . import db
from .nlu.dates import IST, today_ist

BLOUSE_SUNITA = {"length": 14.5, "chest": 36, "upper_chest": 34, "waist": 32, "shoulder": 14.75,
                 "sleeve_length": 10, "sleeve_round": 12, "armhole": 16.25, "front_neck": 7, "back_neck": 9,
                 "apex": 10}

CUSTOMERS = [
    # name, spoken, phone, [(garment, values, days_ago, order)]
    ("Sunita Sharma", "सुनीता शर्मा", "9811023456", [
        ("blouse", BLOUSE_SUNITA, 262, {"status": "delivered", "due": -255, "price": 550, "advance": 550}),
        ("kurti", {"length": 40, "chest": 37, "waist": 33, "hip": 41, "shoulder": 15, "sleeve_length": 17,
                   "sleeve_round": 11, "armhole": 17, "front_neck": 6.5, "back_neck": 8, "slit": 12}, 120, None),
    ]),
    ("Rekha Verma", "रेखा वर्मा", "9876501234", [
        ("kurti", {"length": 42, "chest": 38, "waist": 34, "hip": 42, "shoulder": 15.5, "sleeve_length": 18,
                   "sleeve_round": 11.5, "armhole": 17.5, "front_neck": 7, "back_neck": 8.5, "slit": 14}, 6,
         {"status": "stitching", "due": 0, "price": 900, "advance": 400, "notes": "Pink cotton, piping on sleeves"}),
    ]),
    ("Anjali Gupta", "अंजलि गुप्ता", "9958012345", [
        ("blouse", {"length": 15, "chest": 34, "upper_chest": 32.5, "waist": 29, "shoulder": 14, "sleeve_length": 11,
                    "sleeve_round": 11.25, "armhole": 15.5, "front_neck": 7.5, "back_neck": 10, "apex": 9.5}, 5,
         {"status": "ready", "due": 1, "price": 750, "advance": 300, "notes": "Deep back neck with dori, lining"}),
    ]),
    ("Fatima Khan", "फ़ातिमा ख़ान", "9123456780", [
        ("salwar", {"length": 39, "waist": 31, "hip": 41, "thigh": 23, "knee": 16, "bottom": 8}, 3,
         {"status": "cutting", "due": 3, "price": 450, "advance": 200}),
    ]),
    ("Meena Devi", "मीना देवी", "9810098765", [
        ("blouse", {"length": 14, "chest": 38, "upper_chest": 36, "waist": 34, "shoulder": 15, "sleeve_length": 9,
                    "sleeve_round": 13, "armhole": 17, "front_neck": 6.5, "back_neck": 8, "apex": 10.5}, 8,
         {"status": "stitching", "due": -1, "price": 600, "advance": 200, "notes": "Wedding on Sunday"}),
    ]),
    ("Kavita Yadav", "कविता यादव", "9971234567", [
        ("blouse", {"length": 14.25, "chest": 35, "upper_chest": 33, "waist": 30.5, "shoulder": 14.5,
                    "sleeve_length": 10.5, "sleeve_round": 11.75, "armhole": 16, "front_neck": 7, "back_neck": 9.5,
                    "apex": 10}, 14, {"status": "delivered", "due": -6, "price": 650, "advance": 650}),
    ]),
    ("Harpreet Kaur", "हरप्रीत कौर", "9888012345", [
        ("kurti", {"length": 44, "chest": 36, "waist": 31, "hip": 40, "shoulder": 14.5, "sleeve_length": 20,
                   "sleeve_round": 10.5, "armhole": 16.5, "front_neck": 6, "back_neck": 7, "slit": 16}, 1,
         {"status": "measured", "due": 6, "price": 1200, "advance": 500, "notes": "Phulkari border, wedding set"}),
    ]),
    ("Lakshmi Iyer", "लक्ष्मी अय्यर", None, [
        ("blouse", {"length": 15.5, "chest": 40, "upper_chest": 38, "waist": 36, "shoulder": 15.5,
                    "sleeve_length": 12, "sleeve_round": 13.5, "armhole": 18, "front_neck": 6, "back_neck": 8,
                    "apex": 11}, 0, {"status": "measured", "due": 9, "price": 700, "advance": 0}),
    ]),
]


def seed_if_empty() -> bool:
    with db.connect() as conn:
        if conn.execute("SELECT COUNT(*) AS n FROM customers").fetchone()["n"]:
            return False
    today = today_ist()
    for name, spoken, phone, items in CUSTOMERS:
        customer = db.create_customer(name, phone, spoken)
        for garment, values, days_ago, order in items:
            taken = datetime.combine(today - timedelta(days=days_ago), time(11, 30), IST).isoformat()
            transcript = [{"text": "demo data", "at": taken, "engine": "seed"}]
            if order:
                db.create_order(customer["id"], garment, values,
                                delivery_date=(today + timedelta(days=order["due"])).isoformat(),
                                price=order.get("price"), advance=order.get("advance"), notes=order.get("notes"),
                                source="manual", transcript=transcript, created_at=taken, status=order["status"])
            else:
                db.add_measurement_set(customer["id"], garment, values, "manual", transcript, taken)
    return True
