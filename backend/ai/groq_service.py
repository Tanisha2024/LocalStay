
"""
LocalStay - Shared Groq AI Service

This module provides a reusable connection to Groq.
All AI features will use this shared service.
"""

import os

from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq


# ========================================
# 1. LOCATE PROJECT ROOT
# ========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]


# ========================================
# 2. LOAD ENVIRONMENT VARIABLES
# ========================================

ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)


# ========================================
# 3. MODEL CONFIGURATION
# ========================================

DEFAULT_MODEL = "openai/gpt-oss-20b"

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    DEFAULT_MODEL
).strip()


# ========================================
# 4. CREATE GROQ CLIENT
# ========================================

@lru_cache(maxsize=1)
def get_groq_client() -> Groq:

    api_key = os.getenv("GROQ_API_KEY", "").strip()

    if not api_key:

        raise RuntimeError(
            "GROQ_API_KEY is missing. "
            "Please configure it in the project .env file."
        )

    return Groq(
        api_key=api_key,
        timeout=30.0,
        max_retries=2
    )


# ========================================
# 5. GENERATE AI RESPONSE
# ========================================

def generate_text(
    messages: list[dict[str, str]],
    temperature: float = 0.2,
    max_completion_tokens: int = 1200
) -> str:

    if not messages:

        raise ValueError(
            "At least one message is required."
        )

    client = get_groq_client()

    response = client.chat.completions.create(

        model=GROQ_MODEL,

        messages=messages,

        temperature=temperature,

        max_completion_tokens=max_completion_tokens,
        reasoning_effort="low",
        include_reasoning=False,

    )

    if not response.choices:

        raise RuntimeError(
            "Groq returned an empty response."
        )

    content = response.choices[0].message.content

    if not isinstance(content, str) or not content.strip():

        raise RuntimeError(
            "Groq returned an empty text response."
        )

    return content.strip()
