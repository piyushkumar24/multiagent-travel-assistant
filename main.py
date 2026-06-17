"""
main.py — CLI entry point for the Multi-Agent Travel Assistant.
Run this to test the workflow from the command line without the Streamlit UI.

Usage:
    python main.py
    python main.py --query "Plan a 5-day trip to Goa under ₹40,000"
"""

from __future__ import annotations

import argparse
import sys

from utils.config import config, Config
from utils.logger import get_logger

logger = get_logger("main")


def run_interactive() -> None:
    """Run an interactive CLI session."""
    # Import after env setup
    from graph.workflow import TravelAssistant

    assistant = TravelAssistant()
    print("\n" + "=" * 70)
    print("  ✈️  Multi-Agent Travel Assistant  |  Powered by Gemini 2.5 Flash")
    print("=" * 70)
    print("Type your travel query, 'reset' to clear memory, or 'quit' to exit.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye! ✈️")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            print("Goodbye! ✈️")
            break
        if user_input.lower() == "reset":
            assistant.reset()
            print("Memory cleared.\n")
            continue
        if user_input.lower() == "memory":
            summary = assistant.get_memory_summary()
            print(f"Memory: {summary}\n")
            continue

        print("\n🤖 Processing...\n")
        result = assistant.chat(user_input)
        print(result["response"])
        print(f"\n[Agents used: {', '.join(result['routing'])}]")
        print("-" * 70 + "\n")


def run_single_query(query: str) -> None:
    """Run a single query and print the result."""
    from graph.workflow import TravelAssistant

    assistant = TravelAssistant()
    print(f"\nQuery: {query}\n{'─' * 70}")
    result = assistant.chat(query)
    print(result["response"])
    print(f"\n[Agents used: {', '.join(result['routing'])}]")


def main() -> None:
    config.setup_langsmith()
    Config.validate()

    parser = argparse.ArgumentParser(description="Multi-Agent Travel Assistant")
    parser.add_argument("--query", "-q", type=str, help="Single query to process")
    args = parser.parse_args()

    if args.query:
        run_single_query(args.query)
    else:
        run_interactive()


if __name__ == "__main__":
    main()
