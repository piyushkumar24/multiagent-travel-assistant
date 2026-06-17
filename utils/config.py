# -*- coding: utf-8 -*-
"""
Central configuration loader.
Reads all environment variables and exposes them as typed constants.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # --- Google Gemini ---
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # --- LangSmith ---
    LANGCHAIN_TRACING_V2: str = os.getenv("LANGCHAIN_TRACING_V2", "true")
    LANGCHAIN_API_KEY: str = os.getenv("LANGCHAIN_API_KEY", "")
    LANGCHAIN_PROJECT: str = os.getenv("LANGCHAIN_PROJECT", "multi-agent-travel-assistant")
    LANGCHAIN_ENDPOINT: str = os.getenv("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com")

    # --- Weather API (OpenWeatherMap) ---
    OPENWEATHER_API_KEY: str = os.getenv("OPENWEATHER_API_KEY", "")

    # --- Hotel API (RapidAPI) ---
    RAPIDAPI_KEY: str = os.getenv("RAPIDAPI_KEY", "")

    # --- Flight API (Amadeus) ---
    AMADEUS_CLIENT_ID: str = os.getenv("AMADEUS_CLIENT_ID", "")
    AMADEUS_CLIENT_SECRET: str = os.getenv("AMADEUS_CLIENT_SECRET", "")

    # --- App Settings ---
    APP_TITLE: str = "Multi-Agent Travel Assistant"
    APP_VERSION: str = "1.0.0"
    MAX_MEMORY_MESSAGES: int = 20
    TEMPERATURE: float = float(os.getenv("TEMPERATURE", "0.7"))

    @classmethod
    def validate(cls) -> None:
        missing = []
        if not cls.GOOGLE_API_KEY:
            missing.append("GOOGLE_API_KEY")
        if not cls.OPENWEATHER_API_KEY:
            missing.append("OPENWEATHER_API_KEY")
        if not cls.RAPIDAPI_KEY:
            missing.append("RAPIDAPI_KEY")
        if not cls.AMADEUS_CLIENT_ID:
            missing.append("AMADEUS_CLIENT_ID")
        if not cls.AMADEUS_CLIENT_SECRET:
            missing.append("AMADEUS_CLIENT_SECRET")
        if not cls.LANGCHAIN_API_KEY:
            missing.append("LANGCHAIN_API_KEY (optional — LangSmith tracing)")
        if missing:
            import warnings
            warnings.warn(f"Missing env vars: {', '.join(missing)}", stacklevel=2)

    @classmethod
    def setup_langsmith(cls) -> None:
        os.environ["LANGCHAIN_TRACING_V2"] = cls.LANGCHAIN_TRACING_V2
        os.environ["LANGCHAIN_API_KEY"] = cls.LANGCHAIN_API_KEY
        os.environ["LANGCHAIN_PROJECT"] = cls.LANGCHAIN_PROJECT
        os.environ["LANGCHAIN_ENDPOINT"] = cls.LANGCHAIN_ENDPOINT


config = Config()
