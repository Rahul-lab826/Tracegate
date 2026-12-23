
from backend.services.llm_client import get_llm

try:
    llm = get_llm()

    print("Connecting to OpenRouter...")

    response = llm.invoke(
        "Explain what a pipeline failure is in exactly two sentences."
    )

    print("\nNEXUS AI OpenRouter client working!")
    print("Response:", response.content)

except Exception as error:
    print("\nOpenRouter request failed.")
    print("Error:", str(error))
