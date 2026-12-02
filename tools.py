"""External tools the agent can call: reverse image search + web search.

Uses SerpAPI (Google Lens + Google Search). Local photos are uploaded to
imgbb with a short expiry so Lens can fetch them by URL, then auto-deleted.
"""
from __future__ import annotations

import base64
import os
from pathlib import Path

import requests

SERPAPI_URL = "https://serpapi.com/search.json"
IMGBB_URL = "https://api.imgbb.com/1/upload"
TIMEOUT = 45


class ToolError(Exception):
    pass


def _serpapi(params: dict) -> dict:
    key = os.environ.get("SERPAPI_API_KEY")
    if not key:
        raise ToolError("SERPAPI_API_KEY is not set")
    r = requests.get(SERPAPI_URL, params={**params, "api_key": key}, timeout=TIMEOUT)
    try:
        data = r.json()
    except ValueError:
        r.raise_for_status()
        raise ToolError(f"SerpAPI returned a non-JSON response (HTTP {r.status_code})")
    err = data.get("error")
    if err and not any(k in data for k in ("visual_matches", "organic_results")):
        # "No results" is a normal outcome (private people), not a failure.
        if "hasn't returned any results" in err or "no results" in err.lower():
            return {}
        raise ToolError(f"SerpAPI: {err}")
    r.raise_for_status()
    return data


def upload_temp_image(path: str | Path, expire_seconds: int = 600) -> str:
    """Upload a local image to imgbb (auto-deletes after expire_seconds). Returns a public URL."""
    key = os.environ.get("IMGBB_API_KEY")
    if not key:
        raise ToolError("IMGBB_API_KEY is not set, so local photos can't be reverse-searched. "
                        "Set it, or pass public image URLs instead.")
    b64 = base64.b64encode(Path(path).read_bytes()).decode()
    r = requests.post(IMGBB_URL, params={"key": key, "expiration": expire_seconds},
                      data={"image": b64}, timeout=TIMEOUT)
    try:
        body = r.json()
    except ValueError:
        body = {}
    if not r.ok or not body.get("success"):
        msg = (body.get("error") or {}).get("message") if isinstance(body.get("error"), dict) else None
        raise ToolError(f"imgbb upload failed (HTTP {r.status_code}): {msg or r.text[:200]}")
    return body["data"]["url"]


def reverse_image_search(image_url: str, limit: int = 12) -> dict:
    """Google Lens: where else does this exact image (or a near copy) appear online?"""
    data = _serpapi({"engine": "google_lens", "url": image_url, "type": "visual_matches",
                     "hl": "en", "country": "in"})
    matches = []
    for m in data.get("visual_matches", [])[:limit]:
        matches.append({
            "title": m.get("title"),
            "link": m.get("link"),
            "source": m.get("source"),
            "exact_match": bool(m.get("exact_matches")),
        })
    return {"match_count": len(data.get("visual_matches", [])), "top_matches": matches}


def web_search(query: str, limit: int = 8) -> dict:
    """Google web search. Good for: '<name> <company> linkedin', hotel names, company offices."""
    data = _serpapi({"engine": "google", "q": query, "gl": "in", "hl": "en", "num": limit})
    results = [{"title": r.get("title"), "link": r.get("link"), "snippet": r.get("snippet")}
               for r in data.get("organic_results", [])[:limit]]
    return {"query": query, "results": results}
