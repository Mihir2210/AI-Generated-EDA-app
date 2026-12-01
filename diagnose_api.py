from config import XAI_API_KEY, XAI_BASE_URL, XAI_TEXT_MODEL
from openai import OpenAI

print("API key detected:", bool(XAI_API_KEY))
print("Configured model:", XAI_TEXT_MODEL)

client = OpenAI(
    api_key=XAI_API_KEY,
    base_url=XAI_BASE_URL
)

try:
    response = client.chat.completions.create(
        model="latest",
        messages=[
            {
                "role": "user",
                "content": "Reply with just the word TEST."
            }
        ]
    )

    print("\nSUCCESS!")
    print(response.choices[0].message.content)

except Exception as e:
    print("\nAPI REQUEST FAILED")
    print("Error type:", type(e).__name__)
    print("Status code:", getattr(e, "status_code", None))
    print("Error details:", getattr(e, "body", None))
    print("Full error:", str(e))