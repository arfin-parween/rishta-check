---
name: rishta-check
description: Run a Rishta Check on a marriage biodata and photos, then explain the report. Use when the user asks to check, verify or analyse a biodata, a rishta/marriage profile, or photos of a proposed match with this project.
---

# Rishta Check

Runs the project's CLI to verify a biodata's claims against public information and helps the user read the result.

## Before running

1. **Inputs.** Ask for (or locate) the file paths:
   - biodata image(s): required (jpg/png/webp; PDF is not supported yet, ask for a screenshot)
   - photos of the person: optional
   - notes from relatives: optional
   - phone check: optional; the *names* the user saw in their own GPay/PhonePe "Pay" screen or caller-ID app. Remind them not to send money.
2. **Keys.** Check that `ANTHROPIC_API_KEY` is set (env or `.env`). If `SERPAPI_API_KEY` or `IMGBB_API_KEY` is missing, warn that searches will fail and most claims will be *unverified*. Never print key values.
3. **Cost.** A live run spends API credit (a few cents). Confirm with the user before the first run in a session.

## Run

From the project root:

```powershell
$env:PYTHONIOENCODING = "utf-8"
python check.py --biodata "<biodata.jpg>" --photo "<p1.jpg>" `
  --notes "<notes>" --upi-name "<NAME SHOWN>" --language Hinglish --out report.md
```

- Repeat `--biodata` / `--photo` for multiple files.
- Pass `--phone` only as a flag that a number was shared; it is never sent to the model.
- Output: `report.md` and `report.json` in the project root.

For a dry run without keys: `python test_agent.py "<any image>"` (must print `ALL GOOD`).

## Explaining the report

- Lead with the risk level and the one or two findings that drive it.
- Status meanings: ✅ verified (independent evidence), 🟢 consistent (fits, not proven), ❔ unverified (nothing found, **not** negative), ❌ contradicted (evidence conflicts).
- A photo found on another person's profile or a stock site is the strongest red flag; say so plainly.
- No online presence is normal for private people. Don't let the user read *unverified* as *fake*.
- End with the report's "questions to ask", and remind them to confirm in person.

## Never

- Search the phone number, look for relatives' profiles, or gather anything the biodata didn't claim.
- Try to find the same *face* in other photos (face recognition).
- Call the person a fraud or fake; describe the evidence.
- Share or upload the report anywhere: it contains a real person's details.
