import os
from crewai import LLM
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parent.parent / '.env')

def get_default_llm() -> LLM:
    model = os.getenv("LLM_DEFAULT", "gemini/gemini-2.5-flash")
    if model.startswith("gemini"):
        return LLM(model=model, api_key=os.getenv("GEMINI_API_KEY"))
    elif model.startswith("claude") or model.startswith("anthropic"):
        return LLM(model=model, api_key=os.getenv("ANTHROPIC_API_KEY"))
    else:
        return LLM(model=model)

def get_production_llm() -> LLM:
    model = os.getenv("LLM_PRODUCTION", "claude-sonnet-4-5")
    if model.startswith("gemini"):
        return LLM(model=model, api_key=os.getenv("GEMINI_API_KEY"))
    elif model.startswith("claude") or model.startswith("anthropic"):
        return LLM(model=model, api_key=os.getenv("ANTHROPIC_API_KEY"))
    else:
        return LLM(model=model)
