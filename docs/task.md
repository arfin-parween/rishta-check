# Tasks

Backlog for Rishta Check. Move items between sections as they progress; add the date when something is done.

## In progress

- [ ] Get API keys and run the first live check end to end (Anthropic credit needed; SerpAPI and imgbb free tiers).

## Next

- [ ] **PDF biodata support:** accept `.pdf` in the uploader and CLI; send as a `document` block or render page 1 to an image for cropping.
- [ ] **imgbb notice in the UI:** tell the user that photos are public for up to 10 minutes while being reverse-searched.
- [ ] **Test set:** 5–10 sample profiles (genuine low-profile, borrowed photo, wrong employer) with expected statuses, to check fairness and red-flag detection.
- [ ] **Cost/usage logging:** print input, cached and output tokens per check (from `response.usage`) to confirm caching works.
- [ ] Turn `test_agent.py` into pytest tests with a bundled tiny test image, so it runs without arguments.

## Later

- [ ] Refusal fallback: retry on a fallback model when the main model declines (server-side `fallbacks`, beta).
- [ ] Read a LinkedIn PDF export shared by the person and compare it with the biodata.
- [ ] Check the MCA company registry for claimed family businesses.
- [ ] WhatsApp bot front end.
- [ ] HEIC (iPhone) image support.
- [ ] Retry with backoff for SerpAPI/imgbb transient errors.

## Done

- [x] 2026-12-02: Code review and fixes: unique upload filenames; report survives the Download rerun; Lens "no results" is not an error; EXIF rotation; `max_tokens` 4096 → 16000; report even near the turn limit; refusal handling; prompt caching; clearer imgbb/SerpAPI errors.
- [x] 2026-12-02: `.env` support, `.env.example`, `.gitignore`, PowerShell setup in README.
- [x] 2026-12-02: Project docs (`docs/`, `AGENTS.md`, skill).
- [x] v1: agent loop, crop + reverse search + web search tools, phone-name check, Streamlit UI, CLI, offline test.
