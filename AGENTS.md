# AGENTS.md

Instructions for AI coding agents (Claude Code, Codex, Cursor, etc.) working in this repository.

## Project in one line

Rishta Check is a Python agent that verifies the claims in an Indian marriage biodata against public information (Google Lens + Google Search via SerpAPI) and writes a fair, evidence-based report. Claude does the reasoning; this repo runs the loop and the tools.

## Read first

| Doc | When |
|---|---|
| [docs/rules.md](docs/rules.md) | **Always.** Privacy and engineering rules you must not break. |
| [docs/architecture.md](docs/architecture.md) | Before touching `agent.py` or `tools.py`. |
| [docs/design.md](docs/design.md) | Before changing the UI, CLI or report format. |
| [docs/prd.md](docs/prd.md) | Before adding a feature (check goals and non-goals). |
| [docs/task.md](docs/task.md) | To pick up work; update it when you finish something. |
| [docs/memory.md](docs/memory.md) | For past decisions; add an entry for any new decision or lesson. |

## Layout

```
agent.py        agent loop, tool schemas, crop, report → Markdown
tools.py        SerpAPI (Lens, Google) + imgbb upload
prompts.py      system prompt + first-message builders
app.py          Streamlit UI
check.py        CLI
test_agent.py   offline end-to-end test (fake Claude + fake tools)
docs/           PRD, architecture, design, rules, tasks, memory
.claude/skills/rishta-check/SKILL.md   how to run a check
```

## Commands

```powershell
pip install -r requirements.txt
python test_agent.py path\to\any.jpg     # offline test, no keys needed; must print ALL GOOD
streamlit run app.py                     # web UI
python check.py --biodata b.jpg --photo p.jpg --out report.md
```

On Windows set `$env:PYTHONIOENCODING = "utf-8"` if emoji output errors in the console.

## Agent roles inside the app

There is one runtime agent: **Claude in `agent.run_check`**, driven by `prompts.SYSTEM_PROMPT`. Its tools and the report schema are listed in [docs/architecture.md](docs/architecture.md#tools-exposed-to-the-model). If you add a tool:

1. Add the schema to `TOOL_SCHEMAS` (keep the order stable; append new tools before `submit_report`).
2. Handle it in `_run_tool`; raise `tools.ToolError` on bad input.
3. Mention when to use it in `SYSTEM_PROMPT`.
4. Add a fake for it and a step in `test_agent.py`.
5. Update `docs/architecture.md`.

## Working rules for agents

- Do not weaken the guardrails in `SYSTEM_PROMPT` (claims only, no face recognition, unverified ≠ false, untrusted search results).
- Never send the phone number to the model or any service; keep the leak assertion in `test_agent.py`.
- Never commit `.env`, real biodata/photos or generated reports.
- Run the offline test after every change to `agent.py`, `tools.py` or `prompts.py`.
- Don't make live API calls (they cost money) unless the user asks.
- Keep changes small and match the existing style (type hints, short functions, no new dependencies without reason).
