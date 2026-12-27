from dataclasses import dataclass
import chess

@dataclass(slots=True)
class GameState:
    '''
    Game state class for managing the chess game. Allows you to make moves, check if a move is legal, and determine if the game is over.
    '''
    board: chess.Board # board state of the game

    @classmethod
    def new_game_from_fen(cls, fen: str | None = None) -> "GameState":
        '''
        Create a new game state from a FEN string. If no FEN string is provided, create a new game state with the starting position.
        '''
        b = chess.Board() if fen is None else chess.Board(fen)
        return cls(b)
    
    def apply_moves(self, uci_moves: list[str]) -> None:
        '''
        Apply a list of UCI moves to the game state. Raises a ValueError if any move is illegal.
        '''
        for uci in uci_moves:
            move = chess.Move.from_uci(uci)
            if move not in self.board.legal_moves:
                raise ValueError(f"Illegal UCI move: {uci}")
            self.board.push(move)

    def is_draw_or_terminal(self) -> tuple[bool, str | None]:
        '''
        Check if the game is over (checkmate, stalemate, draw by repetition, etc.) and return a tuple of ( bool for is_over, termination_reason).
        '''
        # Note: is_repetition(2) is useful in search; use 3 for FIDE claimable draw
        if self.board.is_game_over(claim_draw=True):
            return True, self.board.outcome(claim_draw=True).termination.name
        return False, None