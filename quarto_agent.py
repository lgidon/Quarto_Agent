import json
import requests
import re
from typing import Tuple, Optional, Dict, Any
from quarto_game import QuartoGame
from utils import piece_to_string, piece_to_binary_str, logger


PLACEMENT_SYSTEM_PROMPT = """You are an expert AI agent playing the board game Quarto!. Your ONLY goal right now is to PLACE the piece assigned to you onto the 4x4 grid.

### GAME RULES:
1. Quarto! is played on a 4x4 grid.
2. There are 16 unique pieces, represented as 4-bit integers (0 to 15).
3. Each piece has 4 binary attributes:
   - Height: Short (0) vs Tall (1)
   - Color: Dark (0) vs Light (1)
   - Filling: Solid (0) vs Hollow (1)
   - Shape: Circle (0) vs Square (1)
4. WIN CONDITION: Create a line of 4 pieces (row, column, or diagonal) that share AT LEAST ONE common attribute (e.g., all Tall, all Red, all Solid, or all Circle).

### RULES & CONSTRAINTS:
1. You MUST choose a coordinate pair [row, col] from the provided list of VALID POSITIONS (values 0-3).
2. Choosing any position NOT in the provided list is an ILLEGAL MOVE and a critical failure.

### STRATEGY TIPS:
1. If placing this piece WINS the game, place it on that winning square immediately!
2. Otherwise, place it on a safe square that does not set up a easy win for your opponent.

### RESPONSE FORMAT:
You MUST respond ONLY with a raw JSON object strictly matching this schema.
The placement value can only contain 2 numbers sepreated by a comma, enclosed in square brackets (e.g. [2,3])
{
  "placement": [row, col],
  "reasoning": "Brief explanation of placement choice."
}
"""

PASS_SYSTEM_PROMPT = """You are an expert AI agent playing the board game Quarto!. You just placed your piece. Your ONLY goal right now is to SELECT a piece from the remaining pool to hand to your opponent.

### GAME RULES:
1. Quarto! is played on a 4x4 grid.
2. There are 16 unique pieces, represented as 4-bit integers (0 to 15).
3. Each piece has 4 binary attributes:
   - Height: Short (0) vs Tall (1)
   - Color: Dark (0) vs Light (1)
   - Filling: Solid (0) vs Hollow (1)
   - Shape: Circle (0) vs Square (1)
4. WIN CONDITION: Create a line of 4 pieces (row, column, or diagonal) that share AT LEAST ONE common attribute (e.g., all Tall, all Red, all Solid, or all Circle).

### RULES & CONSTRAINTS:
1. You MUST choose an integer ID from the provided AVAILABLE PIECES list.
2. Do NOT choose pieces already placed on the board.
3. Do NOT invent piece numbers that are not in the list.

### STRATEGY TIPS:
- DO NOT give your opponent a piece that allows them to complete 4-in-a-row on their next turn!

### RESPONSE FORMAT:
You MUST respond ONLY with a raw JSON object strictly matching this schema.
CRITICAL: "next_piece" MUST BE A PLAIN INTEGER (0-15). DO NOT WRITE "Piece 4" or any other text.

{
  "next_piece": 4,
  "reasoning": "Brief explanation of why this piece is safe to give away."
}
"""


class LLMQuartoAgent:
    def __init__(self, api_url: str = "http://localhost:11434/v1/chat/completions", model_name: str = "llama3"):
        self.api_url = api_url
        self.model_name = model_name

    def _call_llm(self, system_prompt: str, user_prompt: str) -> dict:
        """Helper to post request and parse JSON safely."""
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"}
        }

        response = requests.post(self.api_url, json=payload, timeout=20)
        response.raise_for_status()
        raw_content = response.json()["choices"][0]["message"]["content"]

        logger.info("Raw LLM Response Received:\n" + "="*40 + f"\n{raw_content}\n" + "="*40)
        return self._extract_json(raw_content)

    def _extract_json(self, text: str) -> dict:
        cleaned = re.sub(r"```(?:json)?\s*(.*?)\s*```", r"\1", text, flags=re.DOTALL).strip()
        json_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if json_match:
            cleaned = json_match.group(0)

        cleaned = re.sub(r':\s*[Pp]iece\s*(\d+)', r': \1', cleaned)
        cleaned = re.sub(r",\s*([\]}])", r"\1", cleaned)

        data = json.loads(cleaned)

        if "placement" in data and isinstance(data["placement"], (list, tuple)):
            data["placement"] = [int(x) for x in data["placement"]]

        if "next_piece" in data and isinstance(data["next_piece"], str):
            digits = re.findall(r'\d+', data["next_piece"])
            data["next_piece"] = int(digits[0]) if digits else None

        return data

    # --------------------------------------------------
    # Step 1: Decide Placement
    # --------------------------------------------------
    def get_placement(self, game: QuartoGame) -> Tuple[int, int]:
        board_str = "CURRENT BOARD STATE (4x4 Grid):\n"
        for r in range(4):
            row_cells = [
                f"({r},{c}): [EMPTY]" if game.board[r, c] is None
                else f"({r},{c}): Piece {game.board[r, c]} ({piece_to_binary_str(game.board[r, c])})"
                for c in range(4)
            ]
            board_str += " | ".join(row_cells) + "\n"

        piece_p = game.piece_to_place
        empty_str = ", ".join([f"[{r},{c}]" for r, c in game.get_empty_positions()])

        user_prompt = f"""{board_str}
--------------------------------------------------
YOUR FORCED PIECE TO PLACE:
Piece {piece_p} ({piece_to_binary_str(piece_p)}): {piece_to_string(piece_p)}

--------------------------------------------------
Choose the best placement square for Piece {piece_p}. The position MUST be one of the following value pairs: {empty_str}.
Return your decision strictly in JSON format.
"""
        try:
            parsed = self._call_llm(PLACEMENT_SYSTEM_PROMPT, user_prompt)
            pos = tuple(parsed["placement"])
            if pos not in game.get_empty_positions():
                raise ValueError(f"Invalid position: {pos}")
            return pos
        except Exception as e:
            logger.error(f"[Step 1 Error]: {e}. Using fallback placement.")
            logger.error(f"The user prompt was: {user_prompt}")
            import random
            return random.choice(game.get_empty_positions())

    # --------------------------------------------------
    # Step 2: Decide Piece to Pass
    # --------------------------------------------------
    def get_next_piece(self, game: QuartoGame) -> Optional[int]:
        if not game.remaining_pieces:
            return None  # Last move on turn 16

        board_str = "UPDATED BOARD STATE (After Placement):\n"
        for r in range(4):
            row_cells = [
                f"({r},{c}): [EMPTY]" if game.board[r, c] is None
                else f"({r},{c}): Piece {game.board[r, c]} ({piece_to_binary_str(game.board[r, c])})"
                for c in range(4)
            ]
            board_str += " | ".join(row_cells) + "\n"

        remaining_pieces = sorted(list(game.remaining_pieces))
        pieces_str = "\n".join([
            f" - Piece {p:2d} ({piece_to_binary_str(p)}): {piece_to_string(p)}"
            for p in remaining_pieces
        ])

        user_prompt = f"""{board_str}
            --------------------------------------------------
            AVAILABLE PIECES TO HAND TO OPPONENT:
            {pieces_str}
            --------------------------------------------------
            Select ONE safe piece from the pool above to give to your opponent.
            Return your decision strictly as a JSON object.
            """
        try:
            parsed = self._call_llm(PASS_SYSTEM_PROMPT, user_prompt)
            next_p = parsed.get("next_piece")
            if next_p is not None and next_p not in game.remaining_pieces:
                raise ValueError(f"Invalid piece to pass: {next_p}")
            return next_p
        except Exception as e:
            logger.error(f"[Step 2 Error]: {e}. Using fallback piece pass.")
            logger.error(f"User Prompt: {user_prompt}")
            import random
            return random.choice(list(game.remaining_pieces))

    # --------------------------------------------------
    # Master Interface (Maintains compatibility)
    # --------------------------------------------------
    def get_move(self, game: QuartoGame) -> Tuple[Tuple[int, int], Optional[int]]:
        # 1. Step 1: Ask where to place
        pos = self.get_placement(game)

        # 2. Simulate placement temporarily so Step 2 evaluates the NEW board
        row, col = pos
        game.board[row, col] = game.piece_to_place

        # 3. Step 2: Ask which piece to pass based on updated board
        next_piece = self.get_next_piece(game)

        # 4. Revert temporary placement (make_move will apply it formally in the CLI runner)
        game.board[row, col] = None

        return pos, next_piece