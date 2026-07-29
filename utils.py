from typing import Optional
from constants import TRAIT_NAMES
import logging
import sys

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


def setup_logger(name: str = "quarto", log_file: str = "quarto_game.log") -> logging.Logger:
    """Configures a logger that outputs to both a file and the console."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # Avoid adding duplicate handlers if logger is initialized multiple times
    if logger.handlers:
        return logger

    # File Handler (Detailed debugging logs)
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_format = logging.Formatter("[%(asctime)s] [%(levelname)s] [%(filename)s:%(lineno)d] - %(message)s")
    file_handler.setFormatter(file_format)

    # Console Handler (Slightly cleaner for terminal view)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter("[%(levelname)s] %(message)s")
    console_handler.setFormatter(console_format)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger

# Global logger instance
logger = setup_logger()