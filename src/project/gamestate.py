from dataclasses import dataclass
import chess

'''
Game state class for managing the chess game. Allows you to make moves, check if a move is legal, and determine if the game is over.
'''
@dataclass(slots=True)
class GameState:
    board: chess.Board # board state of the game

    @classmethod
    def new_game_from_fen(cls, fen: str | None = None) -> "GameState":
        b = chess.Board() if fen is None else chess.Board(fen)
        return cls(b)

    def apply_moves(self, uci_moves: list[str]) -> None:
        for uci in uci_moves:
            move = chess.Move.from_uci(uci)
            if move not in self.board.legal_moves:
                raise ValueError(f"Illegal UCI move: {uci}")
            self.board.push(move)

    def is_draw_or_terminal(self) -> tuple[bool, str | None]:
        # Note: is_repetition(2) is useful in search; use 3 for FIDE claimable draw
        if self.board.is_game_over(claim_draw=True):
            return True, self.board.outcome(claim_draw=True).termination.name
        return False, None