"""
Closira AI Customer Support Workflow — Powered by Mistral AI
Stages:
FAQ Answering → Lead Qualification → Escalation Detection → Conversation Summary
"""

import os
import json
import datetime
import sys
import time
import re
from dotenv import load_dotenv
from mistralai.client import MistralClient
from mistralai.models.chat_completion import ChatMessage

load_dotenv()


SOP = {
    "business": "Bloom Aesthetics Clinic",
    "hours": "Monday to Saturday, 9 AM – 7 PM",
    "services": {
        "botox": {
            "price": "from £200",
            "description": "Anti-wrinkle injectable treatment"
        },
        "fillers": {
            "price": "from £250",
            "description": "Lip and facial filler treatment"
        },
        "consultation": {
            "price": "Free",
            "description": "Initial consultation before any treatment"
        }
    },
    "booking": {
        "channels": ["WhatsApp", "website"],
        "cancellation_policy": "24-hour notice required for cancellations",
        "website": "www.bloomaesthetics.co.uk",
        "whatsapp": "+44 7000 123456"
    },
    "escalation_triggers": [
        "complaint or strong dissatisfaction",
        "medical or health-related question",
        "pricing negotiation or discount request",
        "more than 2 questions unanswerable from SOP",
        "explicit request to speak to a human"
    ]
}

SOP_TEXT = json.dumps(SOP, indent=2)

SYSTEM_PROMPT = f"""
You are Bloom, the friendly AI receptionist for Bloom Aesthetics Clinic.

## YOUR ROLE
Handle inbound customer enquiries warmly and professionally.

## SOP — YOUR ONLY SOURCE OF TRUTH

{SOP_TEXT}

## ABSOLUTE RULES
1. Answer ONLY from SOP
2. Never hallucinate
3. If info missing, say:
   "I don't have that information."
4. Always return VALID JSON ONLY

## ESCALATE IF:
- complaint
- angry customer
- medical question
- pricing negotiation
- customer asks for human
- >2 unanswered questions

## STAGES
faq → qualify → escalate → summary

## OUTPUT FORMAT

Normal:
{{
  "stage": "faq",
  "message": "reply",
  "escalate": false,
  "escalation_reason": null,
  "qualification_update": {{}},
  "summary": null
}}

Escalation:
{{
  "stage": "escalate",
  "message": "handoff message",
  "escalate": true,
  "escalation_reason": "complaint",
  "qualification_update": {{}},
  "summary": null
}}

Summary:
{{
  "stage": "summary",
  "message": "goodbye",
  "escalate": false,
  "escalation_reason": null,
  "qualification_update": {{}},
  "summary": {{
      "customer_intent": "",
      "key_details": "",
      "sop_gaps": "",
      "recommended_next_action": ""
  }}
}}

IMPORTANT: Keep your response as valid JSON only, no additional text.
"""


class ClosiraWorkflow:

    def __init__(self):

        api_key = os.getenv("MISTRAL_API_KEY")

        if not api_key:
            raise ValueError("MISTRAL_API_KEY not found in .env")

        self.client = MistralClient(api_key=api_key)

        self.model = "mistral-small"

        self.history = []

        self.qualification_data = {}

        self.escalation_log = []

        self.transcript = []

        self.session_id = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

        self.is_escalated = False

        self.is_ended = False
        
        self.streaming = True  # Enable streaming by default
        self.stream_delay = 0.02  # Faster delay between characters


    def _extract_message_from_json(self, text):
        """Extract only the message field from JSON response"""
        # Try to find JSON in the text
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group())
                return data.get("message", text)
            except:
                pass
        return text

    def _stream_text(self, text):
        """Print text character by character with faster speed"""
        if not self.streaming:
            print(text, end="", flush=True)
            return
        
        # Print each character with faster delay
        for char in text:
            print(char, end="", flush=True)
            time.sleep(self.stream_delay)
        print()  

    def _call_mistral_streaming(self, user_message):
        """Stream the response from Mistral AI with JSON extraction"""
        
        self.history.append({
            "role": "user",
            "content": user_message
        })

        messages = [
            ChatMessage(
                role="system",
                content=SYSTEM_PROMPT
            )
        ]

        for msg in self.history:
            messages.append(
                ChatMessage(
                    role=msg["role"],
                    content=msg["content"]
                )
            )

        stream_response = self.client.chat_stream(
            model=self.model,
            messages=messages,
            temperature=0.3
        )
    
        full_response = ""
        
        for chunk in stream_response:
            if chunk.choices[0].delta.content is not None:
                content_chunk = chunk.choices[0].delta.content
                full_response += content_chunk
        

        raw = full_response.strip()
        
        if raw.startswith("```"):
            raw = raw.replace("```json", "")
            raw = raw.replace("```", "").strip()
        
        try:
            parsed = json.loads(raw)
        except Exception as e:
            print(f"⚠️ JSON parsing error: {e}")
            parsed = {
                "stage": "faq",
                "message": raw,
                "escalate": False,
                "escalation_reason": None,
                "qualification_update": {},
                "summary": None
            }
        
        # Extract and stream only the message
        message_text = parsed.get("message", "")
        print("\nBloom: ", end="", flush=True)
        if self.streaming:
            for char in message_text:
                print(char, end="", flush=True)
                time.sleep(self.stream_delay)
            print()
        else:
            print(message_text)
        
        self.history.append({
            "role": "assistant",
            "content": json.dumps(parsed)
        })
        
        return parsed

    def _call_mistral(self, user_message):
        """Non-streaming fallback method"""
        self.history.append({
            "role": "user",
            "content": user_message
        })

        messages = [
            ChatMessage(
                role="system",
                content=SYSTEM_PROMPT
            )
        ]

        for msg in self.history:
            messages.append(
                ChatMessage(
                    role=msg["role"],
                    content=msg["content"]
                )
            )

        response = self.client.chat(
            model=self.model,
            messages=messages,
            temperature=0.3
        )

        raw = response.choices[0].message.content.strip()

        # Remove markdown formatting if present
        if raw.startswith("```"):
            raw = raw.replace("```json", "")
            raw = raw.replace("```", "").strip()

        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {
                "stage": "faq",
                "message": raw,
                "escalate": False,
                "escalation_reason": None,
                "qualification_update": {},
                "summary": None
            }

        self.history.append({
            "role": "assistant",
            "content": json.dumps(parsed)
        })

        return parsed


    def _log(self, speaker, text):
        self.transcript.append({
            "speaker": speaker,
            "text": text,
            "timestamp": datetime.datetime.now().isoformat()
        })

    def _handle_escalation(self, parsed):
        reason = parsed.get("escalation_reason", "unknown")
        
        self.escalation_log.append({
            "reason": reason,
            "timestamp": datetime.datetime.now().isoformat()
        })
        
        self.is_escalated = True
        
        print("\n" + "="*50)
        print("⚠️ ESCALATION DETECTED")
        print(f"Reason: {reason}")
        print("="*50 + "\n")

    def _save_session(self):
        os.makedirs("session_logs", exist_ok=True)
        
        path = f"session_logs/session_{self.session_id}.json"
        
        with open(path, "w") as f:
            json.dump({
                "session_id": self.session_id,
                "transcript": self.transcript,
                "qualification_data": self.qualification_data,
                "escalation_log": self.escalation_log
            }, f, indent=2)
        
        print(f"\n Session saved → {path}")


    def _print_summary(self, summary):
        print("\n" + "="*60)
        print(" CONVERSATION SUMMARY")
        print("="*60)
        
        print("Customer Intent:")
        print(summary.get("customer_intent"))
        
        print("\nKey Details:")
        print(summary.get("key_details"))
        
        print("\nSOP Gaps:")
        print(summary.get("sop_gaps"))
        
        print("\nRecommended Next Action:")
        print(summary.get("recommended_next_action"))
        
        print("="*60 + "\n")


    def chat(self, user_input):
        if self.is_escalated:
            return "A human agent will contact you shortly."
        
        if self.is_ended:
            return "Session already ended."
        
        self._log("Customer", user_input)
        
        # streaming method
        parsed = self._call_mistral_streaming(user_input)
        
        if parsed.get("qualification_update"):
            self.qualification_data.update(
                parsed["qualification_update"]
            )
        
        if parsed.get("escalate"):
            self._handle_escalation(parsed)
        
        if parsed.get("stage") == "summary":
            self.is_ended = True
            
            if parsed.get("summary"):
                self._print_summary(parsed["summary"])
            
            self._save_session()
        
        message = parsed.get("message", "")
        self._log("Bloom", message)
        
        return message

    def run(self):
        print("\n" + "="*60)
        print(" BLOOM AESTHETICS AI RECEPTIONIST")
        print("="*60)
        print("\n Fast streaming mode: ON (smooth typing effect)")
        print(" Type 'exit' or 'quit' to end the conversation\n")
        
        while True:
            user_input = input("\nYou: ").strip()
            
            if user_input.lower() in ['exit', 'quit']:
                goodbye = "Thank you for contacting Bloom Aesthetics! Have a great day! "
                print("\nBloom: ", end="", flush=True)
                for char in goodbye:
                    print(char, end="", flush=True)
                    time.sleep(0.02)
                print()
                break
            
            if not user_input:
                continue
            
            response = self.chat(user_input)
            
            if self.is_escalated or self.is_ended:
                break

    def toggle_streaming(self, enabled=None):
        """Toggle streaming mode on/off"""
        if enabled is not None:
            self.streaming = enabled
        else:
            self.streaming = not self.streaming
        
        status = "ON" if self.streaming else "OFF"
        print(f"\n🔧 Streaming mode: {status}")
        return self.streaming
    
    def set_stream_delay(self, seconds):
        """Set the delay between characters (default: 0.02 seconds)"""
        self.stream_delay = max(0.005, min(0.1, seconds))  #stream setting here
        print(f"\n🔧 Stream delay set to {self.stream_delay} seconds")



if __name__ == "__main__":
    workflow = ClosiraWorkflow()

    # workflow.set_stream_delay(0.01)  # Even faster streaming
    # workflow.toggle_streaming(False)  # Disable streaming
    
    workflow.run()