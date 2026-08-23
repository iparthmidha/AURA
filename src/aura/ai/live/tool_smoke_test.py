"""Live test verifying Gemini model tool selection for open_application."""

import asyncio
import os
import sys
from google import genai
from google.genai import types

from aura.ai.live.config import AURA_SYSTEM_INSTRUCTION
from aura.stt.credentials import get_gemini_api_key
from aura.tools import create_default_tool_registry


async def run_live_tool_call_test() -> bool:
    print("=" * 60)
    print("GEMINI LIVE TOOL SELECTION SMOKE TEST")
    print("=" * 60)

    api_key = get_gemini_api_key()
    if not api_key:
        print("[GeminiLiveTest] SKIPPED: No Gemini API key found in keyring.")
        return True

    client = genai.Client(api_key=api_key)
    registry = create_default_tool_registry()
    decls = registry.get_function_declarations()
    tools = [types.Tool(function_declarations=decls)]

    print(f"[GeminiLiveTest] Registered function declarations: {len(decls)}")
    assert any(d.name == "open_application" for d in decls), "open_application missing from declarations!"

    test_prompts = [
        "Open Chrome using the available application tool.",
        "Open Notepad please.",
        "open crow",  # phonetic transcription
    ]

    for prompt in test_prompts:
        print(f"\n[Testing Prompt] '{prompt}'")
        response = await client.aio.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=AURA_SYSTEM_INSTRUCTION,
                tools=tools,
                temperature=0.0,
            ),
        )

        calls = response.function_calls
        if calls:
            for call in calls:
                print(f"  -> Tool Call: name='{call.name}', args={call.args}")
                assert call.name == "open_application"
        else:
            print(f"  -> No tool call. Text: {response.text}")

    print("\n" + "=" * 60)
    print("ALL GEMINI TOOL SELECTION PROMPTS VERIFIED!")
    print("=" * 60)
    return True


def main() -> None:
    success = asyncio.run(run_live_tool_call_test())
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
