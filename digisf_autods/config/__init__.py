"""Configuration module for DIGISF-AutoDS."""

import os
from typing import Any, Dict

import yaml


def load_settings(config_path: str = None) -> Dict[str, Any]:
    """
    Load configuration settings from settings.yaml.

    Args:
        config_path: Path to config file (defaults to settings.yaml in config dir)

    Returns:
        Dictionary containing configuration settings
    """
    if config_path is None:
        # Get the directory where this file is located
        config_dir = os.path.dirname(os.path.abspath(__file__))
        config_path = os.path.join(config_dir, "settings.yaml")

    settings = {}

    try:
        with open(config_path, 'r') as f:
            settings = yaml.safe_load(f) or {}
    except FileNotFoundError:
        print(f"Warning: Config file not found at {config_path}")
    except Exception as e:
        print(f"Warning: Error loading config: {e}")

    # Allow environment variables to override config
    settings['_config_path'] = config_path

    return settings


def get_env_var(key: str, default: str = None) -> str:
    """
    Get environment variable with optional default.

    Args:
        key: Environment variable name
        default: Default value if not found

    Returns:
        Environment variable value or default
    """
    return os.getenv(key, default)
