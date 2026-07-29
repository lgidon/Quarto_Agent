import json
import requests
from typing import Tuple, Optional, Dict, Any
from quarto_game import QuartoGame
from utils import piece_to_string, piece_to_binary_str


SYSTEM_PROMPT = """You are an expert AI agent playing the board game Quarto!.

### GAME RULES:
1. Quarto! is played on a 4x4 grid.
2. There are 16 unique pieces, represented as 4-bit integers (0 to 15).
3. Each piece has 4 binary attributes:
   - Height: Short (0) vs Tall (1)
   - Color: Dark (0) vs Light (1)
   - Filling: Solid (0) vs Hollow (1)
   - Shape: Circle (0) vs Square (1)
4. WIN CONDITION: Create a line of 4 pieces (row, column, or diagonal) that share AT LEAST ONE common attribute (e.g., all Tall, all Red, all Solid, or all Circle).

### TURN STRUCTURE:
On your turn, you MUST:
1. Place the piece handed to you by your opponent onto an empty board square (row, col).
2. Select ONE remaining piece from the available pool to hand to your opponent for their next turn.

### STRATEGY TIPS:
- DO NOT give your opponent a piece that allows them to complete 4-in-a-row on their next turn!
- Check if placing your forced piece immediately completes a row, column, or diagonal of 4 matching attributes.

### RESPONSE FORMAT:
You MUST respond with valid JSON strictly matching this structure (no extra commentary):
{
  "placement": [row, col],
  "next_piece": piece_integer,
  "reasoning": "Brief 1-sentence tactical justification."
}
"""


class LLMQuartoAgent:
    def __init__(self, api_url: str = "http://localhost:11434/v1/chat/completions", model_name: str = "llama3"):
        self.api_url = api_url
        self.model_name = model_name

    def _build_user_prompt(self, game: QuartoGame) -> str:
        """Constructs a rich contextual description of the current board state for the LLM."""
        
        # 1. Format current board state
        board_str = "CURRENT BOARD STATE (4x4 Grid):\n"
        for r in range(4):
            row_cells = []
            for c in range(4):
                val = game.board[r, c]
                if val is None:
                    row_cells.append(f"({r},{c}): [EMPTY]")
                else:
                    row_cells.append(f"({r},{c}): Piece {val} ({piece_to_binary_str(val)}) [{piece_to_string(val)}]")
            board_str += " | ".join(row_cells) + "\n"

        # 2. Forced piece to place
        piece_to_place = game.piece_to_place
        piece_desc = f"Piece {piece_to_place} ({piece_to_binary_str(piece_to_place)}) [{piece_to_string(piece_to_place)}]"

        # 3. Available empty spots
        empty_spots = game.get_empty_positions()
        empty_str = ", ".join([f"[{r},{c}]" for r, c in empty_spots])

        # 4. Available remaining pieces to hand over
        remaining_pieces = sorted(list(game.remaining_pieces))
        pieces_str = "\n".join([
            f" - Piece {p} ({piece_to_binary_str(p)}): {piece_to_string(p)}"
            for p in remaining_pieces
        ])

        # Assemble prompt
        prompt = f"""{board_str}
                --------------------------------------------------
                YOUR FORCED PIECE TO PLACE:
                {piece_desc}

                VALID EMPTY PLACEMENT POSITIONS:
                {empty_str}

                AVAILABLE PIECES TO HAND TO OPPONENT:
                {pieces_str if pieces_str else "None (Final Move)"}
                --------------------------------------------------
                Analyze the board for win threats and safe hand-offs.
                Return your decision strictly in JSON format.
                """
        return prompt

    def get_move(self, game: QuartoGame) -> Tuple[Tuple[int, int], Optional[int]]:
        """Queries the local LLM endpoint and parses its JSON move decision."""
        user_prompt = self._build_user_prompt(game)

        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"}
        }

        try:
            response = requests.post(self.api_url, json=payload, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            content = data["choices"][0]["message"]["content"]
            parsed_move = json.loads(content)

            pos = tuple(parsed_move["placement"])
            next_piece = parsed_move["next_piece"]

            # Basic validation check against legal moves
            if pos not in game.get_empty_positions():
                raise ValueError(f"LLM suggested invalid position: {pos}")
            if next_piece is not None and next_piece not in game.remaining_pieces:
                raise ValueError(f"LLM suggested invalid piece to pass: {next_piece}")

            return pos, next_piece

        except Exception as e:
            print(f"[LLM Agent Error]: {e}. Falling back to safe random selection.")
            return self._fallback_move(game)

    def _fallback_move(self, game: QuartoGame) -> Tuple[Tuple[int, int], Optional[int]]:
        """Fallback in case the LLM endpoint fails or produces hallucinated/invalid JSON."""
        import random
        empty_spots = game.get_empty_positions()
        pos = random.choice(empty_spots) if empty_spots else (0, 0)
        
        remaining = list(game.remaining_pieces)
        next_piece = random.choice(remaining) if remaining else None
        
        return pos, next_piece