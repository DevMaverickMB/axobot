"""Quick test script to verify Gemini API key works"""

import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage

# Load .env file
load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    print("ERROR: GOOGLE_API_KEY not found in .env file")
    exit(1)

print(f"Testing API key: {api_key[:10]}...{api_key[-4:]}")

try:
    # Test with gemini-2.0-flash
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.0-flash",
        google_api_key=api_key,
        temperature=0.7,
    )

    print("Sending test message to Gemini...")
    response = llm.invoke([HumanMessage(content="Say hello in one word")])

    print(f"\n✓ SUCCESS! Response: {response.content}")
    print("\nYour API key is working correctly!")

except Exception as e:
    print(f"\n✗ ERROR: {e}")
    print("\nPossible issues:")
    print("1. API key is invalid or not activated")
    print("2. Quota exceeded - check https://aistudio.google.com/app/prompts/usage")
    print("3. Try creating a new API key at https://aistudio.google.com/app/apikey")
