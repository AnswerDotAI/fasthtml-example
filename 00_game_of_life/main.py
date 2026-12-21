from fasthtml.common import *
from fasthtml.pico import *
import asyncio, sys

if __name__ == "__main__": sys.exit("Run this app with `uvicorn main:app`")

css = Style('''
    body, html { height: 100%; margin: 0; }
    body { display: flex; flex-direction: column; }
    main { flex: 1 0 auto; }
    footer { flex-shrink: 0; padding: 10px; text-align: center; background-color: #333; color: white; }
    footer a { color: #9cf; }
    #grid { display: grid; grid-template-columns: repeat(20, 20px); grid-template-rows: repeat(20, 20px);gap: 1px; }
    .cell { width: 20px; height: 20px; border: 1px solid black; }
    .alive { background-color: green; }
    .dead { background-color: white; }
''')
gridlink = Link(rel="stylesheet", href="https://cdnjs.cloudflare.com/ajax/libs/flexboxgrid/6.3.1/flexboxgrid.min.css", type="text/css")
app = FastHTML(hdrs=(picolink, gridlink, css), exts='ws')
rt = app.route

def empty_grid(): return [[0]*20 for _ in range(20)]
game_state = {'running': False, 'grid': empty_grid()}

def update_grid(grid):
    def next_cell(x, y):
        neighbors = sum(row[max(0, x-1):x+2].count(1) for row in grid[max(0, y-1):y+2]) - grid[y][x]
        return int(neighbors == 3 or (neighbors == 2 and grid[y][x]))
    return [[next_cell(x, y) for x in range(len(row))] for y, row in enumerate(grid)]

def Cell(x, y, alive):
    cls = 'cell alive' if alive else 'cell dead'
    return Div(cls=cls, hx_post='/update', hx_vals={'x': x, 'y': y}, hx_swap='none')

def Grid():
    cells = [Cell(x, y, alive) for y, row in enumerate(game_state['grid']) for x, alive in enumerate(row)]
    return Div(*cells, id='grid')

def Home():
    gol = Div(Grid(), id='gol', cls='row center-xs')
    controls = [Button(name.title(), id=name, cls='col-xs-2', hx_post=f'/{name}', hx_swap='none') for name in ('run', 'pause', 'reset')]
    main = Main(gol, Div(*controls, cls='row center-xs'), hx_ws_connect="/gol")
    footer = Footer(P('Made by Nathan Cooper. Check out the code', AX('here', href='https://github.com/AnswerDotAI/fasthtml-example/tree/main/00_game_of_life', target='_blank')))
    return Title('Game of Life'), main, footer

@rt
def index(): return Home()

players = set()

async def update_players():
    html = to_xml(Grid()(hx_swap_oob='true'))
    for ws in players.copy():
        try: await ws.send_text(html)
        except (WebSocketDisconnect, RuntimeError): players.discard(ws)

async def on_connect(ws): players.add(ws)
async def on_disconnect(ws): players.discard(ws)

@app.ws(conn=on_connect, disconn=on_disconnect)
async def gol(msg:str, send): pass

@app.startup(bg=True)
async def background_task():
    while True:
        if game_state['running'] and players:
            game_state['grid'] = update_grid(game_state['grid'])
            await update_players()
        await asyncio.sleep(1.0)

@rt
async def update(x: int, y: int):
    game_state['grid'][y][x] ^= 1
    await update_players()

@rt
async def run():
    game_state['running'] = True
    await update_players()

@rt
async def reset():
    game_state['grid'] = empty_grid()
    game_state['running'] = False
    await update_players()

@rt
async def pause():
    game_state['running'] = False
    await update_players()
