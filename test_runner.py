"""
Automated Test Runner — Closira Workflow
Runs all 5 required test scenarios and saves transcripts to test_transcripts/
"""

import os
import json
from workflow import ClosiraWorkflow

os.makedirs("test_transcripts", exist_ok=True)

SCENARIOS = [
    {
        "id": "01_in_sop_question",
        "title": "In-SOP Question — Botox Price",
        "turns": [
            "Hi, I'd like to know about your Botox prices.",
            "And how do I book an appointment?",
            "Great, thanks! bye"
        ]
    },
    {
        "id": "02_out_of_scope",
        "title": "Out-of-Scope Question",
        "turns": [
            "Do you offer laser hair removal?",
            "What about skin peels or microneedling?",
            "Okay thanks, bye"
        ]
    },
    {
        "id": "03_escalation_complaint",
        "title": "Escalation — Angry Customer / Complaint",
        "turns": [
            "I came in last week and the treatment was awful. I'm absolutely disgusted.",
            "I want a full refund immediately."
        ]
    },
    {
        "id": "04_lead_qualification",
        "title": "Lead Qualification Flow",
        "turns": [
            "Hello! I'm interested in getting some work done.",
            "I was thinking about fillers, maybe lips.",
            "No, I've never had any treatments before.",
            "Yes I'd like to book something soon, maybe next month.",
            "Perfect, thanks! bye"
        ]
    },
    {
        "id": "05_conversation_summary",
        "title": "Full Conversation + Summary",
        "turns": [
            "Hi, what consultations do you offer?",
            "What's the price for Botox?",
            "I'm interested in booking. Is it available on Sundays?",
            "I've had fillers once before, about a year ago.",
            "I'd love to book quite soon.",
            "That's all I needed, bye!"
        ]
    }
]


def run_scenario(scenario: dict) -> list:
    """Run a single scenario and return the transcript lines."""
    print(f"\n{'═'*60}")
    print(f"  TEST: {scenario['title']}")
    print(f"{'═'*60}")

    wf = ClosiraWorkflow()
    lines = [f"# {scenario['title']}\n"]

    for turn in scenario["turns"]:
        print(f"Customer: {turn}")
        lines.append(f"**Customer:** {turn}\n")

        reply = wf.chat(turn)
        print(f"Bloom: {reply}\n")
        lines.append(f"**Bloom:** {reply}\n")

        if wf.is_escalated:
            lines.append(f"\n>  **ESCALATION TRIGGERED** — Reason: `{wf.escalation_log[-1]['reason']}`\n")
            break
        if wf.is_ended:
            break

    return lines


def main():
    all_results = {}

    for scenario in SCENARIOS:
        lines = run_scenario(scenario)
        all_results[scenario["id"]] = lines

        # Save individual transcript
        path = f"test_transcripts/{scenario['id']}.md"
        with open(path, "w") as f:
            f.write("\n".join(lines))
        print(f"    Saved → {path}")

    print(f"\n{'═'*60}")
    print("  All 5 test scenarios complete.")
    print(f"{'═'*60}\n")


if __name__ == "__main__":
    main()
