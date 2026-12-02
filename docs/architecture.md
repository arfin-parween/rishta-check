# Architecture

How Rishta Check is put together. For the *why* behind the product see [prd.md](prd.md); for UI and report layout see [design.md](design.md).

## 1. Overview

A single-process Python app. Claude runs as a tool-using agent: it looks at the images, decides which searches to run, and finishes by calling a `submit_report` tool whose input *is* the report. The app owns the loop and executes the tools locally.

```mermaid
flowchart LR
    U[User] -->|images, notes, UPI name| UI[app.py / check.py]
    UI --> A[agent.run_check]
    A <-->|messages + tools| C[Claude API]
    A --> T[tools.py]
    T -->|upload, 10 min expiry| I[imgbb]
    T -->|google_lens / google| S[SerpAPI]
    S -->|fetches image URL| I
    A -->|report dict| UI
    UI -->|Markdown / JSON| U
```

## 2. Modules

| File | Responsibility |
|---|---|
| `agent.py` | Agent loop, tool schemas, `Session` state, image loading/cropping, Markdown rendering of the report. |
| `tools.py` | External calls: SerpAPI (Google Lens, Google Search) and imgbb upload. Raises `ToolError` for anything the model should hear about. |
| `prompts.py` | `SYSTEM_PROMPT` (scope, checks, guardrails) and the builders for the first user message (`user_intro`, `contact_block`). |
| `app.py` | Streamlit UI. Saves uploads to a temp dir, runs the agent, keeps the report in `st.session_state`. |
| `check.py` | CLI. Writes `report.md` and `report.json`. |
| `test_agent.py` | Offline end-to-end test with a fake Claude client and fake tools. |

## 3. Agent loop (`agent.run_check`)

1. Load every image (EXIF rotation applied, converted to RGB) into `Session.images` with ids `biodata_N`, `photo_N`.
2. Build the first user message: intro text, then each image as a labelled base64 JPEG (max side 1568 px).
3. Loop up to `MAX_TURNS = 20`:
   - `client.messages.create(model, system, tools, messages, max_tokens=16000, cache_control=ephemeral)`.
   - `stop_reason == "refusal"` → raise.
   - No `tool_use` blocks → nudge "call submit_report" and continue.
   - `submit_report` → return its input as the report.
   - Other tools → run each, return all `tool_result` blocks in **one** user message; errors go back as `is_error: true`.
   - Two turns before the limit, add a text block telling the model to submit now.
4. If the limit is still hit, raise `RuntimeError`.

### Tools exposed to the model

| Tool | Runs | Returns |
|---|---|---|
| `crop_image(image_id, left, top, right, bottom)` | PIL crop with 0–1 fractions | New id `crop_N` + the cropped image (so the model can see it got the right region) |
| `reverse_image_search(image_id)` | Upload to imgbb (cached per id) → SerpAPI `google_lens`, `country=in` | `match_count`, up to 12 matches (title, link, source, exact_match) |
| `web_search(query)` | SerpAPI `google`, `gl=in` | Up to 8 results (title, link, snippet) |
| `submit_report(...)` | Nothing: ends the loop | — |

### Report schema (`submit_report` input)

`risk_level` (low/medium/high) · `is_real_person_likely` (bool) · `summary` · `claims[]` {`claim`, `status` ∈ verified/consistent/unverified/contradicted, `evidence`, `source`} · `photo_findings[]` · `questions_to_ask[]`.

## 4. Data flow and privacy

| Data | Where it goes | Retention |
|---|---|---|
| Biodata and photos | Claude API (as images); imgbb (only when reverse-searched) | imgbb auto-deletes after 600 s; re-encoding through PIL drops EXIF/GPS |
| Notes, UPI/caller-ID names | Claude API (in the first message) | Not stored by the app |
| Phone number | **Nowhere.** Only "given / not given" reaches the model. | — |
| Report | Returned to the user; CLI writes local files | Not stored by the app |

## 5. External services and config

| Env var | Service | Required |
|---|---|---|
| `ANTHROPIC_API_KEY` | Claude API | Yes |
| `SERPAPI_API_KEY` | Google Lens + Google Search via SerpAPI | No (searches fail → claims stay unverified) |
| `IMGBB_API_KEY` | Temporary public image hosting for Lens | No (reverse search fails) |
| `RISHTA_MODEL` | Model id, default `claude-sonnet-5-5` | No |

`check.py` and `app.py` load a `.env` file next to them if `python-dotenv` is installed.

## 6. Cost and performance

- The first user message (all images) is resent every turn. Top-level `cache_control` caches it, so turns 2…N read it at the cached rate.
- Images are downscaled to 1568 px before sending.
- The system prompt asks for roughly 4–12 tool calls per check.
- `upload_temp_image` results are cached per image id, so an image is uploaded at most once.

## 7. Known limits

- Images only; PDF biodata is not supported yet.
- No retry on SerpAPI/imgbb failures (the model sees the error and moves on).
- Google Lens needs a public URL, hence the imgbb step.
- Single user, synchronous: one check at a time per process.
