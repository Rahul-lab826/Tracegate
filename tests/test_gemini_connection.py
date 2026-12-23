
import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")
model_name = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

if not api_key:
    raise ValueError(
        "GOOGLE_API_KEY missing. Check your .env file."
    )

llm = ChatGoogleGenerativeAI(
    model=model_name,
    google_api_key=api_key
)

try:
    response = llm.invoke(
        "Reply with exactly: NEXUS AI Gemini connection successful."
    )

    print("Gemini connection successful!")
    print("Model:", model_name)
    print("Response:", response.content)

except Exception as error:
    print("Gemini connection failed.")
    print("Error:", str(error))
