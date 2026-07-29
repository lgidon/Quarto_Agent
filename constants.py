"""
Constants and Bitwise Mappings for Quarto!

Piece Attribute Bit Layout (4-bit binary integer: 0 to 15):
  Bit 3 (0x8): Shape    -> 0: Circle, 1: Square
  Bit 2 (0x4): Filling  -> 0: Solid,  1: Hollow
  Bit 1 (0x2): Color    -> 0: Dark,   1: Light
  Bit 0 (0x1): Height   -> 0: Short,  1: Tall
"""

# Board Dimensions
BOARD_SIZE = 4
TOTAL_PIECES = 16

# Bitmask to clamp operations strictly to 4 bits
BIT_MASK_4BIT = 0xF

# Individual Bit Positions / Masks
MASK_HEIGHT  = 1 << 0  # 0001 (1)
MASK_COLOR   = 1 << 1  # 0010 (2)
MASK_FILLING = 1 << 2  # 0100 (4)
MASK_SHAPE   = 1 << 3  # 1000 (8)

# Attribute Text Mapping: Bit value (0 or 1) -> Human Description
TRAIT_NAMES = {
    0: {0: "Short",  1: "Tall"},
    1: {0: "Dark",   1: "Light"},
    2: {0: "Solid",  1: "Hollow"},
    3: {0: "Circle", 1: "Square"}
}