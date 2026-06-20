import os
from pathlib import Path
import sys

# Import tomllib (Python 3.11+)
try:
    import tomllib
except ImportError:
    # Fallback for Python < 3.11 (if any, though python >= 3.11 is specified)
    try:
        import tomli as tomllib
    except ImportError:
        tomllib = None

def get_config_file_path() -> Path:
    """Returns the path to the user's config file."""
    home = Path.home()
    return home / ".config" / "idea_parker" / "config.toml"

def load_config() -> dict:
    """Loads and parses the config file, merging it with defaults."""
    defaults = {
        "root_dir": "./data/ideas",
        "summarizer_provider": "local",
        "model_name": "gemini-2.5-flash",
        "auto_summarize_on_park": True,
    }

    config_path = get_config_file_path()
    if config_path.exists() and tomllib is not None:
        try:
            with open(config_path, "rb") as f:
                user_cfg = tomllib.load(f)
                defaults.update(user_cfg)
        except Exception as e:
            # Fallback gracefully if config file is corrupted
            print(f"Warning: Failed to load config at {config_path}: {e}", file=sys.stderr)

    return defaults

def get_root_dir() -> Path:
    """Resolves the root directory for ideas storage.
    
    Priority:
    1. Environment variable `IDEA_PARKER_ROOT`
    2. Config file key `root_dir`
    3. Default value `./data/ideas`
    """
    env_root = os.environ.get("IDEA_PARKER_ROOT")
    if env_root:
        return Path(env_root).resolve()
    
    cfg = load_config()
    return Path(cfg["root_dir"]).resolve()

def get_summarizer_provider() -> str:
    """Gets the summarizer provider name.
    
    Priority:
    1. Environment variable `IDEA_PARKER_PROVIDER`
    2. Config file key `summarizer_provider`
    3. Default value `local`
    """
    env_provider = os.environ.get("IDEA_PARKER_PROVIDER")
    if env_provider:
        return env_provider.lower()
    
    cfg = load_config()
    return cfg.get("summarizer_provider", "local").lower()

def get_model_name() -> str:
    """Gets the model name.
    
    Priority:
    1. Environment variable `IDEA_PARKER_MODEL`
    2. Config file key `model_name`
    3. Default value `gemini-2.5-flash`
    """
    env_model = os.environ.get("IDEA_PARKER_MODEL")
    if env_model:
        return env_model
    
    cfg = load_config()
    return cfg.get("model_name", "gemini-2.5-flash")

def is_auto_summarize_enabled() -> bool:
    """Checks if auto-summarize on park/update is enabled."""
    cfg = load_config()
    return bool(cfg.get("auto_summarize_on_park", True))
