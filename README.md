# Closira — AI Customer Support Workflow
### Bloom Aesthetics Clinic | Powered by Mistral AI

A Python CLI workflow that handles inbound customer conversations across four stages:
FAQ answering → Lead qualification → Escalation detection → Conversation summary.

---

## Project Structure

```
closira/
├── workflow.py            # Core AI engine (stages, Mistral calls, logging)
├── test_runner.py         # Automated test runner for all 5 scenarios
├── prompt_design.md       # System prompt + design decisions
├── README.md              # This file
├── requirements.txt       # Python dependencies
├── session_logs/          # Auto-created; stores JSON session logs
└── test_transcripts/      # Auto-created by test_runner.py
    ├── 01_in_sop_question.md
    ├── 02_out_of_scope.md
    ├── 03_escalation_complaint.md
    ├── 04_lead_qualification.md
    └── 05_conversation_summary.md
```

---

## Setup

### 1. Clone & install dependencies

```bash
git clone <https://github.com/vansh565/Closira-Project.git>
cd closira
pip install -r requirements.txt
```

### 2. Set your Mistral API key

```bash
Create env 

export MISTRAL_API_KEY="your_key_here"// create Api
```

Get your key at: https://console.mistral.ai

### 3. Run the interactive chatbot

```bash
python workflow.py
```

### 4. Run all automated test scenarios

```bash
python test_runner.py
```

Transcripts are saved to `test_transcripts/`.

---

## How It Works

### Stage 1 — FAQ Answering
The AI answers customer questions using **only** the embedded SOP. It will not hallucinate facts not present in the SOP. If it cannot answer, it says so and counts toward the escalation threshold.

### Stage 2 — Lead Qualification
After 1–2 exchanges, the AI naturally transitions to asking 3 qualification questions:
1. What treatment are they interested in?
2. Have they had aesthetics treatments before?
3. Are they looking to book soon?

Answers are collected in `qualification_data` and included in the session summary.

### Stage 3 — Escalation Detection
The AI immediately escalates (sets `escalate: true`) when it detects:
- **Complaint / anger** — e.g. "this is terrible", "I'm disgusted"
- **Medical question** — e.g. "I have a condition", "are there side effects"
- **Pricing negotiation** — e.g. "can you do cheaper", "give me a discount"
- **>2 unanswerable questions** — out-of-scope topics
- **Explicit human request** — "speak to a real person"

Each escalation is logged with timestamp, reason, and trigger message to `session_logs/`.

### Stage 4 — Conversation Summary
When the customer says "bye", "done", "end", "goodbye", or similar, the AI generates:
```json
{
  "customer_intent": "...",
  "key_details": "...",
  "sop_gaps": "...",
  "recommended_next_action": "..."
}
```
The full session is saved to `session_logs/session_<timestamp>.json`.

---

## SOP Data

The AI operates on this SOP (defined in `workflow.py`):

| Field | Value |

| Business | Bloom Aesthetics Clinic |
| Hours | Mon–Sat, 9 AM – 7 PM |
| Botox | from £200 |
| Fillers | from £250 |
| Consultation | Free |
| Booking | WhatsApp or website |
| Cancellation | 24-hour notice required |

---

## Dependencies

```
mistralai>=1.0.0
```

---

## Model Choice

Uses `mistral-large-latest` — Mistral's most capable instruction-following model, well-suited for JSON output and nuanced conversation.

To use a smaller/cheaper model, change `self.model` in `workflow.py`:
```python
self.model = "mistral-small-latest"   # faster, cheaper
self.model = "open-mistral-7b"        # open-source option
```

---

## Trade-offs & Known Limitations

- **No UI** — CLI only, as specified. Can be wrapped in FastAPI + WhatsApp webhook for production.
- **In-memory state** — Session data is persisted to JSON on session end; no database.
- **SOP in prompt** — Works well for small SOPs. For large knowledge bases, use RAG with a vector store.
- **Subtle sentiment** — Very mild frustration may not trigger escalation; clear signals (complaint language) are reliably detected.
- **Token growth** — Full conversation history is sent on each turn; fine for typical support sessions.
