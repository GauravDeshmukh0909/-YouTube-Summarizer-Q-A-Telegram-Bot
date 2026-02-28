import requests
import logging
from config import OLLAMA_BASE_URL, OLLAMA_MODEL

logger = logging.getLogger(__name__)


def ask_ollama(prompt: str, system_prompt: str = "") -> str:
    """
    Send a prompt to the local Ollama instance.
    Returns the response text.
    Raises RuntimeError with error code on failure.
    """
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "num_ctx": 4096,
                },
            },
            timeout=180,  # 3 min — local models can be slow
        )
        response.raise_for_status()
        data = response.json()
        text = data.get("message", {}).get("content", "").strip()
        logger.info(f"[ollama] Response length: {len(text)}")
        return text

    except requests.exceptions.ConnectionError:
        logger.error("[ollama] Connection refused — is Ollama running?")
        raise RuntimeError("OLLAMA_NOT_RUNNING")

    except requests.exceptions.Timeout:
        logger.error("[ollama] Request timed out")
        raise RuntimeError("OLLAMA_TIMEOUT")

    except Exception as e:
        logger.error(f"[ollama] Unexpected error: {e}")
        raise RuntimeError("OLLAMA_ERROR")
