import json
import os
import socket
import time
import urllib.error
import urllib.request
from pathlib import Path


def load_env_file(path=Path(".env")):
    path = Path(path)
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


def extract_json_object(text):
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char != "{":
            continue
        try:
            value, _ = decoder.raw_decode(text[index:])
            return value
        except json.JSONDecodeError:
            continue
    raise ValueError("Model response does not contain a valid JSON object")


class OpenAICompatibleClient:
    def __init__(self, base_url, api_key, model, timeout=120, max_retries=4, backoff=2.0):
        if not api_key:
            raise ValueError("NYXOS_API_KEY is empty; copy .env.example to .env and fill it")
        if not model:
            raise ValueError("Set a model in config.json or SCIAUDIT_MODEL")
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff = backoff

    @classmethod
    def from_env(cls, config, model=None):
        load_env_file()
        return cls(
            base_url=os.environ.get("NYXOS_BASE_URL", "https://api.nyxos.shop/v1"),
            api_key=os.environ.get("NYXOS_API_KEY", ""),
            model=model or os.environ.get("SCIAUDIT_MODEL", "") or config.get("model", ""),
            timeout=config.get("timeout_seconds", 120),
            max_retries=config.get("max_retries", 4),
            backoff=config.get("retry_backoff_seconds", 2.0),
        )

    def complete(self, system_prompt, user_prompt, temperature=0.0, max_tokens=1200):
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "max_tokens": max_tokens,
        }
        if temperature is not None:
            payload["temperature"] = temperature
        body = json.dumps(payload).encode("utf-8")
        started = time.monotonic()
        last_error = None
        for attempt in range(1, self.max_retries + 1):
            request = urllib.request.Request(
                f"{self.base_url}/chat/completions",
                data=body,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    raw = json.loads(response.read().decode("utf-8"))
                content = raw["choices"][0]["message"]["content"]
                if isinstance(content, list):
                    content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
                if not isinstance(content, str) or not content.strip():
                    raise ValueError("Model returned empty content")
                return {
                    "content": content,
                    "model": raw.get("model", self.model),
                    "requested_model": self.model,
                    "usage": raw.get("usage", {}),
                    "attempts": attempt,
                    "latency_seconds": time.monotonic() - started,
                    "raw_response": raw,
                }
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")[:2000]
                last_error = RuntimeError(f"HTTP {exc.code}: {detail}")
                if exc.code not in {408, 409, 429, 500, 502, 503, 504}:
                    break
            except (urllib.error.URLError, socket.timeout, TimeoutError, json.JSONDecodeError, ValueError) as exc:
                last_error = exc
            if attempt < self.max_retries:
                time.sleep(self.backoff * (2 ** (attempt - 1)))
        raise RuntimeError(f"LLM request failed after {attempt} attempt(s): {last_error}") from last_error
