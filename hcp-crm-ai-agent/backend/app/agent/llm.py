"""
Thin wrapper around Groq-hosted LLMs used throughout the LangGraph agent.

Primary model: gemma2-9b-it (fast, cheap - good for extraction/classification)
Fallback / heavier-reasoning model: llama-3.3-70b-versatile
"""
import os
import json
import logging
from langchain_groq import ChatGroq

logger = logging.getLogger(__name__)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
PRIMARY_MODEL = os.getenv("GROQ_MODEL", "gemma2-9b-it")
FALLBACK_MODEL = os.getenv("GROQ_FALLBACK_MODEL", "llama-3.3-70b-versatile")


def get_llm(model: str = None, temperature: float = 0.2):
    """Return a configured ChatGroq client. Raises if no API key is set."""
    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Create a key at https://console.groq.com/keys "
            "and add it to your .env file."
        )
    return ChatGroq(
        api_key=GROQ_API_KEY,
        model=model or PRIMARY_MODEL,
        temperature=temperature,
    )


def llm_json_call(prompt: str, system: str = "", model: str = None) -> dict:
    """
    Call the LLM and force-parse a JSON object out of the response.
    Falls back to the larger model if the primary model's output isn't
    valid JSON (gemma2-9b-it occasionally wraps JSON in prose).
    """
    llm = get_llm(model=model)
    messages = []
    if system:
        messages.append(("system", system))
    messages.append(("human", prompt))

    result = llm.invoke(messages)
    text = result.content.strip()

    parsed = _try_parse_json(text)
    if parsed is not None:
        return parsed

    # Retry once with the stronger model, asking it to strictly emit JSON
    logger.info("Primary model did not return clean JSON, retrying with fallback model")
    llm_fallback = get_llm(model=FALLBACK_MODEL)
    strict_prompt = (
        f"{prompt}\n\nRespond with ONLY a single valid JSON object. "
        "No markdown fences, no commentary."
    )
    messages[-1] = ("human", strict_prompt)
    result = llm_fallback.invoke(messages)
    parsed = _try_parse_json(result.content.strip())
    if parsed is not None:
        return parsed

    raise ValueError(f"Could not parse JSON from LLM output: {result.content[:300]}")


def _try_parse_json(text: str):
    # Strip markdown code fences if present
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to locate the first {...} block
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                return None
        return None
