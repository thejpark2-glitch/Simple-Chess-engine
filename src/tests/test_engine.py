'''
Unit tests for the chess engine's search functionality.
'''

import chess
import pytest

from src.project.gamestate import GameState
from src.project.engine import MATE_SCORE, search_root


# --- 1. Board & Stack Invariants ---

@pytest.mark.parametrize(
    "fen, depth",
    [
        # Starting position
        (chess.STARTING_FEN, 2),
        # En passant + castling rights intact
        ("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", 2),
        # Already checkmated (Fool's mate)
        ("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3", 2),
        # Stalemate position
        ("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1", 2),
    ],
)
def test_search_root_preserves_board_state(fen: str, depth: int):
    state = GameState.new_game_from_fen(fen)
    fen_before = state.board.fen()
    stack_len_before = len(state.board.move_stack)

    search_root(state, depth=depth)

    assert state.board.fen() == fen_before
    assert len(state.board.move_stack) == stack_len_before


# --- 2. Tactical Regression Suite ---

def test_captures_hanging_queen():
    # White to move: Black queen on d5 is undefended; White queen on d1 can take it.
    fen = "4k3/8/8/3q4/8/8/8/3QK3 w - - 0 1"
    state = GameState.new_game_from_fen(fen)

    best_move, score, _ = search_root(state, depth=2)

    assert best_move == chess.Move.from_uci("d1d5")
    assert score > 800  # Up a full queen (~900 cp)


def test_finds_mate_in_1():
    # White to move: Back-rank mate with Re8#
    fen = "6k1/5ppp/8/8/8/8/8/4R1K1 w - - 0 1"
    state = GameState.new_game_from_fen(fen)

    best_move, score, _ = search_root(state, depth=2)

    assert best_move == chess.Move.from_uci("e1e8")
    assert score > MATE_SCORE - 10


def test_finds_mate_in_2():
    # White to move: 1. Qxf7+ Kh8 2. Qxf8# (or 1. Qxh7+ etc. depending on exact FEN).
    # Simple forced M2: 1. Rg1+ Kh8 2. Rg8# is illegal; use classic back-rank / ladder:
    # Black king h8, pawns g7/h7; White Qh6, Rg1 -> 1. Qxg7# is M1.
    # For M2: Black king h8, f8 rook, g7/h7 pawns; White Re1, Qe6 -> 1. Qe8 Rxe8 2. Rxe8#
    fen = "5r1k/6pp/4Q3/8/8/8/8/4R1K1 w - - 0 1"
    state = GameState.new_game_from_fen(fen)

    best_move, score, _ = search_root(state, depth=4)

    assert best_move == chess.Move.from_uci("e6e8")
    assert score > MATE_SCORE - 10


def test_terminal_positions_return_none():
    checkmated = GameState.new_game_from_fen(
        "rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3"
    )
    move, score, _ = search_root(checkmated, depth=2)
    assert move is None
    assert score == -MATE_SCORE

    stalemated = GameState.new_game_from_fen("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
    move, score, _ = search_root(stalemated, depth=2)
    assert move is None
    assert score == 0


# --- 3. Mate-Distance Sign Ordering ---

def test_prefers_mate_in_1_over_mate_in_2():
    # White has both M1 (1. Ra8#) and slower mates (e.g., 1. Kb6 or 1. Rb7).
    fen = "6k1/6R1/6K1/8/8/8/8/R7 w - - 0 1"
    state = GameState.new_game_from_fen(fen)

    best_move, score, _ = search_root(state, depth=3)

    assert best_move == chess.Move.from_uci("a1a8")
    # At depth 3, M1 at ply=1 scores -( -MATE_SCORE + 1 ) = MATE_SCORE - 1
    assert score == MATE_SCORE - 1


def test_mate_in_2_scores_lower_than_mate_in_1():
    m1_state = GameState.new_game_from_fen("6k1/5ppp/8/8/8/8/8/4R1K1 w - - 0 1")
    _, m1_score, _ = search_root(m1_state, depth=4)

    m2_state = GameState.new_game_from_fen("5r1k/6pp/4Q3/8/8/8/8/4R1K1 w - - 0 1")
    _, m2_score, _ = search_root(m2_state, depth=4)

    assert m1_score > m2_score > MATE_SCORE - 10