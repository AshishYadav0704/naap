"""Health and configuration the UI needs to describe itself honestly."""

from __future__ import annotations

from fastapi import APIRouter

from .. import __version__, db
from ..nlu.lexicon import FIELDS, GARMENTS
from ..providers import get_providers

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health() -> dict:
    try:
        with db.connect() as conn:
            conn.execute("SELECT 1").fetchone()
        db_ok = True
    except Exception:  # pragma: no cover - reported, not raised
        db_ok = False
    return {"status": "ok" if db_ok else "degraded", "database": "ok" if db_ok else "error", "version": __version__}


@router.get("/meta")
def meta() -> dict:
    return {
        "version": __version__,
        "garments": [
            {"key": g.key, "en": g.en, "hi": g.hi,
             "fields": [{"key": f, "en": FIELDS[f].en, "hi": FIELDS[f].hi, "min": lo, "max": hi}
                        for f, lo, hi in g.fields]}
            for g in GARMENTS.values()
        ],
        "fields": {k: {"en": f.en, "hi": f.hi} for k, f in FIELDS.items()},
        "statuses": list(db.STATUSES),
        "providers": get_providers().status(),
    }
