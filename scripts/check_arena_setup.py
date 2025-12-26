#!/usr/bin/env python3
"""
Check if Alpha Arena is properly configured
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import httpx

# Load .env file if it exists
env_file = Path(__file__).parent / ".env"
if env_file.exists():
    load_dotenv(dotenv_path=env_file)
    print(f"✓ Loaded environment from {env_file}\n")
else:
    print(f"ℹ No .env file found at {env_file}")
    print(f"  Copy .env.arena.example to .env and fill in your API keys\n")

def check_item(name, check_func, fix_hint=""):
    """Check a configuration item"""
    try:
        result = check_func()
        if result:
            print(f"✓ {name}")
            return True
        else:
            print(f"✗ {name}")
            if fix_hint:
                print(f"  → {fix_hint}")
            return False
    except Exception as e:
        print(f"✗ {name}: {e}")
        if fix_hint:
            print(f"  → {fix_hint}")
        return False


def test_qwen_api(api_key):
    """Test Qwen (Dashscope) API key"""
    # Try both regional endpoints
    endpoints = [
        ("International (Singapore)", "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions"),
        ("China (Beijing)", "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions")
    ]

    for region, url in endpoints:
        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "qwen-max",
                        "messages": [{"role": "user", "content": "test"}],
                        "max_tokens": 10
                    }
                )
                if response.status_code == 200:
                    print(f" ({region})")
                    return True
        except Exception:
            continue

    # If both failed
    print("\n    Error: Invalid API key for both regions")
    print(f"    Get a valid key at: https://dashscope.aliyun.com/")
    return False


def test_deepseek_api(api_key):
    """Test DeepSeek API key"""
    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.post(
                "https://api.deepseek.com/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "deepseek-chat",
                    "messages": [
                        {"role": "system", "content": "You are a helpful assistant"},
                        {"role": "user", "content": "Hello"}
                    ],
                    "max_tokens": 10
                }
            )
            if response.status_code == 200:
                return True
            elif response.status_code == 401:
                print("\n    Error: Invalid API key")
                print(f"    Get a valid key at: https://platform.deepseek.com/")
                return False
            elif response.status_code == 402:
                print("\n    Error: Payment Required (402)")
                print(f"    Please add credits to your DeepSeek account at: https://platform.deepseek.com/")
                return False
            else:
                print(f"\n    Error: HTTP {response.status_code}")
                print(f"    Response: {response.text[:200]}")
                return False
    except Exception as e:
        print(f"\n    Error: {e}")
        return False


def test_grok_api(api_key):
    """Test Grok (xAI) API key"""
    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.post(
                "https://api.x.ai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "grok-beta",
                    "messages": [{"role": "user", "content": "test"}],
                    "max_tokens": 10,
                    "stream": False
                }
            )
            if response.status_code == 200:
                return True
            elif response.status_code == 401:
                print("\n    Error: Invalid API key")
                print(f"    Get a valid key at: https://x.ai/api")
                return False
            else:
                print(f"\n    Error: HTTP {response.status_code}")
                return False
    except Exception as e:
        print(f"\n    Error: {e}")
        return False

def main():
    print("\n" + "="*60)
    print("  🔍 Alpha Arena Setup Checker")
    print("="*60 + "\n")

    all_good = True

    # Check Python version
    print("Python Environment:")
    all_good &= check_item(
        "Python 3.8+",
        lambda: sys.version_info >= (3, 8),
        "Please upgrade to Python 3.8 or higher"
    )

    # Check dependencies
    print("\nDependencies:")
    deps = ['ccxt', 'fastapi', 'uvicorn', 'httpx', 'numpy', 'websockets']
    for dep in deps:
        all_good &= check_item(
            f"{dep} installed",
            lambda d=dep: __import__(d),
            f"Install with: pip install {dep}"
        )

    # Check API keys (only for enabled agents)
    print("\nAgent Configuration:")
    agents_config = [
        ('QWEN', 'DASHSCOPE_API_KEY', 'Qwen3 Max'),
        ('DEEPSEEK', 'DEEPSEEK_API_KEY', 'DeepSeek V3.1'),
        ('GROK', 'XAI_API_KEY', 'Grok 4')
    ]

    enabled_count = 0
    for agent_name, api_key, model_name in agents_config:
        enable_var = f"ENABLE_{agent_name}_AGENT"
        is_enabled = os.getenv(enable_var, "false").lower() in ("true", "1", "yes", "on")

        if is_enabled:
            enabled_count += 1
            # Check API key for enabled agent
            has_key = bool(os.getenv(api_key))
            status = "✓" if has_key else "✗"
            print(f"{status} {model_name}: ENABLED", end="")
            if has_key:
                print(" (API key set)")
            else:
                print(f" (MISSING {api_key})")
                all_good = False
        else:
            print(f"⊘ {model_name}: DISABLED")

    if enabled_count == 0:
        print("\n✗ No agents enabled! Enable at least one agent in .env:")
        print("  ENABLE_QWEN_AGENT=true")
        print("  ENABLE_DEEPSEEK_AGENT=true")
        all_good = False

    # Test API keys for enabled agents
    if enabled_count > 0:
        print("\nAPI Key Validation (testing connections):")
        api_test_funcs = {
            'QWEN': ('DASHSCOPE_API_KEY', test_qwen_api, 'Qwen3 Max'),
            'DEEPSEEK': ('DEEPSEEK_API_KEY', test_deepseek_api, 'DeepSeek V3.1'),
            'GROK': ('XAI_API_KEY', test_grok_api, 'Grok 4')
        }

        for agent_name, (api_key_var, test_func, model_name) in api_test_funcs.items():
            enable_var = f"ENABLE_{agent_name}_AGENT"
            is_enabled = os.getenv(enable_var, "false").lower() in ("true", "1", "yes", "on")

            if is_enabled:
                api_key = os.getenv(api_key_var)
                if api_key and api_key != f"your_{api_key_var.lower()}_here":
                    print(f"  Testing {model_name} API...", end=" ", flush=True)
                    if test_func(api_key):
                        print("✓ Working")
                    else:
                        print("✗ Failed")
                        print(f"    Check your {api_key_var} in .env")
                        all_good = False
                else:
                    print(f"  ⊘ {model_name}: Skipped (placeholder key)")

    # Check directories
    print("\nDirectories:")
    dirs = ['logs', 'data', 'src/alpha_arena']
    for dir_path in dirs:
        all_good &= check_item(
            f"{dir_path}/",
            lambda d=dir_path: Path(d).exists(),
            f"Create with: mkdir -p {dir_path}"
        )

    # Check main files
    print("\nCore Files:")
    files = [
        'start_alpha_arena.py',
        'start_arena_dashboard.py',
        'src/alpha_arena/core/orchestrator.py',
        'src/alpha_arena/dashboard/arena_app.py'
    ]
    for file_path in files:
        all_good &= check_item(
            file_path,
            lambda f=file_path: Path(f).exists(),
            "File is missing - please check installation"
        )

    # Summary
    print("\n" + "="*60)
    if all_good:
        print("✅ All checks passed! You're ready to run Alpha Arena")
        print("\nNext steps:")
        print("  1. Terminal 1: python start_alpha_arena.py")
        print("  2. Terminal 2: python start_arena_dashboard.py")
        print("  3. Browser: http://localhost:8001")
    else:
        print("❌ Some checks failed. Please fix the issues above.")
        print("\nSee ALPHA_ARENA_README.md for detailed setup instructions")
    print("="*60 + "\n")

    return 0 if all_good else 1

if __name__ == "__main__":
    sys.exit(main())
