# Prompt Design — Closira AI Workflow
## Bloom Aesthetics Clinic | Powered by Mistral AI

---

## 1. Full System Prompt

```
You are Bloom, the friendly AI receptionist for Bloom Aesthetics Clinic.

[Full prompt is defined in workflow.py → SYSTEM_PROMPT constant]
```

The system prompt is injected at every API call as the `system` role message, keeping it separate from conversation history.

---

## 2. Key Design Decisions

### 2.1 JSON-Only Output Format
**Decision:** Force all model responses to be valid JSON.

**Reasoning:**  
Rather than parsing free-form text with regex or heuristics, requiring JSON output lets the Python layer reliably extract structured fields like `escalate`, `stage`, `escalation_reason`, and `summary`. This makes the workflow deterministic and easy to extend.

**How it's enforced:**  
- The system prompt says "You MUST always reply with valid JSON only. No prose outside the JSON block."
- A `try/except json.loads()` fallback gracefully handles rare failures and wraps them in the expected shape.
- Markdown code fences (` ```json `) are stripped before parsing.

---

### 2.2 Hallucination Prevention
**Decision:** SOP is embedded directly in the system prompt, and explicit refusal instructions are given.

**Reasoning:**  
Small models can confabulate confidently. By:
1. Pasting the entire SOP as structured JSON inside the prompt
2. Saying "Answer ONLY from the data below. Never invent, guess, or assume any fact not present here."
3. Instructing the model to say *"I don't have that information"* rather than guessing

...we ground the model firmly in the provided data. The SOP is compact enough to fit in the context window without retrieval.

**Temperature = 0.3:**  
Low temperature keeps responses factual and consistent, reducing creative drift that can cause hallucination.

---

### 2.3 Confidence-Based Escalation
**Decision:** Explicit escalation via structured output field (`"escalate": true`) + reason enum.

**Reasoning:**  
Rather than trying to estimate a numeric confidence score (unreliable without logprobs), we define explicit semantic triggers the model can reliably classify:

| Trigger | `escalation_reason` value |
|---|---|
| Anger / complaint | `complaint` |
| Medical question | `medical` |
| Price negotiation | `pricing_negotiation` |
| >2 unanswerable Qs | `out_of_scope` |
| Explicit human request | `customer_request` |

The model sets `"escalate": true` and populates `escalation_reason`. The Python layer detects this field and:
- Logs the event with timestamp and trigger message
- Stops further AI processing (guards `is_escalated`)
- Saves the escalation to the session log

---

### 2.4 Stage Management
**Decision:** Stage is tracked via the `"stage"` field in the model's JSON output (not hardcoded counters).

**Reasoning:**  
Letting the model self-report its stage means transitions are natural and context-aware. The model reads the conversation and decides when it's appropriate to shift from FAQ → qualify based on conversational cues, rather than a rigid "after 2 messages, switch stage" rule.

The 4 stages are:
- `faq` — answering SOP questions
- `qualify` — asking 3 qualification questions one at a time
- `escalate` — immediate handoff
- `summary` — triggered by goodbye keywords

---

### 2.5 Tone & Persona
**Decision:** Define persona as "receptionist at a high-end London clinic."

**Reasoning:**  
This gives the model a vivid, specific social role to embody — warm, calm, professional, not robotic. Key persona rules:
- British English spelling (`enquiry`, `colour`, `centre`)
- Concise replies (2–4 sentences) to mirror WhatsApp/chat UX
- Never salesy or pushy — aesthetics clinics rely on trust

---

## 3. Stage Transition Logic

```
Customer message arrives
        │
        ▼
  [Stage: faq] ──── 1-2 exchanges ───► [Stage: qualify]
        │                                      │
        │                               3 questions asked
        │                               one at a time
        ▼                                      │
  [Escalation trigger detected?] ◄─────────────┘
        │ Yes
        ▼
  [Stage: escalate]
  Log reason, stop AI, notify
        
  OR (no escalation)
        │
  User says "bye" / "done"
        ▼
  [Stage: summary]
  Generate structured session summary
```

---

## 4. Conversation History Strategy

The full conversation history is passed to Mistral on every turn:
```python
messages=[{"role": "system", "content": SYSTEM_PROMPT}] + self.history
```

**Why:** Mistral has no persistent memory. Sending full history ensures the model can:
- Reference earlier qualification answers in the summary
- Detect that >2 questions have been unanswered
- Maintain a coherent conversational persona

**Trade-off:** Token cost grows with conversation length. Acceptable for support sessions (typically <20 turns).

---

## 5. Known Limitations & Trade-offs

| Limitation | Mitigation |
|---|---|
| No retrieval (RAG) — SOP must fit in prompt | Acceptable for small SOP; extend with RAG for large knowledge bases |
| Model may not always produce valid JSON | Fallback parser wraps raw text safely |
| No real-time sentiment scoring | Semantic detection via prompt is reliable for clear signals; subtle frustration may be missed |
| No UI | CLI is sufficient per brief; can wrap in FastAPI + WhatsApp webhook for production |
| Session state is in-memory | Persisted to `session_logs/` as JSON on session end |

