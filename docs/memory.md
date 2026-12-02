# Project memory

Decisions, context and lessons that the code doesn't show. Newest first. Add an entry whenever a decision is made or something non-obvious is learned; don't repeat what's already in the code or other docs.

Format: `YYYY-MM-DD: what, and why.`

## Decisions

- **2026-12-02: Default model stays `claude-sonnet-5-5`.** Good vision and tool use at low cost per check; override with `RISHTA_MODEL`.
- **2026-12-02: Server-side refusal fallback not enabled yet.** It's a beta feature that changes the response content (fallback blocks). A refusal now raises a clear error instead. Revisit if refusals show up in practice.
- **2026-12-02: Prompt caching on by default** (top-level `cache_control`). The image-heavy first message is resent every turn, so caching is the biggest cost saver.
- **2026-12-02: `.env` loading is optional.** `python-dotenv` is imported in a `try`, so the app still runs without it.
- **v1: The report is a tool call (`submit_report`), not free text.** Gives a fixed structure for rendering and avoids parsing Markdown.
- **v1: Phone number never goes to the model.** Only the names the user saw in their own UPI/caller-ID apps are shared. Searching a number would be digging for data the biodata didn't offer.
- **v1: imgbb for temporary hosting.** Google Lens via SerpAPI needs a public URL; imgbb is free and supports auto-expiry (600 s).
- **v1: Crop the biodata portrait before reverse search.** A full biodata image rarely matches anything; the cropped portrait is what finds a LinkedIn profile.

## Lessons learned

- **2026-12-02: Google Lens "no results" comes back from SerpAPI as an `error` field.** It must be treated as zero matches, not a failure, or the model sees an error for a perfectly normal outcome.
- **2026-12-02: Streamlit reruns the script on every widget click,** including `download_button`. Anything that must survive (the report) goes in `st.session_state`.
- **2026-12-02: Phone uploads often share names like `image.jpg`.** Save uploads under generated names.
- **2026-12-02: Phone photos carry EXIF rotation.** Apply `ImageOps.exif_transpose` on load or the model reads the biodata sideways.

## Environment notes

- Developer machine is Windows / PowerShell: use `Expand-Archive`, not `unzip`; `$env:NAME = "..."`, not `export`.
- Anthropic API has no free tier (prepaid credit). SerpAPI and imgbb have free plans; SerpAPI's monthly quota covers only a handful of checks.
