"""Voice endpoints: understand an utterance, server speech-to-text, server voice."""

from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from .. import ask as ask_mod
from .. import db
from ..assist import assist
from ..config import get_settings
from ..nlu.lexicon import FIELDS, GARMENTS
from ..nlu.parser import Context, finalize, parse_raw
from ..nlu.translit import speakable_latin
from ..providers import ProviderError, get_providers
from ..schemas import AskRequest, ParseRequest, TTSRequest

router = APIRouter(prefix="/api", tags=["voice"])

VOCAB_HINT = ("Indian tailor dictating body measurements in Hindi, English or Hinglish: lambai, chhati, kamar, "
              "kandha, baanh, gala aage, gala peeche, armhole, mohri, hip, saadhe, paune, sawa, dedh, dhai, inch.")


@router.post("/parse")
async def parse_utterance(req: ParseRequest) -> dict:
    """Turn one transcript into actions. Never saves anything by itself."""
    ctx = Context(garment=req.garment, values=dict(req.values), last_field=req.last_field,
                  awaiting=req.awaiting, pending_save=req.pending_save, language=req.language,
                  expected=req.expected if req.expected in FIELDS else None)
    result = parse_raw(req.text, ctx)

    garment = req.garment
    for a in result.actions:
        if a.type == "set_garment" and a.text in GARMENTS:
            garment = a.text
    ctx.garment = garment

    # Who is this? Match a spoken name against saved customers (any script).
    customer_id = req.customer_id
    for a in result.actions:
        if a.type != "set_customer":
            continue
        candidates = db.find_customers(a.data.get("spoken") or a.text or "", limit=3)
        a.data["candidates"] = candidates
        best = candidates[0] if candidates else None
        runner_up = candidates[1]["score"] if len(candidates) > 1 else 0
        if best and best["score"] >= 0.85 and best["score"] - runner_up >= 0.05 and not a.data.get("is_new"):
            a.data["match"] = best
            customer_id = best["id"]
        elif a.data.get("is_new") or not best:
            customer_id = None

    previous = None
    if customer_id:
        latest = db.latest_values(customer_id, garment)
        if latest:
            values, when = latest
            ctx.previous = {k: (v, when) for k, v in values.items()}
            previous = {"garment": garment, "values": values, "taken_at": when}

    result = finalize(result, ctx)
    result = await assist(result, ctx)
    out = result.as_dict()
    out["reply_latin"] = speakable_latin(out["reply"])
    out["garment"] = garment
    out["previous"] = previous
    return out


@router.post("/ask")
async def ask(req: AskRequest) -> dict:
    return ask_mod.answer(req.text, req.language)


@router.post("/stt")
async def speech_to_text(audio: UploadFile = File(...), language: str = Form("hi-IN")) -> dict:
    providers = get_providers()
    if providers.stt_name == "browser-stt":
        raise HTTPException(503, detail={"message": "Server speech-to-text is not configured. "
                                                    "Set SARVAM_API_KEY or OPENAI_API_KEY, or use browser speech.",
                                         "fallback": "browser"})
    limit = get_settings().max_audio_bytes
    data = await audio.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, detail={"message": "Audio clip is too long. Keep each phrase under 30 seconds."})
    if len(data) < 800:
        raise HTTPException(422, detail={"message": "Audio clip is empty."})
    try:
        t = await providers.transcribe(data, audio.filename or "speech.wav", audio.content_type or "audio/wav",
                                       language if language != "auto" else None, hint=VOCAB_HINT)
    except ProviderError as err:
        raise HTTPException(502, detail={"message": str(err), "fallback": "browser"}) from err
    return {"text": t.text, "language": t.language, "provider": t.provider, "latency_ms": t.latency_ms}


@router.post("/tts")
async def text_to_speech(req: TTSRequest) -> Response:
    providers = get_providers()
    if providers.tts_name == "browser-tts":
        raise HTTPException(503, detail={"message": "Server voice is not configured; the browser will speak.",
                                         "fallback": "browser"})
    try:
        speech = await providers.synthesize(req.text, req.language)
    except ProviderError as err:
        raise HTTPException(502, detail={"message": str(err), "fallback": "browser"}) from err
    return Response(content=speech.audio, media_type=speech.mime, headers={"Cache-Control": "no-store"})
