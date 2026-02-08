"""
LLM Utility — Shared Gemini client with automatic rate-limit handling.
=====================================================================
All agents use this instead of calling Gemini directly.
Handles 429 errors with exponential backoff + retry.
"""

import google.generativeai as genai
import os
import time
import json

# Configure once
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# Use gemini-2.0-flash as primary, fallback to 1.5-flash if needed
PRIMARY_MODEL = "gemini-2.5-flash"
FALLBACK_MODEL = "gemini-2.5-flash"

_primary = genai.GenerativeModel(PRIMARY_MODEL)
_fallback = genai.GenerativeModel(FALLBACK_MODEL)


def call_gemini(prompt: str, max_retries: int = 3) -> str:
    """
    Call Gemini with automatic retry on rate limit (429) errors.
    
    - Retries up to 3 times with increasing wait times
    - Falls back to gemini-1.5-flash if 2.0-flash keeps failing
    - Returns the response text
    """
    models_to_try = [
        (_primary, PRIMARY_MODEL),
        (_fallback, FALLBACK_MODEL),
    ]

    last_error = None

    for model, model_name in models_to_try:
        for attempt in range(max_retries):
            try:
                response = model.generate_content(prompt)
                return response.text.strip()

            except Exception as e:
                last_error = e
                error_str = str(e).lower()

                # Rate limit error — wait and retry
                if "429" in str(e) or "quota" in error_str or "rate" in error_str:
                    # Extract wait time from error if available, otherwise use backoff
                    wait_time = (attempt + 1) * 15  # 15s, 30s, 45s
                    
                    # Try to parse the suggested retry delay
                    if "retry in" in error_str:
                        try:
                            import re
                            match = re.search(r'retry in (\d+)', error_str)
                            if match:
                                wait_time = int(match.group(1)) + 2  # Add buffer
                        except Exception:
                            pass

                    print(f"[Rate limited on {model_name}] Waiting {wait_time}s (attempt {attempt + 1}/{max_retries})...")
                    time.sleep(wait_time)
                    continue

                # Non-rate-limit error — don't retry, move to next model
                else:
                    print(f"[Error on {model_name}]: {e}")
                    break

        # If all retries failed for this model, try next model
        print(f"[Switching from {model_name} to fallback...]")

    # All models and retries exhausted
    raise Exception(f"All Gemini models failed after retries. Last error: {last_error}")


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
