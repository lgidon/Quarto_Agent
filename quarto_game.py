from typing import List, Tuple, Set, Optional, Dict
import numpy as np

class QuartoGame:
    def __init__(self):
            # 4x4 board (simulated via numpy array) initialized with None for empty cells
            self.board: np.ndarray = np.full((4, 4), None, dtype=object)
            
            # Remaining pool of pieces (integers 0 through 15 - each value representing a set of charecteristics)
            self.remaining_pieces: Set[int] = set(range(16))
            
            # The piece selected by the opponent that the current player MUST place
            self.piece_to_place: Optional[int] = None
            
            # Player tracking: 1 or 2
            self.current_player: int = 1
            
            # Pre-calculated line coordinates (4 rows, 4 cols, 2 diagonals) for fast win-checking
            self._winning_lines: List[List[Tuple[int, int]]] = self._generate_line_coords()

    def _generate_line_coords(self) -> List[List[Tuple[int, int]]]:
            """Precomputes grid coordinates for all 10 potential winning lines."""
            lines = []
            # Rows and Columns
            for i in range(4):
                lines.append([(i, j) for j in range(4)])  # Row i
                lines.append([(j, i) for j in range(4)])  # Col i
            # Diagonals
            lines.append([(i, i) for i in range(4)])      # Main diagonal
            lines.append([(i, 3 - i) for i in range(4)])  # Anti-diagonal
            return lines

    def start_game(self, initial_piece: int) -> bool:
        """
        Executes Turn 0: Player 1 chooses the first piece for Player 2.
        Must be called once before the main turn loop.
        """
        if initial_piece not in self.remaining_pieces:
            return False
        
        self.remaining_pieces.remove(initial_piece)
        self.piece_to_place = initial_piece
        self.current_player = 2
        return True

    def get_empty_positions(self) -> List[Tuple[int, int]]:
            """Returns a list of (row, col) tuples for all empty board spaces."""
            return [(r, c) for r in range(4) for c in range(4) if self.board[r, c] is None]

    def is_winning_line(self, line_pieces: List[int]) -> bool:
        """
        Bitwise win check for 4 pieces.
        Returns True if all 4 pieces share at least one attribute (a common 1 bit or 0 bit).
        """
        p1, p2, p3, p4 = line_pieces
        # Shared 1 bits across all 4 pieces
        shared_ones = p1 & p2 & p3 & p4
        # Shared 0 bits across all 4 pieces (masked to 4 bits)
        shared_zeros = (~(p1 | p2 | p3 | p4)) & 0xF

        return (shared_ones != 0) or (shared_zeros != 0)

    def check_win(self) -> bool:
        """Evaluates the current board state to see if any line forms a Quarto."""
        for line in self._winning_lines:
            pieces = [self.board[r, c] for r, c in line]
            if None not in pieces:
                if self.is_winning_line(pieces):
                    return True
        return False

    def is_draw(self) -> bool:
        """Game is drawn when the board is full and no win condition is met."""
        return len(self.get_empty_positions()) == 0 and not self.check_win()

    def is_game_over(self) -> bool:
        """Returns True if the game has concluded via Win or Draw."""
        return self.check_win() or self.is_draw()

    def make_move(self, position: Tuple[int, int], next_piece: Optional[int]) -> bool:
        """
        Executes a full turn action:
        1. Places `self.piece_to_place` at `position`.
        2. Assigns `next_piece` from pool as the new `self.piece_to_place`.
        3. Switches active player.
        
        Returns False if the move is illegal.
        """
        row, col = position
        # Validation
        if self.board[row, col] is not None:
            return False
        if next_piece is not None and next_piece not in self.remaining_pieces:
            return False
        
        # Place piece
        placed_piece = self.piece_to_place
        self.board[row, col] = placed_piece

        # Update remaining pool and set next target piece
        if next_piece is not None:
            self.remaining_pieces.remove(next_piece)
        self.piece_to_place = next_piece

        # Switch turns
        self.current_player = 3 - self.current_player  # Toggles between 1 and 2
        return True

    def undo_move(self, position: Tuple[int, int], piece_placed: int, piece_given: Optional[int], previous_player: int):
        """
        Reverts a move during Minimax search without memory re-allocation.
        """
        row, col = position
        
        # Restore empty slot
        self.board[row, col] = None
        
        # Return handed piece back to remaining pool
        if piece_given is not None:
            self.remaining_pieces.add(piece_given)
            
        # Restore state targets
        self.piece_to_place = piece_placed
        self.current_player = previous_player

    def get_valid_actions(self) -> List[Tuple[Tuple[int, int], Optional[int]]]:
        """
        Generates all valid move combinations: ((row, col), next_piece).
        If picking the last piece on turn 16, next_piece will be None.
        """
        empty_spots = self.get_empty_positions()
        
        # Terminal move (placing 16th piece)
        if not self.remaining_pieces:
            return [(spot, None) for spot in empty_spots]
            
        actions = []
        for spot in empty_spots:
            for piece in self.remaining_pieces:
                actions.append((spot, piece))
        return actions