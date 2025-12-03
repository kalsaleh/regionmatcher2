#!/usr/bin/env python3
"""
Quick test script to verify OpenAI integration
"""
import asyncio
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
ROOT_DIR = Path(__file__).parent.parent
load_dotenv(ROOT_DIR / '.env')

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from llm_helper import call_llm

async def test_openai():
    """Test OpenAI API call"""
    print("🧪 Testing OpenAI Integration...\n")

    test_company = {
        "name": "Stripe",
        "url": "https://stripe.com"
    }

    prompt = f"""Analyze this company and determine its headquarters region.

Company: {test_company['name']}
Website: {test_company['url']}

Determine if the company is:
- EMEA (Europe, Middle East, Africa)
- AMER (Americas)
- APAC (Asia Pacific)

Respond with just the region and a brief reason (1 sentence)."""

    try:
        print(f"📤 Sending request to OpenAI (GPT-4o)...")
        print(f"   Company: {test_company['name']}")
        print(f"   URL: {test_company['url']}\n")

        response = await call_llm(
            provider="openai",
            model="gpt-4o",
            prompt=prompt,
            system_message="You are a business analyst specializing in company analysis."
        )

        print("✅ SUCCESS! OpenAI responded:\n")
        print("-" * 60)
        print(response)
        print("-" * 60)
        print("\n🎉 OpenAI integration is working correctly!")

        return True

    except Exception as e:
        print(f"❌ ERROR: {str(e)}\n")

        if "OPENAI_API_KEY" in str(e):
            print("💡 Make sure you added your OpenAI API key to the .env file:")
            print("   OPENAI_API_KEY=sk-proj-your-key-here")
        elif "authenticate" in str(e).lower() or "401" in str(e):
            print("💡 Your API key might be invalid. Check:")
            print("   1. The key is correct (no extra spaces)")
            print("   2. The key is active at https://platform.openai.com/api-keys")
        elif "quota" in str(e).lower() or "insufficient" in str(e).lower():
            print("💡 You may need to add billing info at:")
            print("   https://platform.openai.com/account/billing")

        return False

if __name__ == "__main__":
    asyncio.run(test_openai())
