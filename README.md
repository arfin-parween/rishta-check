# 🔍 Rishta Check

An AI agent that checks a marriage biodata against public info and tells you what holds up, what doesn't, and what to ask next.

It does what you would do by hand, automatically:

1. **Reads the biodata** (Claude vision) and lists every claim it can check: job, company, city, education, family business.
2. **Crops the small portrait** out of the biodata and reverse-searches it on its own. A full biodata image usually returns nothing, while the cropped portrait is what leads to a LinkedIn profile.
3. **Reverse-searches every photo** (Google Lens). If a photo shows up under someone else's name or on a stock site, that's a red flag.
4. **Reads the photos for clues**: landmarks, signboards, office branding, signs of AI or stock images.
5. **Cross-checks claims** with web search (LinkedIn, company office cities, the family business).
6. **Phone name check (optional):** enter the name your own GPay/PhonePe shows on the "Pay" screen for their number (don't send money) and/or your caller-ID app's name. The agent compares it with the biodata name, allowing for short forms. The number itself is never sent to the model or searched. If no number was shared, the report suggests asking for one.
7. **Writes a report** with a risk level, a status for each claim (✅ verified, 🟢 consistent, ❔ unverified, ❌ contradicted), and questions to ask the family.

## Setup

```bash
pip install -r requirements.txt
```

Then copy `.env.example` to `.env` and fill in the keys (`check.py` and `app.py` load it automatically):

| Key | Where | Used for |
|---|---|---|
| `ANTHROPIC_API_KEY` | console.anthropic.com | the agent itself |
| `SERPAPI_API_KEY` | serpapi.com | Google Lens + Google Search |
| `IMGBB_API_KEY` | api.imgbb.com | temp hosting so Lens can see local photos (auto-deletes in 10 min) |

Or set them in the shell instead:
```bash
export ANTHROPIC_API_KEY=...          # macOS / Linux / Git Bash
```
```powershell
$env:ANTHROPIC_API_KEY = "..."        # Windows PowerShell
```

## Run

**Web UI**
```bash
streamlit run app.py
```

**CLI**
```bash
python check.py --biodata biodata.jpg --photo p1.jpg --photo p2.jpg \
  --notes "Rishtedaar keh rahe hain ki wo Bangalore mein rehta hai" \
  --phone 98xxxxxxxx --upi-name "ASHIQUE KHAN" --out report.md
```

**Offline test** (no API keys needed, uses fake responses):
```bash
python test_agent.py biodata.jpg
```

## Files
| File | What |
|---|---|
| `agent.py` | Agent loop, tool schemas, crop tool, markdown report |
| `tools.py` | SerpAPI Google Lens + Google Search, imgbb upload |
| `prompts.py` | System prompt (what to check, fairness and privacy rules) |
| `check.py` / `app.py` | CLI / Streamlit UI |
| `docs/` | PRD, architecture, design, rules, tasks, project memory |
| `AGENTS.md` | Instructions for AI coding agents working on this repo |

Set `RISHTA_MODEL` to change the model (default `claude-sonnet-5-5`).

## Guardrails (built into the prompt)
- It verifies **claims only**. It doesn't dig up phone numbers, relatives' profiles or anything else the biodata didn't offer.
- **No face recognition.** It only finds where the *same image* appears online.
- "Not found" is reported as **unverified**, not false. Private people often have no online presence.
- The report is evidence for a conversation, not a verdict. Confirm in person.

## Ideas for v2
- Read a LinkedIn PDF export (shared by the person) and compare it with the biodata
- Check the company/MCA registry for family businesses
- WhatsApp bot front end
