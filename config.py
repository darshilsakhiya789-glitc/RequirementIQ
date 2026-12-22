"""Model settings stay on the server, not in the browser."""
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv(Path(__file__).with_name(".env"))


def get_models():
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    second_key = os.getenv("GEMINI_API_KEY_2", "").strip()
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    second_model_name = os.getenv("GEMINI_FALLBACK_MODEL", "").strip()

    if not api_key:
        raise ValueError("Set GEMINI_API_KEY in the .env file before generating.")

    model = ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=api_key,
        temperature=0.2,
        max_retries=1,
        timeout=60,
    )

    fallback = None
    if second_key or second_model_name:
        fallback = ChatGoogleGenerativeAI(
            model=second_model_name or model_name,
            google_api_key=second_key or api_key,
            temperature=0.2,
            max_retries=1,
            timeout=60,
        )

    return model, fallback


def concurrency_limit():
    try:
        return max(1, min(4, int(os.getenv("MAX_CONCURRENCY", "2"))))
    except ValueError:
        return 2
