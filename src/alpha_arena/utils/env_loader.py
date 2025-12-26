"""Environment variable loader for Alpha Arena"""

import os
from pathlib import Path
from dotenv import load_dotenv


def load_env_file():
    """
    Load environment variables from .env file.

    Searches for .env file in the project root directory.
    Falls back to environment variables if .env file is not found.
    """
    # Find project root (where .env should be located)
    current_dir = Path(__file__).resolve()
    project_root = current_dir.parent.parent.parent.parent

    env_file = project_root / ".env"

    if env_file.exists():
        load_dotenv(dotenv_path=env_file, override=True)
        return True
    else:
        # .env file not found, will use system environment variables
        return False


def get_api_keys():
    """
    Get all required API keys for Alpha Arena agents.

    Returns:
        dict: Dictionary containing API keys for all agents

    Raises:
        ValueError: If any required API key is missing
    """
    load_env_file()

    api_keys = {
        'DASHSCOPE_API_KEY': os.getenv('DASHSCOPE_API_KEY'),
        'DEEPSEEK_API_KEY': os.getenv('DEEPSEEK_API_KEY'),
        'XAI_API_KEY': os.getenv('XAI_API_KEY')
    }

    missing_keys = [key for key, value in api_keys.items() if not value]

    if missing_keys:
        raise ValueError(
            f"Missing required API keys: {', '.join(missing_keys)}\n\n"
            f"Please set these in your .env file or as environment variables.\n"
            f"Copy .env.arena.example to .env and fill in your API keys.\n\n"
            f"Get your API keys from:\n"
            f"  - DASHSCOPE_API_KEY: https://dashscope.aliyun.com/\n"
            f"  - DEEPSEEK_API_KEY: https://platform.deepseek.com/\n"
            f"  - XAI_API_KEY: https://x.ai/api"
        )

    return api_keys


# Load environment variables when module is imported
load_env_file()
