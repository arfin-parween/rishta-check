"""Offline test: fake Claude + fake SerpAPI, checks the agent loop end to end.
Run: python test_agent.py path/to/biodata.jpg
"""
import sys
from types import SimpleNamespace as NS

import agent
import tools


def tu(i, name, inp):
    return NS(type="tool_use", id=f"t{i}", name=name, input=inp)


SCRIPT = [
    [tu(1, "crop_image", {"image_id": "biodata_1", "left": 0.74, "top": 0.1, "right": 0.93, "bottom": 0.22})],
    [tu(2, "reverse_image_search", {"image_id": "crop_1"}),
     tu(3, "web_search", {"query": "Ashique Khan CA finalist linkedin"})],
    [tu(4, "reverse_image_search", {"image_id": "photo_9"})],  # bad id -> error path
    [tu(5, "submit_report", {
        "risk_level": "medium", "is_real_person_likely": True,
        "summary": "Banda real lagta hai, par Google wala claim confirm nahi hua.",
        "claims": [
            {"claim": "Works at Google LLC", "status": "unverified",
             "evidence": "LinkedIn shows LegalPay till Jan 2026; no Google entry", "source": "https://linkedin.com/in/x"},
            {"claim": "CA Final Group I cleared", "status": "consistent", "evidence": "Headline: CA finalist"},
        ],
        "photo_findings": ["photo_1: Gopaldas Bhawan, Delhi visible"],
        "questions_to_ask": ["Aap kis company mein kaam karte ho?"],
    })],
]


class FakeClient:
    def __init__(self):
        self.calls = 0
        self.messages = self

    def create(self, **kw):
        assert kw["tools"] and kw["system"]
        intro = kw["messages"][0]["content"][0]["text"]
        assert "9876543210" not in str(kw["messages"]), "phone number leaked to model"
        assert "ASHIQUE KHAN" in intro and "phone given" in intro
        out = NS(content=SCRIPT[self.calls], stop_reason="tool_use")
        self.calls += 1
        return out


tools.upload_temp_image = lambda p, expire_seconds=600: "https://i.ibb.co/fake.jpg"
tools.reverse_image_search = lambda url, limit=12: {"match_count": 1, "top_matches": [
    {"title": "Ashique khan - CA finalist", "link": "https://linkedin.com/in/x", "source": "LinkedIn", "exact_match": True}]}
tools.web_search = lambda q, limit=8: {"query": q, "results": [{"title": "r", "link": "https://e.com", "snippet": "s"}]}

if __name__ == "__main__":
    img = sys.argv[1]
    client = FakeClient()
    report = agent.run_check([img], [img], notes="lives in Bangalore", client=client,
                             phone="9876543210", upi_name="ASHIQUE KHAN")
    assert client.calls == 4, client.calls
    md = agent.report_to_markdown(report)
    assert "Google" in md and "❔ unverified" in md
    print(md)
    print("\nALL GOOD")
