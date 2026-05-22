import os
import json
import time
import logging
try:
    from mistralai import Mistral
except ImportError:
    from mistralai.client import Mistral  # namespace package (v2.x sans __init__ racine)
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

_RETRY_ATTEMPTS = 4
_RETRY_BASE_DELAY = 5  # seconds


def _with_retry(fn, *args, **kwargs):
    """Call fn(*args, **kwargs) with exponential backoff on 429 rate-limit errors."""
    for attempt in range(_RETRY_ATTEMPTS):
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            is_rate_limit = (
                "429" in str(e) or
                "rate_limited" in str(e).lower() or
                "rate limit" in str(e).lower()
            )
            if is_rate_limit and attempt < _RETRY_ATTEMPTS - 1:
                delay = _RETRY_BASE_DELAY * (2 ** attempt)
                logger.warning("Mistral rate limit hit — retrying in %ss (attempt %d/%d)", delay, attempt + 1, _RETRY_ATTEMPTS)
                time.sleep(delay)
            else:
                raise

_client: Mistral | None = None


def get_client() -> Mistral:
    global _client
    if _client is None:
        api_key = os.getenv("MISTRAL_API_KEY")
        if not api_key:
            raise ValueError("MISTRAL_API_KEY manquant dans .env")
        _client = Mistral(api_key=api_key)
    return _client


def chat(
    system: str,
    user: str,
    model: str | None = None,
    temperature: float = 0.3,
) -> str:
    """Appel LLM simple (texte → texte)."""
    client = get_client()
    model = model or os.getenv("MISTRAL_MODEL", "mistral-large-latest")
    response = _with_retry(
        client.chat.complete,
        model=model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return response.choices[0].message.content.strip()


def chat_json(
    system: str,
    user: str,
    model: str | None = None,
    temperature: float = 0.1,
) -> dict:
    """Appel LLM avec sortie JSON parsée. Lève ValueError si parsing échoue."""
    raw = chat(
        system=system + "\n\nRéponds UNIQUEMENT en JSON valide, sans markdown ni backticks.",
        user=user,
        model=model,
        temperature=temperature,
    )
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            raise ValueError(f"Mistral n'a pas renvoyé du JSON valide : {e}\n\nRaw:\n{raw}")


def chat_history(
    system: str,
    messages: list[dict],
    model: str | None = None,
    temperature: float = 0.7,
) -> str:
    """Appel LLM avec historique complet (Acte 2 — simulation)."""
    client = get_client()
    model = model or os.getenv("MISTRAL_MODEL", "mistral-large-latest")
    full_messages = [{"role": "system", "content": system}] + messages
    response = _with_retry(
        client.chat.complete,
        model=model,
        temperature=temperature,
        messages=full_messages,
    )
    return response.choices[0].message.content.strip()
