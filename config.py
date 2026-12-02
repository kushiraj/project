
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    api_key: str
    api_base_url: str
    models: list[str]
    temperature: float
    max_tokens: int
    runs_per_task: int

    @classmethod
    def load(cls):
        api_key = os.getenv("API_KEY", "").strip()

        if not api_key:
            raise ValueError(
                "API_KEY is missing. Configure it in your .env file."
            )

        models = [
            model.strip()
            for model in os.getenv(
                "MODELS", "gpt-4.1-mini"
            ).split(",")
            if model.strip()
        ]

        if not models:
            raise ValueError("At least one model is required.")

        temperature = float(
            os.getenv("TEMPERATURE", "0")
        )
        max_tokens = int(
            os.getenv("MAX_TOKENS", "700")
        )
        runs = int(
            os.getenv("RUNS_PER_TASK", "1")
        )

        if not 0 <= temperature <= 2:
            raise ValueError("Invalid temperature.")

        if max_tokens < 100 or runs < 1:
            raise ValueError("Invalid evaluation settings.")

        return cls(
            api_key=api_key,
            api_base_url=os.getenv(
                "API_BASE_URL",
                "https://api.openai.com/v1"
            ).rstrip("/"),
            models=models,
            temperature=temperature,
            max_tokens=max_tokens,
            runs_per_task=runs
        )
