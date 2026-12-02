"""CLI: python check.py --biodata biodata.jpg --photo p1.jpg --photo p2.jpg --notes "..." """
import argparse
import json
from pathlib import Path

try:  # optional: read keys from a .env file next to this script
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).with_name(".env"))
except ImportError:
    pass

from agent import report_to_markdown, run_check


def main():
    ap = argparse.ArgumentParser(description="Verify a marriage biodata with an AI agent")
    ap.add_argument("--biodata", action="append", required=True, help="biodata image (repeatable)")
    ap.add_argument("--photo", action="append", default=[], help="photo of the person (repeatable)")
    ap.add_argument("--notes", default="", help="what relatives/the person said, e.g. 'lives in Bangalore'")
    ap.add_argument("--phone", default="", help="number the match shared (never sent to the model)")
    ap.add_argument("--upi-name", default="", help="name your GPay/PhonePe showed for that number")
    ap.add_argument("--caller-id-name", default="", help="name your caller-ID app showed")
    ap.add_argument("--language", default="Hinglish")
    ap.add_argument("--out", default="report.md")
    a = ap.parse_args()

    report = run_check(a.biodata, a.photo, a.notes, a.language,
                       phone=a.phone, upi_name=a.upi_name, caller_id_name=a.caller_id_name)
    md = report_to_markdown(report)
    Path(a.out).write_text(md, encoding="utf-8")
    Path(a.out).with_suffix(".json").write_text(json.dumps(report, indent=2, ensure_ascii=False),
                                                encoding="utf-8")
    print("\n" + md + f"\n\nSaved to {a.out}")


if __name__ == "__main__":
    main()
