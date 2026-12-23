
import os
from dotenv import load_dotenv
from langchain_openrouter import ChatOpenRouter

load_dotenv()

def get_llm():
    api_key = os.getenv("OPENROUTER_API_KEY")
    model_name = os.getenv(
        "OPENROUTER_MODEL",
        "openrouter/free"
    )

    if not api_key:
        raise ValueError(
            "OPENROUTER_API_KEY is missing in .env"
        )

    return ChatOpenRouter(
        model=model_name,
        api_key=api_key,
        max_retries=2
    )
