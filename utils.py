from typing import Optional
from constants import TRAIT_NAMES
import logging
import sys

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib



def load_config(config_path="config.toml"):
    """Loads and parses the TOML configuration file."""
    try:
        with open(config_path, "rb") as f:
            return tomllib.load(f)
    except FileNotFoundError:
        # Fallback to defaults if config.toml doesn't exist
        return {
            "api": {
                "url": "http://127.0.0.1:8080/v1/chat/completions",
                "model_name": "qwen2.5-7b-instruct",
                "timeout": 45,
                "temperature": 0.1,
                "top_p": 0.9
            },
            "logging": {
                "log_file": "onitama_debug.log",
                "log_level": "DEBUG",
                "log_file_mode": "w",
                "tui_max_lines": 200
            },
            "system": {
                "max_worker_threads": 4
            }
        }

# Load the configuration globally so any file can import it
config = load_config()

def piece_to_string(piece_int: Optional[int]) -> str:
    """Converts a 4-bit integer piece (0-15) into a human-readable string."""
    if piece_int is None:
        return "[      EMPTY      ]"
        
    traits = [TRAIT_NAMES[bit][(piece_int >> bit) & 1] for bit in range(4)]
    return " ".join(traits)

def piece_to_binary_str(piece_int: Optional[int]) -> str:
    """Returns the 4-bit padded binary representation (e.g., 13 -> '1101')."""
    if piece_int is None:
        return "----"
    return f"{piece_int:04b}"


def setup_logger(name: str = "quarto") -> logging.Logger:
    """Configures a logger that outputs to both a file and the console."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.ERROR)

    # Avoid adding duplicate handlers if logger is initialized multiple times
    if logger.handlers:
        return logger
    # Extract logging configurations
    log_config = config["logging"]
    log_file = log_config["log_file"]
    log_file_mode = log_config.get("log_file_mode", "a")
    # Map the string level (e.g. "DEBUG", "INFO") to standard logging levels
    raw_level = log_config.get("log_level", "DEBUG").upper()
    configured_level = getattr(logging, raw_level, logging.DEBUG)

    # File Handler (Detailed debugging logs)
    file_handler = logging.FileHandler(log_file, mode=log_file_mode, encoding="utf-8")
    file_handler.setLevel(configured_level)
    file_format = logging.Formatter("[%(asctime)s] [%(levelname)s] [%(filename)s:%(lineno)d] - %(message)s")
    file_handler.setFormatter(file_format)

    # Console Handler (Cleaner view for stdout/terminal)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter("[%(levelname)s] %(message)s")
    console_handler.setFormatter(console_format)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger

# Global logger instance
logger = setup_logger()

def load_config(config_path="config.toml"):
    """Loads and parses the TOML configuration file."""
    try:
        with open(config_path, "rb") as f:
            return tomllib.load(f)
    except FileNotFoundError:
        # Fallback to defaults if config.toml doesn't exist
        return {
            "api": {
                "url": "http://127.0.0.1:8080/v1/chat/completions",
                "model_name": "qwen2.5-7b-instruct",
                "timeout": 45,
                "temperature": 0.1,
                "top_p": 0.9
            },
            "logging": {
                "log_file": "onitama_debug.log",
                "log_level": "DEBUG",
                "log_file_mode": "w",
                "tui_max_lines": 200
            },
            "system": {
                "max_worker_threads": 4
            }
        }

# Load the configuration globally so any file can import it
config = load_config()
