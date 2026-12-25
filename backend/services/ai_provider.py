
from google import genai
from openai import OpenAI

from backend.core.config import (
    AI_PROVIDER,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GROQ_API_KEY,
    GROQ_MODEL,
)


def generate_response(
    prompt: str,
    context: str | None = None
) -> dict:
    """
    Generate an AI response using the configured provider.

    Supported providers:
    1. mock   - Local testing without API calls.
    2. gemini - Google Gemini API.
    3. groq   - Groq API using OpenAI-compatible SDK.
    """

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    # ==========================================
    # PREPARE PROMPT
    # ==========================================

    combined_prompt = prompt

    if context:
        combined_prompt = (
            f"Context:\n{context}\n\n"
            f"User request:\n{prompt}"
        )

    # ==========================================
    # MOCK PROVIDER
    # ==========================================

    if AI_PROVIDER == "mock":
        return {
            "provider": "mock",
            "model": "mock-model",
            "response": (
                "This is a simulated AI response. "
                "The AICUXORA security pipeline successfully "
                "reached the AI provider stage."
            ),
            "success": True,
        }

    # ==========================================
    # GEMINI PROVIDER
    # ==========================================

    if AI_PROVIDER == "gemini":
        try:
            client = genai.Client(
                api_key=GEMINI_API_KEY
            )

            result = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=combined_prompt
            )

            response_text = result.text

            if not response_text:
                raise RuntimeError(
                    "Gemini returned an empty response."
                )

            return {
                "provider": "gemini",
                "model": GEMINI_MODEL,
                "response": response_text,
                "success": True,
            }

        except Exception:
            raise RuntimeError(
                "Gemini response generation failed. "
                "Check your API key, model configuration, "
                "quota, and network connection."
            )

    # ==========================================
    # GROQ PROVIDER
    # ==========================================

    if AI_PROVIDER == "groq":
        try:
            client = OpenAI(
                api_key=GROQ_API_KEY,
                base_url="https://api.groq.com/openai/v1"
            )

            result = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": combined_prompt
                    }
                ],
                temperature=0.7,
                max_tokens=1024
            )

            response_text = result.choices[0].message.content

            if not response_text:
                raise RuntimeError(
                    "Groq returned an empty response."
                )

            return {
                "provider": "groq",
                "model": GROQ_MODEL,
                "response": response_text,
                "success": True,
            }

        except Exception:
            raise RuntimeError(
                "Groq response generation failed. "
                "Check your API key, model availability, "
                "usage limits, and network connection."
            )

    raise RuntimeError("Unsupported AI provider.")
