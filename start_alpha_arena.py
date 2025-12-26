#!/usr/bin/env python3
"""
Alpha Arena - AI Trading Competition Launcher

This script starts the Alpha Arena competition where AI trading agents
compete in real-time using live cryptocurrency market data.
"""

import sys
import asyncio
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.alpha_arena.core.orchestrator import AlphaArenaOrchestrator


def is_agent_enabled(agent_name: str) -> bool:
    """Check if an agent is enabled via environment variable"""
    env_var = f"ENABLE_{agent_name.upper()}_AGENT"
    value = os.getenv(env_var, "false").lower()
    return value in ("true", "1", "yes", "on")


def check_environment():
    """Check if required environment variables are set for enabled agents"""
    # Define all possible agents
    agents_config = [
        ("QWEN", "DASHSCOPE_API_KEY", "Qwen3 Max (Alibaba Cloud)"),
        ("DEEPSEEK", "DEEPSEEK_API_KEY", "DeepSeek Chat V3.1"),
        ("GROK", "XAI_API_KEY", "Grok 4 (xAI)")
    ]

    enabled_agents = []
    missing = []

    # Check each agent
    for agent_name, api_key_var, display_name in agents_config:
        if is_agent_enabled(agent_name):
            enabled_agents.append(display_name)
            if not os.getenv(api_key_var):
                missing.append(f"  - {api_key_var} (for {display_name})")

    # Report status
    if not enabled_agents:
        print("\n❌ ERROR: No agents enabled!\n")
        print("Please enable at least one agent in your .env file:")
        print("  ENABLE_QWEN_AGENT=true")
        print("  ENABLE_DEEPSEEK_AGENT=true")
        print("  ENABLE_GROK_AGENT=true")
        print()
        sys.exit(1)

    print(f"✓ Enabled agents: {', '.join(enabled_agents)}")

    if missing:
        print("\n❌ ERROR: Missing API keys for enabled agents!\n")
        print("Please set the following environment variables in .env:\n")
        print('\n'.join(missing))
        print("\nOr disable the agents:")
        for agent_name, _, display_name in agents_config:
            if is_agent_enabled(agent_name) and any(display_name in m for m in missing):
                print(f"  ENABLE_{agent_name}_AGENT=false")
        print()
        sys.exit(1)

    print("✓ All required API keys found\n")


async def main():
    """Main entry point"""
    print("\n" + "="*70)
    print(" "*20 + "🏆 ALPHA ARENA 🏆")
    print(" "*15 + "AI Trading Competition")
    print("="*70 + "\n")

    # Check environment
    check_environment()

    # Create orchestrator
    orchestrator = AlphaArenaOrchestrator()

    # Register AI agents
    orchestrator.register_agents()

    # Start competition
    print("\n🚀 Starting competition...")
    print("📊 Dashboard: http://localhost:8001")
    print("⏱️  Trading cycles: Every 5 minutes")
    print("\nPress Ctrl+C to stop\n")

    try:
        await orchestrator.start_competition()
    except KeyboardInterrupt:
        print("\n\n⚠️  Stopping Alpha Arena...")
        orchestrator.stop()
        print("✓ Competition stopped\n")


if __name__ == "__main__":
    # Ensure logs directory exists
    Path("logs").mkdir(exist_ok=True)

    # Run the competition
    asyncio.run(main())
