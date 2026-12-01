from config import GEMINI_API_KEY, GEMINI_BASE_URL, GEMINI_TEXT_MODEL
import requests

print("API key detected:", bool(GEMINI_API_KEY))
print("Configured model:", GEMINI_TEXT_MODEL)

if not GEMINI_API_KEY:
    print(
        "\nNo valid API key found. Create one at https://aistudio.google.com/apikey "
        "and paste only the key (starts with 'AIza' or 'AQ.') into .env or "
        ".streamlit/secrets.toml, then run this script again."
    )
    raise SystemExit(1)

url = f"{GEMINI_BASE_URL.rstrip('/')}/models/{GEMINI_TEXT_MODEL}:generateContent"
payload = {
    "contents": [{"role": "user", "parts": [{"text": "Reply with just the word TEST."}]}],
    "generationConfig": {"temperature": 0.0},
}

try:
    response = requests.post(
        url,
        headers={"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"},
        json=payload,
        timeout=60,
    )

    if response.status_code >= 400:
        print("\nAPI REQUEST FAILED")
        print("Status code:", response.status_code)
        print("Response body:", response.text)
        if "api key" in response.text.lower():
            print(
                "\nHINT: Google rejected this key. Create a new key at "
                "https://aistudio.google.com/apikey and paste only the key "
                "(starts with 'AIza' or 'AQ.') into .streamlit/secrets.toml or .env."
            )
        raise SystemExit(1)

    data = response.json()
    candidate = (data.get("candidates") or [{}])[0]
    parts = (candidate.get("content") or {}).get("parts") or []
    text = "".join(part.get("text", "") for part in parts if part.get("text"))

    print("\nSUCCESS! The configured model is working.")
    print(text.strip() or "(empty response)")

except requests.RequestException as exc:
    print("\nNETWORK ERROR")
    print(type(exc).__name__, exc)
    raise SystemExit(1)
