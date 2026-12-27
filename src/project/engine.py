from dataclasses import dataclass
import chess
from . import gamestate as gs

MATE_SCORE = 1_000_000
INF = 1_000_000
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

def static_eval(board: chess.Board) -> int:
    '''
    Static evaluation in material from the player's perspective.
    '''
    if board.is_checkmate():
        return -MATE_SCORE
    if board.is_stalemate() or board.is_insufficient_material() or board.can_claim_draw():
        return 0

    score = 0
    for piece_type, value in PIECE_VALUES.items():
        if piece_type == chess.KING:
            continue
        score += value * len(board.pieces(piece_type, chess.WHITE))
        score -= value * len(board.pieces(piece_type, chess.BLACK))

    return score if board.turn == chess.WHITE else -score


def _victim_value(board: chess.Board, move: chess.Move) -> int:
    '''
    Finds the value of the piece taken in a move, 0 if there was no capture.
    '''
    if board.is_en_passant(move):
        return PIECE_VALUES[chess.PAWN]
    captured = board.piece_at(move.to_square)
    return PIECE_VALUES[captured.piece_type] if captured is not None else 0


def _move_priority(board: chess.Board, move: chess.Move) -> int:
    '''
    MVV-LVA + promotion based ordering for better alpha-beta pruning.
    '''
    priority = 0
    if move.promotion is not None:
        priority += 10_000 + PIECE_VALUES.get(move.promotion, 0)
    if board.is_capture(move):
        victim = _victim_value(board, move)
        attacker_piece = board.piece_at(move.from_square)
        attacker = PIECE_VALUES[attacker_piece.piece_type] if attacker_piece else 0
        priority += 5_000 + (victim * 10 - attacker)
    return priority


def order_moves(board: chess.Board, moves: list[chess.Move]) -> list[chess.Move]:
    return sorted(moves, key=lambda m: _move_priority(board, m), reverse=True)

def quiescence(
    state: gs.GameState,
    alpha: int,
    beta: int,
    stats: SearchStats,
    ply: int = 0,
) -> int:
    '''
    Searches tactical moves until tactical dust settles.
    '''
    board = state.board
    stats.q_nodes += 1

    if board.is_checkmate():
        return -MATE_SCORE + ply
    if board.is_stalemate() or board.is_insufficient_material() or board.is_repetition(2):
        return 0

    in_check = board.is_check()

    # Stand-pat is only valid when not in check (otherwise you must resolve the check).
    if not in_check:
        stand_pat = static_eval(board)
        if stand_pat >= beta:
            return beta
        if stand_pat > alpha:
            alpha = stand_pat

    if ply >= MAX_PLY:
        return static_eval(board)

    if in_check:
        candidates = list(board.legal_moves)
        if not candidates:
            return -MATE_SCORE + ply
    else:
        candidates = [
            m for m in board.legal_moves
            if board.is_capture(m) or m.promotion is not None
        ]

    for move in order_moves(board, candidates):
        # Delta pruning on non-check captures: skip if even capturing a peice
        # can't lift stand_pat near (within 200) alpha.
        if not in_check and move.promotion is None:
            victim = _victim_value(board, move)
            if stand_pat + victim + 200 < alpha:
                continue

        board.push(move)
        try:
            score = -quiescence(state, -beta, -alpha, stats, ply + 1)
        finally:
            board.pop()

        if score >= beta:
            stats.cutoffs += 1
            return beta
        if score > alpha:
            alpha = score

    return alpha

def alphabeta(
    state: gs.GameState,
    depth: int,
    alpha: int,
    beta: int,
    stats: SearchStats,
    ply: int = 0,
) -> int:
    '''
    alpha-beta search returning the evaluation for the side to move.
    '''
    board = state.board
    stats.nodes += 1

    # Draw / repetition checks before expanding children.
    if ply > 0 and (
        board.is_repetition(2)
        or board.is_insufficient_material()
        or board.can_claim_fifty_moves()
    ):
        return 0

    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return -MATE_SCORE + ply if board.is_check() else 0

    if depth <= 0:
        return quiescence(state, alpha, beta, stats, ply=ply)

    ordered = order_moves(board, legal_moves)

    for move in ordered:
        board.push(move)
        try:
            score = -alphabeta(state, depth - 1, -beta, -alpha, stats, ply + 1)
        finally:
            board.pop()

        if score >= beta:
            stats.cutoffs += 1
            return beta
        if score > alpha:
            alpha = score

    return alpha


def search_root(
    state: gs.GameState,
    depth: int,
) -> tuple[chess.Move | None, int, SearchStats]:
    '''
    Root search keeps track of the best move and score, or returns an outcome if the game is over. Breaks ties by ply depth, preferring moves that lead to mate in fewer moves.
    '''
    board = state.board
    stats = SearchStats()

    legal_moves = order_moves(board, list(board.legal_moves))
    if not legal_moves:
        mate_or_draw = -MATE_SCORE if board.is_check() else 0
        return None, mate_or_draw, stats

    best_move = legal_moves[0]
    best_score = -INF
    alpha = -INF
    beta = INF

    # Searches through the moves and finds the best eval with alpha-beta, keeping track of the best move and score.
    for move in legal_moves:
        board.push(move)
        try:
            score = -alphabeta(state, depth - 1, -beta, -alpha, stats, ply=1)
        finally:
            board.pop()

        if score > best_score:
            best_score = score
            best_move = move
        if score > alpha:
            alpha = score

    return best_move, best_score, stats