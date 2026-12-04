from fasthtml.common import *
from fastcore.utils import *
from fastcore.xml import to_xml
from starlette.endpoints import WebSocketEndpoint
from starlette.routing import WebSocketRoute

import chess, chess.svg

cboard = chess.Board()
# move e2e4
cboard.push_san('e4')
cboard.push_san('e5')
css = Style(
    '''\
    #chess-board { display: grid; grid-template-columns: repeat(8, 64px); grid-template-rows: repeat(8, 64px);gap: 1px; }
    .board-cell { width: 64px; height: 64px; border: 1px solid black; }
    .black { background-color: grey; }
    .white { background-color: white; }
    .active { background-color: green; }
    ''')
# Flexbox CSS (http://flexboxgrid.com/)
gridlink = Link(rel="stylesheet", href="https://cdnjs.cloudflare.com/ajax/libs/flexboxgrid/6.3.1/flexboxgrid.min.css", type="text/css")
app = FastHTML(hdrs=(gridlink, css), exts='ws')
rt = app.route

player_queue = []
class WS(WebSocketEndpoint):
    encoding = 'text'

    async def on_connect(self, websocket):
        global player_queue
        player_queue.append(websocket)
        await websocket.accept()
        print(f'There are {len(player_queue)} players in the queue')
        await websocket.send_text("<div id='user-message' hx-swap-oob='true'>Hello, you connected!</div>")
        if len(player_queue) == 2:
            await player_queue[0].send_text("<div id='user-message' hx-swap-oob='true'>Opponent joined! Let the game begin!</div>")
            await player_queue[1].send_text("<div id='user-message' hx-swap-oob='true'>You joined! Let the game begin!</div>")

    async def on_receive(self, websocket, data): await websocket.send_text("hi")

    async def on_disconnect(self, websocket, close_code):
        global player_queue
        player_queue.remove(websocket)
        for player in player_queue: await player.send_text("<div id='user-message' hx-swap-oob='true'>Opponent disconnected!</div>")

app.routes.append(WebSocketRoute('/chess', WS))

ROWS = '87654321'
COLS = 'abcdefgh'
def _square(row, col, lmoves, selected):
    pos = f"{col}{row}"
    color = 'active' if pos in lmoves else ("black" if (ROWS.index(row) + COLS.index(col)) % 2 == 0 else "white")
    cls = f"board-cell {color}{' selected' if pos == selected else ''}"
    if piece := cboard.piece_at(chess.parse_square(pos)):
        return Div(NotStr(chess.svg.piece(piece)), id=pos, cls=cls, hx_post="/select", hx_vals={'col': col, 'row': row},
            hx_swap='outerHTML', hx_target='#chess-board', hx_trigger='click')
    if selected:
        move = f'{selected}{pos}'
        print(move)
        if chess.Move.from_uci(move) in cboard.legal_moves:
            return Div(id=pos, cls=cls, hx_put="/move", hx_vals={'move': move},
                hx_swap='outerHTML', hx_target='#chess-board', hx_trigger='click')
    return Div(id=pos, cls=cls)

def Board(lmoves: list[str] = [], selected: str = ''):
    rows = [Div(*[_square(r, c, lmoves, selected) for c in COLS], cls="board-row") for r in ROWS]
    return Div(*rows, id="chess-board")

def Home():
    return Div(
        Div('Hello, still waiting on an opponent!', id='user-message'),
        Board(),
        hx_ws_connect="/chess")

@rt("/")
def get(): return Home()

@rt('/select')
async def post(col: str, row: str):
    global cboards
    lmoves = []
    for m in cboard.legal_moves:
        if str(m).startswith(f'{col}{row}'): lmoves.append(str(m)[2:])
    return Board(lmoves=lmoves, selected=f'{col}{row}')

@rt('/move')
async def put(move: str):
    global cboards
    cboard.push_san(move)
    for player in player_queue: await player.send_text(to_xml(Board()(hx_swap_oob='true')))
