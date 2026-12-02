
import requests
import time


SYSTEM_PROMPT = """
You are participating in a rigorous Python datetime benchmark.

Answer the supplied technical question using Python datetime semantics.

Requirements:
1. Reason carefully about timezone transitions.
2. Do not assume nonexistent local times are automatically rejected.
3. Distinguish wall-clock arithmetic from elapsed UTC time.
4. Distinguish astimezone() from replace(tzinfo=...).
5. Return exactly one valid JSON object.
6. Do not include Markdown fences or text outside JSON.

Use the exact keys requested by the task's expected schema.
"""


class AuthenticationError(RuntimeError):
    pass


class ModelClient:

    def __init__(self, config):
        self.config = config
        self.session = requests.Session()

    def generate(self, model, prompt):

        url = (
            self.config.api_base_url
            + "/chat/completions"
        )

        headers = {
            "Authorization": (
                "Bearer " + self.config.api_key
            ),
            "Content-Type": "application/json"
        }

        payload = {
            "model": model,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "messages": [
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": (
                        prompt
                        + "\n\nReturn only a JSON object."
                    )
                }
            ]
        }

        last_error = None

        for attempt in range(3):

            try:
                response = self.session.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=(15, 120)
                )

                if response.status_code == 401:
                    raise AuthenticationError(
                        "Model API authentication failed (HTTP 401). "
                        "Check API_KEY and API_BASE_URL."
                    )

                response.raise_for_status()

                data = response.json()

                content = (
                    data["choices"][0]
                    ["message"]["content"]
                )

                if isinstance(content, list):
                    content = "".join(
                        part.get("text", "")
                        for part in content
                        if isinstance(part, dict)
                    )

                return {
                    "content": content,
                    "usage": data.get("usage", {}),
                    "model_returned": data.get(
                        "model", model
                    )
                }

            except (
                requests.RequestException,
                ValueError,
                KeyError,
                IndexError
            ) as exc:

                last_error = str(exc)

                if attempt < 2:
                    time.sleep(2 ** attempt)

        raise RuntimeError(
            f"Model request failed: {last_error}"
        )
