# Simple-Chess-engine
A simple chess engine that looksahead some number of moves and tries to beat the player

Engine can be played against on terminal with command:
.venv/bin/python -m src.project.play_game --color [white or black, default white] --depth [desired depth, integer, default 4] --fen [fen for starting board, default is starting position]
Doesn't yet recognise repetition as a specific decision