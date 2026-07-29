from typing import Optional
from constants import TRAIT_NAMES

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