from typing import Protocol

import httpx

from backend.app.config import Settings


class LLMProvider(Protocol):
    def generate(
        self, system_prompt: str, user_prompt: str, temperature: float = 0.0
    ) -> str: ...


class LLMError(RuntimeError):
    """The configured chat provider did not return a usable answer."""


class OllamaLLMProvider:
    def __init__(
        self, settings: Settings | None = None, *, client: httpx.Client | None = None
    ) -> None:
        settings = settings or Settings()
        self.url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
        self.model = settings.ollama_chat_model
        self._client = client

    def generate(
        self, system_prompt: str, user_prompt: str, temperature: float = 0.0
    ) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
            "options": {"temperature": temperature},
        }
        try:
            if self._client is None:
                response = httpx.post(self.url, json=payload, timeout=120.0)
            else:
                response = self._client.post(self.url, json=payload, timeout=120.0)
            response.raise_for_status()
            answer = response.json()["message"]["content"]
        except httpx.TimeoutException as error:
            raise LLMError("Ollama chat request timed out") from error
        except httpx.HTTPStatusError as error:
            status = error.response.status_code
            hint = (
                " Check that the configured chat model is installed."
                if status == 404
                else ""
            )
            raise LLMError(f"Ollama chat returned HTTP {status}.{hint}") from error
        except httpx.RequestError as error:
            raise LLMError("Could not reach Ollama chat") from error
        except (ValueError, KeyError, TypeError) as error:
            raise LLMError("Ollama returned an invalid chat response") from error
        if not isinstance(answer, str) or not answer.strip():
            raise LLMError("Ollama returned an empty or invalid answer")
        return answer.strip()
