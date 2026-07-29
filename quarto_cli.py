from abc import ABC, abstractmethod
from typing import Tuple, Optional
from quarto_game import QuartoGame
from quarto_agent import LLMQuartoAgent
from utils import piece_to_string, piece_to_binary_str


# ==========================================
# Agent Abstraction (Enables PvP / PvAI / AIvAI)
# ==========================================

class BaseAgent(ABC):
    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def select_initial_piece(self, game: QuartoGame) -> int:
        """Executed only on Turn 0 by Player 1 to select the starting piece."""
        pass

    @abstractmethod
    def get_move(self, game: QuartoGame) -> Tuple[Tuple[int, int], Optional[int]]:
        """Executed on standard turns: returns ((row, col), next_piece_to_give)."""
        pass


class HumanCLIAgent(BaseAgent):
    def select_initial_piece(self, game: QuartoGame) -> int:
        display_available_pieces(game)
        while True:
            try:
                val = int(input(f"[{self.name}] Choose initial piece to hand over (0-15): "))
                if val in game.remaining_pieces:
                    return val
                print("Invalid choice or piece already taken. Try again.")
            except ValueError:
                print("Please enter a valid integer (0-15).")

    def get_move(self, game: QuartoGame) -> Tuple[Tuple[int, int], Optional[int]]:
        # 1. Get placement position
        empty_spots = game.get_empty_positions()
        while True:
            try:
                raw_pos = input(f"[{self.name}] Enter placement row,col (e.g. 1,2): ")
                r, c = map(int, raw_pos.strip().split(","))
                if (r, c) in empty_spots:
                    pos = (r, c)
                    break
                print("Position occupied or out of bounds. Try again.")
            except ValueError:
                print("Invalid format. Use row,col format (e.g., 0,3).")

        # render_board(game)
        # 2. Get next piece to pass (None if last turn)
        if not game.remaining_pieces:
            return pos, None

        display_available_pieces(game)
        while True:
            try:
                next_piece = int(input(f"[{self.name}] Select piece to hand to opponent (0-15): "))
                if next_piece in game.remaining_pieces:
                    return pos, next_piece
                print("Piece not available. Try again.")
            except ValueError:
                print("Please enter a valid integer.")


class LLMAgentAdapter(BaseAgent):
    """Wraps our LLMQuartoAgent to match the BaseAgent interface."""
    def __init__(self, name: str, llm_agent: LLMQuartoAgent):
        super().__init__(name)
        self.agent = llm_agent

    def select_initial_piece(self, game: QuartoGame) -> int:
        # Simple fallback for opening turn if LLM isn't called
        import random
        return random.choice(sorted(list(game.remaining_pieces)))

    def get_move(self, game: QuartoGame) -> Tuple[Tuple[int, int], Optional[int]]:
        print(f"\n[{self.name}] Thinking...")
        return self.agent.get_move(game)


# ==========================================
# Display Helpers
# ==========================================

def render_board(game: QuartoGame):
    print("\n" + "=" * 45)
    print("                CURRENT BOARD")
    print("=" * 45)
    print("     Col 0    Col 1    Col 2    Col 3")
    for r in range(4):
        row_str = f"R{r} "
        for c in range(4):
            piece = game.board[r, c]
            if piece is None:
                row_str += " [ -- ] "
            else:
                row_str += f" [{piece:02d}:{piece_to_binary_str(piece)}] "
        print(row_str)
    print("=" * 45)


def display_available_pieces(game: QuartoGame):
    print("\n--- Remaining Pieces Pool ---")
    pieces = sorted(list(game.remaining_pieces))
    for p in pieces:
        print(f"  Piece {p:2d} ({piece_to_binary_str(p)}): {piece_to_string(p)}")
    print("-" * 30)


# ==========================================
# Main Game Runner
# ==========================================

def play_match(p1: BaseAgent, p2: BaseAgent):
    game = QuartoGame()
    players = {1: p1, 2: p2}

    print("\n" + "*" * 50)
    print(f"      STARTING MATCH: {p1.name} vs {p2.name}")
    print("*" * 50)

    # --- Turn 0: Player 1 selects initial piece ---
    print(f"\n---> Turn 0: {p1.name} selecting first piece...")
    first_piece = p1.select_initial_piece(game)
    game.start_game(first_piece)

    # --- Main Turn Loop ---
    turn_count = 1
    while not game.is_game_over():
        current_agent = players[game.current_player]
        
        render_board(game)
        p_desc = f"Piece {game.piece_to_place:2d} ({piece_to_binary_str(game.piece_to_place)}) [{piece_to_string(game.piece_to_place)}]"
        print(f"\n[Turn {turn_count}] Active Player: {current_agent.name}")
        print(f"FORCED PIECE TO PLACE: {p_desc}")

        # Execute move
        pos, next_piece = current_agent.get_move(game)
        success = game.make_move(pos, next_piece)
        
        if not success:
            print(f"[ERROR] Illegal move attempted by {current_agent.name}! Match aborted.")
            return

        turn_count += 1

    # --- Game Over ---
    render_board(game)
    if game.check_win():
        # Previous player made the winning move
        winner = players[3 - game.current_player]
        print(f"\n🎉 GAME OVER! Winner: {winner.name} 🎉")
    else:
        print("\n🤝 GAME OVER! It's a Draw! 🤝")


if __name__ == "__main__":
    # POC Testing: Human vs Local LLM
    llm = LLMQuartoAgent(api_url='http://127.0.0.1:8080/v1/chat/completions',model_name=" qwen2.5-coder-3b-instruct-q4_k_m")  # Replace with your local model
    
    # player1 = HumanCLIAgent("Human (Player 1)")
    player1 = LLMAgentAdapter("Fake Human (Player 1)", llm)
    player2 = LLMAgentAdapter("Ollama AI (Player 2)", llm)

    play_match(player1, player2)