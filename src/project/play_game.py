import argparse
import chess
from . import engine, gamestate as gs


def _parse_move(board: chess.Board, raw: str) -> chess.Move | None:
    '''
    Parse a move from user input in uci format and return a chess.Move object if valid, otherwise None.
    '''
    text = raw.strip()
    for parser in (board.parse_san, chess.Move.from_uci):
        try:
            move = parser(text)
        except ValueError:
            continue
        if move in board.legal_moves:
            return move
    return None


def play(
    human_color: chess.Color = chess.WHITE,
    depth: int = 4,
    fen: str = chess.STARTING_FEN,
) -> None:
    '''
    Play a game against the chess engine in the terminal. The colour, depth of engine search and fen can be specified.
    '''
    state = gs.GameState.new_game_from_fen(fen)
    board = state.board

    while not board.is_game_over(claim_draw=True):
        print("\n" + str(board))
        print(f"Turn: {'White' if board.turn == chess.WHITE else 'Black'} | FEN: {board.fen()}")

        # human turn
        if board.turn == human_color:
            while True:
                raw = input("Your move (UCI like e2e4 or SAN like Nf3, 'q' to quit): ").strip()
                if raw.lower() in {"q", "quit", "exit"}:
                    return
                move = _parse_move(board, raw)
                if move is not None:
                    board.push(move)
                    break
                print("Illegal or unrecognized move.")
        else:
            # engine turn
            move, score, stats = engine.search_root(state, depth=depth)
            if move is None:
                break
            san = board.san(move)
            board.push(move)
            print(
                f"Engine plays {san} ({move.uci()}) | score={score} | "
                f"nodes={stats.nodes} q_nodes={stats.q_nodes} cutoffs={stats.cutoffs}"
            )

    print("\n" + str(board))
    # claims an outcome, if a draw can be claimed, it does so, otherwise a win for either side.
    print("Game over:", board.result(claim_draw=True), board.outcome(claim_draw=True))


def main() -> None:
    parser = argparse.ArgumentParser(description="Play against the chess engine in the terminal.")
    parser.add_argument("--color", choices=["white", "black"], default="white")
    parser.add_argument("--depth", type=int, default=4)
    parser.add_argument("--fen", default=chess.STARTING_FEN)
    args = parser.parse_args()

    color = chess.WHITE if args.color == "white" else chess.BLACK
    play(human_color=color, depth=args.depth, fen=args.fen)


if __name__ == "__main__":
    main()