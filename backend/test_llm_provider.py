"""
Test script to verify LLM provider configuration.
Usage: python test_llm_provider.py [--provider gemini|openrouter|nvidia]
"""

import sys
import argparse
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from langchain_core.messages import HumanMessage
from src.services.llm_provider import get_llm, get_current_provider_info
from src.core.config import settings


def test_provider(override_provider=None):
    """Test the configured LLM provider."""

    # Override provider if specified
    if override_provider:
        original_provider = settings.LLM_PROVIDER
        settings.LLM_PROVIDER = override_provider
        print(f"Testing with provider: {override_provider}")
    else:
        print(f"Testing with configured provider: {settings.LLM_PROVIDER}")

    # Get provider info
    info = get_current_provider_info()
    print("\n" + "="*60)
    print("PROVIDER INFORMATION")
    print("="*60)
    for key, value in info.items():
        print(f"{key:20s}: {value}")

    if not info.get("api_key_set"):
        print("\n❌ ERROR: API key not set!")
        print(f"\nPlease set the API key in your .env file:")
        if info["provider"] == "gemini":
            print("  GOOGLE_API_KEY=your_key_here")
        elif info["provider"] == "openrouter":
            print("  OPENROUTER_API_KEY=your_key_here")
        elif info["provider"] == "nvidia":
            print("  NVIDIA_API_KEY=your_key_here")
            print("  Get your API key at: https://build.nvidia.com")
        return False

    print("\n" + "="*60)
    print("TESTING FAST MODEL")
    print("="*60)

    try:
        llm = get_llm(model_type="fast", temperature=0.7)
        print(f"✓ Created LLM instance: {llm.__class__.__name__}")

        print("\nSending test message: 'Say hello in one sentence'")
        response = llm.invoke([HumanMessage(content="Say hello in one sentence")])

        print(f"\n✅ SUCCESS! Response:")
        print(f"   {response.content}")

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        print("\nPossible issues:")
        print("1. API key is invalid or expired")
        print("2. Quota exceeded (check provider dashboard)")
        print("3. Network connectivity issues")
        print("4. Model name is incorrect")
        return False

    print("\n" + "="*60)
    print("TESTING PRO MODEL")
    print("="*60)

    try:
        llm = get_llm(model_type="pro", streaming=False)
        print(f"✓ Created LLM instance: {llm.__class__.__name__}")

        print("\nSending test message: 'Explain AI in 10 words'")
        response = llm.invoke([HumanMessage(content="Explain AI in 10 words")])

        print(f"\n✅ SUCCESS! Response:")
        print(f"   {response.content}")

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        return False

    print("\n" + "="*60)
    print("✅ ALL TESTS PASSED!")
    print("="*60)
    print("\nYour LLM provider is configured correctly!")
    print(f"Provider: {info['name']}")
    print(f"Fast Model: {info['fast_model']}")
    print(f"Pro Model: {info['pro_model']}")

    # Restore original provider
    if override_provider:
        settings.LLM_PROVIDER = original_provider

    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test LLM provider configuration")
    parser.add_argument(
        "--provider",
        choices=["gemini", "openrouter", "nvidia"],
        help="Override the provider for testing"
    )

    args = parser.parse_args()

    try:
        success = test_provider(args.provider)
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
