"""
Quick standalone test — confirms your ANTHROPIC_API_KEY works
before wiring Claude into the actual backend.

Run with: python test_claude.py
"""

import os
from dotenv import load_dotenv
import anthropic

load_dotenv()

api_key = os.getenv("ANTHROPIC_API_KEY")

if not api_key or api_key == "your-api-key-here":
    print("ERROR: Set ANTHROPIC_API_KEY in your .env file first.")
    raise SystemExit(1)

client = anthropic.Anthropic(api_key=api_key)

response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=200,
    messages=[
        {"role": "user", "content": "Say hello as Jarvis, a friendly personal AI assistant, in one short sentence."}
    ],
)

print("Claude responded:")
print(response.content[0].text)
