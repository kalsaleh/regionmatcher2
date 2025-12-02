"""
LLM Helper - Direct API calls to replace emergentintegrations
"""
import os
import anthropic
import google.generativeai as genai
from openai import OpenAI
from typing import Optional

# Configure API keys
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')
if GOOGLE_API_KEY:
    genai.configure(api_key=GOOGLE_API_KEY)

ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')


async def call_llm(provider: str, model: str, prompt: str, system_message: Optional[str] = None) -> str:
    """
    Call LLM API directly

    Args:
        provider: 'anthropic', 'gemini', or 'openai'
        model: Model name
        prompt: User prompt
        system_message: Optional system message

    Returns:
        LLM response text
    """

    if provider == "anthropic":
        if not ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY not set in environment")

        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

        messages = [{"role": "user", "content": prompt}]

        response = client.messages.create(
            model=model,
            max_tokens=2048,
            system=system_message or "You are a helpful AI assistant.",
            messages=messages
        )

        return response.content[0].text

    elif provider == "gemini":
        if not GOOGLE_API_KEY:
            raise ValueError("GOOGLE_API_KEY not set in environment")

        model_obj = genai.GenerativeModel(
            model_name=model,
            system_instruction=system_message or "You are a helpful AI assistant."
        )

        response = model_obj.generate_content(prompt)
        return response.text

    elif provider == "openai":
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY not set in environment")

        client = OpenAI(api_key=OPENAI_API_KEY)

        messages = []
        if system_message:
            messages.append({"role": "system", "content": system_message})
        messages.append({"role": "user", "content": prompt})

        response = client.chat.completions.create(
            model=model,
            messages=messages,
            max_tokens=2048,
            temperature=0.7
        )

        return response.choices[0].message.content

    else:
        raise ValueError(f"Unknown provider: {provider}")
