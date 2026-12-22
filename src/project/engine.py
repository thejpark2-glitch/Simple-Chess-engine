from dataclasses import dataclass
import chess

MATE_SCORE = 1000000
INF = 1000000
MAX_PLY = 128

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0,
}
'''
Piece values for evaluation, king is 0 as it is not capturable.
'''

@dataclass(slots=True)
class SearchStats:
    '''
    Class to keep track of search depth, tactical nodes and cutoff
    '''
    nodes: int = 0
    q_nodes: int = 0
    cutoffs: int = 0