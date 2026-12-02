# Design

User-facing design of Rishta Check: the web UI, the CLI and the report. System internals are in [architecture.md](architecture.md).

## 1. Principles

1. **Evidence, not verdicts.** Every claim shows *why* it got its status and *where* that came from.
2. **Fair by default.** Missing online presence is normal; the UI and report never treat it as guilt.
3. **Speak the user's language.** UI copy and the default report are in simple Hinglish.
4. **Private by default.** Say plainly what leaves the device (images to Claude and briefly to imgbb) and what never does (the phone number).
5. **End with action.** The report closes with questions to ask, not a score.

## 2. Web UI (`app.py`)

Single page, top to bottom:

| # | Element | Notes |
|---|---|---|
| 1 | Title "🔍 Rishta Check" + caption *"Biodata ke claims ko public info se verify karo, before you say yes."* | |
| 2 | Key warnings | Red error if `ANTHROPIC_API_KEY` is missing (button disabled); yellow warning if SerpAPI/imgbb keys are missing. |
| 3 | **Biodata (image)** uploader | Multiple files; jpg/jpeg/png/webp. Required. |
| 4 | **Photos of the person** uploader | Multiple files; optional. |
| 5 | **Extra notes** text area | Placeholder in Hinglish showing the kind of note that helps. |
| 6 | **📱 Phone number check (optional)** expander | Explains how to see the UPI name without paying. Three inputs: number, UPI name, caller-ID name. States that the number is not sent to the model. |
| 7 | **Report language** select | Hinglish / English / Hindi. |
| 8 | **Check profile** primary button | Disabled until a biodata is uploaded and the Anthropic key is set. |
| 9 | Live status box | One line per tool call (`→ web_search(...)`), errors as `! ...`, then "Done" or "Failed". |
| 10 | Report + **Download report** | Rendered Markdown; persists across reruns. |

### States

| State | What the user sees |
|---|---|
| Empty | Uploaders and disabled button. |
| Running | Expanded status box streaming steps. |
| Success | Status collapses to "Done"; report below. |
| Failure | Status "Failed" + error message; previous report cleared. |

## 3. CLI (`check.py`)

```
python check.py --biodata b.jpg [--biodata b2.jpg] [--photo p1.jpg ...]
                [--notes "..."] [--phone N] [--upi-name "..."] [--caller-id-name "..."]
                [--language Hinglish|English|Hindi] [--out report.md]
```

Prints progress lines, then the report; writes `report.md` and `report.json`.

## 4. Report layout

```
# Rishta Check report
**Risk:** 🟢 Low | 🟡 Medium | 🔴 High
**Real person likely:** Yes | Doubtful

<3–5 sentence summary in the chosen language>

## Claims
| | Claim | Evidence | Source |
| ✅ verified | ... | ... | URL or photo_2 |

## Photos
- photo_1: <finding>

## Ask before going ahead
1. <question>

_Automated check from public info only. It can be wrong; confirm in person._
```

### Status vocabulary

| Icon | Status | Meaning |
|---|---|---|
| ✅ | verified | Independent evidence confirms it (e.g. matching LinkedIn with the same photo). |
| 🟢 | consistent | Evidence fits but doesn't prove it. |
| ❔ | unverified | Nothing found either way. Not negative. |
| ❌ | contradicted | Evidence actually conflicts with the claim. |

### Risk levels

| Level | Typical trigger |
|---|---|
| 🟢 Low | Key claims verified or consistent; photos original. |
| 🟡 Medium | Important claims unverified, or minor inconsistencies. |
| 🔴 High | A photo belongs to someone else / stock site, or a key claim is contradicted. |

## 5. Copy guidelines

- Short sentences, everyday words. Hinglish in Roman script by default.
- Questions to ask are polite and neutral ("Aap abhi kis company mein kaam karte ho?"), never accusatory.
- Never use words like "fraud", "liar" or "fake person" in the report; describe the evidence instead.
