"""
LLM Utility — Shared LLM client with automatic rate-limit handling.
=====================================================================
All agents use this instead of calling LLM directly.

UPDATED: Uses Groq (llama-3.3-70b) instead of Gemini for reliability.
"""

from groq import Groq
import os
import time
import json

# Configure Groq client
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Use llama-3.3-70b-versatile - fast and reliable
PRIMARY_MODEL = "llama-3.3-70b-versatile"


def call_gemini(prompt: str, max_retries: int = 3) -> str:
    """
    Call LLM (Groq) with automatic retry on rate limit errors.
    Name kept as call_gemini for backward compatibility.

    - Retries up to 3 times with increasing wait times
    - Returns the response text
    """
    last_error = None

    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=PRIMARY_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0
            )
            return response.choices[0].message.content.strip()

        except Exception as e:
            last_error = e
            error_str = str(e).lower()

            # Rate limit error — wait and retry
            if "429" in str(e) or "quota" in error_str or "rate" in error_str:
                wait_time = (attempt + 1) * 10  # 10s, 20s, 30s

                print(f"[Rate limited] Waiting {wait_time}s (attempt {attempt + 1}/{max_retries})...")
                time.sleep(wait_time)
                continue

            # Non-rate-limit error — don't retry
            else:
                print(f"[Error]: {e}")
                break

    # All retries exhausted
    raise Exception(f"LLM call failed after retries. Last error: {last_error}")


def parse_json_response(response_text: str) -> dict:
    """
    Parse JSON from LLM response, handling markdown wrappers.
    Shared across all agents.
    """
    text = response_text.strip()

    # Remove markdown code blocks
    if text.startswith("```"):
        lines = text.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines).strip()

    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON within the text
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end > start:
            return json.loads(text[start:end])
        raise
