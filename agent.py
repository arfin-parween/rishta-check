"""Rishta Check agent: Claude (vision + tool use) verifies a marriage biodata."""
from __future__ import annotations

import base64
import io
import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from PIL import Image, ImageOps

import tools
from prompts import SYSTEM_PROMPT, contact_block, user_intro

MODEL = os.environ.get("RISHTA_MODEL", "claude-sonnet-5-5")
MAX_TURNS = 20
MAX_TOKENS = 16000  # room for a long report; a cut-off submit_report call would be lost
MAX_SIDE = 1568  # keep images within Claude's preferred size

TOOL_SCHEMAS = [
    {
        "name": "crop_image",
        "description": "Crop part of an image (e.g. the small portrait inside a biodata) so it can be "
                       "reverse-searched on its own. Box values are fractions 0-1 of width/height. "
                       "Returns a new image id.",
        "input_schema": {
            "type": "object",
            "properties": {
                "image_id": {"type": "string"},
                "left": {"type": "number"}, "top": {"type": "number"},
                "right": {"type": "number"}, "bottom": {"type": "number"},
            },
            "required": ["image_id", "left", "top", "right", "bottom"],
        },
    },
    {
        "name": "reverse_image_search",
        "description": "Google Lens search for where this exact image (or near copies) appears online. "
                       "Use on every photo, and on the cropped biodata portrait.",
        "input_schema": {
            "type": "object",
            "properties": {"image_id": {"type": "string", "description": "e.g. photo_1, biodata_1, crop_1"}},
            "required": ["image_id"],
        },
    },
    {
        "name": "web_search",
        "description": "Google web search to cross-check a claim (LinkedIn profile, company office city, "
                       "family business, etc.).",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "submit_report",
        "description": "Submit the final verification report. Call exactly once, at the end.",
        "input_schema": {
            "type": "object",
            "properties": {
                "risk_level": {"type": "string", "enum": ["low", "medium", "high"]},
                "is_real_person_likely": {"type": "boolean"},
                "summary": {"type": "string", "description": "3-5 sentences, plain language"},
                "claims": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "claim": {"type": "string"},
                            "status": {"type": "string",
                                       "enum": ["verified", "consistent", "unverified", "contradicted"]},
                            "evidence": {"type": "string"},
                            "source": {"type": "string", "description": "URL or 'photo_2' etc."},
                        },
                        "required": ["claim", "status", "evidence"],
                    },
                },
                "photo_findings": {"type": "array", "items": {"type": "string"}},
                "questions_to_ask": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["risk_level", "is_real_person_likely", "summary", "claims", "questions_to_ask"],
        },
    },
]


@dataclass
class Session:
    images: dict[str, Image.Image] = field(default_factory=dict)
    urls: dict[str, str] = field(default_factory=dict)   # image_id -> public URL (cache)
    crop_count: int = 0
    log: list[str] = field(default_factory=list)
    report: dict | None = None


def _load(path: str | Path) -> Image.Image:
    img = Image.open(path)
    img.load()
    # Phone photos are often stored sideways with an EXIF "rotate" flag; apply it so the
    # model reads the biodata upright and crop coordinates match what it sees.
    img = ImageOps.exif_transpose(img)
    return img.convert("RGB")


def _to_block(img: Image.Image) -> dict:
    im = img.copy()
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=88)
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                        "data": base64.b64encode(buf.getvalue()).decode()}}


def _public_url(s: Session, image_id: str) -> str:
    if image_id in s.urls:
        return s.urls[image_id]
    if image_id not in s.images:
        raise tools.ToolError(f"Unknown image id '{image_id}'. Known: {', '.join(s.images)}")
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
        s.images[image_id].save(f, format="JPEG", quality=92)
        tmp = f.name
    try:
        url = tools.upload_temp_image(tmp)
    finally:
        os.unlink(tmp)
    s.urls[image_id] = url
    return url


def _run_tool(s: Session, name: str, args: dict) -> list | str:
    if name == "crop_image":
        img = s.images.get(args["image_id"])
        if img is None:
            raise tools.ToolError(f"Unknown image id '{args['image_id']}'. Known: {', '.join(s.images)}")
        w, h = img.size
        box = [max(0.0, min(1.0, float(args[k]))) for k in ("left", "top", "right", "bottom")]
        if box[2] <= box[0] or box[3] <= box[1]:
            raise tools.ToolError("Empty crop box")
        s.crop_count += 1
        cid = f"crop_{s.crop_count}"
        s.images[cid] = img.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
        # Return the crop so the model can confirm it got the right region.
        return [{"type": "text", "text": f"Created {cid}. Here it is:"}, _to_block(s.images[cid])]
    if name == "reverse_image_search":
        return json.dumps(tools.reverse_image_search(_public_url(s, args["image_id"])), ensure_ascii=False)
    if name == "web_search":
        return json.dumps(tools.web_search(args["query"]), ensure_ascii=False)
    raise tools.ToolError(f"Unknown tool {name}")


def run_check(biodata: list[str], photos: list[str], notes: str = "", language: str = "Hinglish",
              photo_urls: list[str] | None = None, client=None,
              on_step: Callable[[str], None] = print,
              phone: str = "", upi_name: str = "", caller_id_name: str = "") -> dict:
    """Run the agent. Returns the report dict (see submit_report schema).

    phone / upi_name / caller_id_name: the number the match shared, and the names YOU saw for it
    in your own UPI app (GPay/PhonePe "paying to" screen) and caller-ID app. The number itself is
    never sent to the model or searched; only whether one was given.
    """
    if client is None:
        import anthropic
        client = anthropic.Anthropic()

    s = Session()
    contact = contact_block(phone, upi_name, caller_id_name)
    content: list = [{"type": "text",
                      "text": user_intro(notes, language, len(biodata), len(photos), contact)}]
    for i, p in enumerate(biodata, 1):
        s.images[f"biodata_{i}"] = _load(p)
        content += [{"type": "text", "text": f"biodata_{i}:"}, _to_block(s.images[f"biodata_{i}"])]
    for i, p in enumerate(photos, 1):
        s.images[f"photo_{i}"] = _load(p)
        content += [{"type": "text", "text": f"photo_{i}:"}, _to_block(s.images[f"photo_{i}"])]
    for i, u in enumerate(photo_urls or [], 1):
        s.urls[f"photo_{i}"] = u  # caller already has public URLs; skip upload

    messages = [{"role": "user", "content": content}]
    for turn in range(MAX_TURNS):
        # cache_control: the images in the first message are resent every turn; caching
        # them makes turns 2..N much cheaper and faster.
        resp = client.messages.create(model=MODEL, max_tokens=MAX_TOKENS, system=SYSTEM_PROMPT,
                                      tools=TOOL_SCHEMAS, messages=messages,
                                      cache_control={"type": "ephemeral"})
        if resp.stop_reason == "refusal":
            raise RuntimeError("The model declined to process this request. "
                               "Try again with different images or notes.")
        messages.append({"role": "assistant", "content": resp.content})
        uses = [b for b in resp.content if b.type == "tool_use"]
        if resp.stop_reason == "max_tokens":
            uses = [u for u in uses if u.name != "submit_report"]  # may be cut off mid-way
        if not uses:
            messages.append({"role": "user", "content": "Please finish by calling submit_report "
                                                        "(keep evidence fields short)."})
            continue

        results = []
        for u in uses:
            if u.name == "submit_report":
                s.report = u.input
                on_step("✓ Report ready")
                return s.report
            on_step(f"→ {u.name}({json.dumps(u.input, ensure_ascii=False)[:90]})")
            try:
                out = _run_tool(s, u.name, u.input)
                results.append({"type": "tool_result", "tool_use_id": u.id, "content": out})
            except Exception as e:  # report tool failures back to the model, keep going
                on_step(f"  ! {e}")
                results.append({"type": "tool_result", "tool_use_id": u.id,
                                "content": f"Error: {e}", "is_error": True})
        if turn >= MAX_TURNS - 2:
            # Running out of turns: ask for the report instead of failing with nothing.
            results.append({"type": "text", "text": "You are out of tool calls. Call submit_report "
                                                    "now with what you have."})
        messages.append({"role": "user", "content": results})

    raise RuntimeError("Agent did not finish within the turn limit")


STATUS_ICON = {"verified": "✅", "consistent": "🟢", "unverified": "❔", "contradicted": "❌"}
RISK_ICON = {"low": "🟢 Low", "medium": "🟡 Medium", "high": "🔴 High"}


def _cell(t) -> str:
    return str(t or "").replace("|", "/").replace("\n", " ")


def report_to_markdown(r: dict) -> str:
    risk = r.get("risk_level", "unknown")
    lines = [
        "# Rishta Check report",
        f"**Risk:** {RISK_ICON.get(risk, risk)}  ",
        f"**Real person likely:** {'Yes' if r.get('is_real_person_likely') else 'Doubtful'}",
        "", r.get("summary", ""), "", "## Claims", "",
        "| | Claim | Evidence | Source |", "|---|---|---|---|",
    ]
    for c in r.get("claims", []):
        status = c.get("status", "")
        lines.append(f"| {STATUS_ICON.get(status, '')} {status} | {_cell(c.get('claim'))} | "
                     f"{_cell(c.get('evidence'))} | {_cell(c.get('source'))} |")
    if r.get("photo_findings"):
        lines += ["", "## Photos", ""] + [f"- {p}" for p in r["photo_findings"]]
    lines += ["", "## Ask before going ahead", ""] + [f"{i}. {q}" for i, q in
                                                     enumerate(r.get("questions_to_ask", []), 1)]
    lines += ["", "_Automated check from public info only. It can be wrong; confirm in person._"]
    return "\n".join(lines)
