"""Optional LLM assist, guarded by the deterministic parser.

The rule engine always runs first. An LLM (Gemini, Sarvam or any
OpenAI-compatible model) is consulted only when:
  * the rules understood nothing in an utterance (fallback extraction), or
  * the tailor dictated a free-form style note (tidy it into short tags).

Guard-rail: a measurement suggested by the LLM is accepted only if its
`evidence` is a verbatim part of the transcript AND our own number reader gets
the same value from that evidence. So the LLM can find a number we missed, but
it can never invent one.
"""

from __future__ import annotations

import logging

from .nlu import lexicon as L
from .nlu.numbers import read_number
from .nlu.parser import Action, Context, ParseResult, finalize, normalize
from .providers import ProviderError, get_providers

log = logging.getLogger("bolo.assist")

EXTRACT_SYSTEM = """You read transcripts of an Indian tailor taking body measurements while speaking Hindi, English or Hinglish (Devanagari or Latin script).
Return ONLY a JSON object:
{"measurements": [{"field": "<field key>", "value": <number, inches>, "evidence": "<exact words copied from the transcript>"}],
 "note": "<style instruction in the tailor's words, or null>"}
Rules:
- Include a measurement only if the transcript clearly states it. Never guess or fill gaps.
- Indian fractions: saadhe X = X+0.5, sawa X = X+0.25, paune X = X-0.25, dedh = 1.5, dhai = 2.5.
- "evidence" must be copied character-for-character from the transcript and must contain the number.
- Use only the field keys provided."""

NOTE_SYSTEM = """You tidy a tailor's spoken style instruction (Hindi/English/Hinglish) into short English tags for a work order.
Return ONLY JSON: {"tags": ["<2-4 word tag>", ...]}. Keep every instruction, add nothing new, at most 6 tags."""


def _verified(evidence: str, value: float, transcript: str) -> bool:
    norm_t = normalize(transcript)
    norm_e = normalize(evidence)
    if not norm_e or norm_e not in norm_t:
        return False
    tokens = norm_e.split()
    for i in range(len(tokens)):
        num = read_number(tokens, i)
        if num and abs(num.value - value) < 0.01:
            return True
    return False


async def assist(result: ParseResult, ctx: Context) -> ParseResult:
    providers = get_providers()
    if providers.llm_name == "rules":
        return result
    useful = [a for a in result.actions if a.type not in ("focus_field",)]
    garment = L.GARMENTS.get(ctx.garment) or L.GARMENTS["blouse"]
    # numbers whose field was only guessed from the checklist order while
    # some words went unrecognised: "kamariya tees" -> which field?
    guessed = [a for a in result.actions if a.type == "set_measurement" and a.data.get("assigned_by") == "next"]
    unsure = bool(guessed and result.unparsed)
    try:
        if (not useful and len(normalize(result.transcript).split()) >= 2) or unsure:
            fields = ", ".join(f"{k} ({L.FIELDS[k].en})" for k in garment.order)
            reply = await providers.complete_json(
                EXTRACT_SYSTEM, f"Garment: {garment.en}\nField keys: {fields}\nTranscript: {result.transcript}")
            accepted, rejected = 0, 0
            for m in reply.get("measurements") or []:
                field = str(m.get("field", ""))
                try:
                    value = float(m.get("value"))
                except (TypeError, ValueError):
                    rejected += 1
                    continue
                if not (field in L.FIELDS and 0 < value < 100
                        and _verified(str(m.get("evidence", "")), value, result.transcript)):
                    rejected += 1
                    continue
                same = next((a for a in guessed if abs((a.value or 0) - value) < 0.01), None)
                if same is not None:  # the LLM names the field the rules could not
                    same.field = field
                    same.data.update({"source": "llm", "assigned_by": "llm"})
                    guessed.remove(same)
                elif not any(a.type == "set_measurement" and a.field == field for a in result.actions):
                    result.actions.append(Action("set_measurement", field=field, value=value,
                                                 evidence=str(m.get("evidence")),
                                                 data={"source": "llm", "assigned_by": "llm"}))
                accepted += 1
            note = reply.get("note")
            if isinstance(note, str) and note.strip() and not accepted and not useful:
                result.actions.append(Action("add_note", text=note.strip(), data={"source": "llm"}))
            result.engine = f"rules+{providers.llm_name}"
            if rejected:
                log.info("assist rejected %d unverifiable measurement(s)", rejected)
            for a in result.actions:  # flags are recomputed for the final fields
                if a.type == "set_measurement":
                    a.flags = [f for f in a.flags if f["code"] == "converted"]
                    a.data.pop("needs_confirmation", None)
            result = finalize(result, ctx)
        for a in result.actions:
            if a.type == "add_note" and a.text and "tags" not in a.data:
                reply = await providers.complete_json(NOTE_SYSTEM, a.text)
                tags = [str(t)[:40] for t in (reply.get("tags") or []) if str(t).strip()][:6]
                if tags:
                    a.data["tags"] = tags
                    result.engine = f"rules+{providers.llm_name}"
    except ProviderError as err:
        log.warning("LLM assist unavailable: %s", err)
        result.engine = "rules (LLM unavailable)"
    return result
