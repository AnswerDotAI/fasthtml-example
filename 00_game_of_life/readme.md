# Game of Life in FastHTML

This project implements [Conway's Game of Life](https://en.wikipedia.org/wiki/Conway%27s_Game_of_Life) using FastHTML, showcasing real-time updates and multi-client synchronization through WebSockets.

![Game of Life Animation](gol.gif)

## Features

- Interactive Game of Life grid
- Real-time updates across multiple clients
- WebSocket integration for live synchronization
- Simple controls: Run, Pause, and Reset

## Live Demo

Try out the live version hosted on Railway: [Game of Life Demo](https://game-of-life-production-ed7f.up.railway.app/)

## Technology Stack

- [FastHTML](https://github.com/AnswerDotAI/fasthtml): A Python framework for building dynamic web applications
- WebSockets: For real-time communication between server and clients
- HTMX: For seamless client-side updates without full page reloads

## Implementation Highlights

Open the app locally in two tabs. Click Reset, then click three adjacent cells in a row near the middle of the grid. Both tabs show the same line. Click Run and watch it alternate between horizontal and vertical. This pattern is called a *blinker*. Here's how it works in [main.py](main.py).

### Game Logic

The server keeps a single 20 × 20 grid. Each cell is either alive (`1`) or dead (`0`). All cells change at once, so `update_grid` reads the old grid and builds a new one.

```python
def empty_grid(): return [[0]*20 for _ in range(20)]
game_state = {'running': False, 'grid': empty_grid()}

def update_grid(grid):
    def next_cell(x, y):
        neighbors = sum(row[max(0, x-1):x+2].count(1) for row in grid[max(0, y-1):y+2]) - grid[y][x]
        return int(neighbors == 3 or (neighbors == 2 and grid[y][x]))
    return [[next_cell(x, y) for x in range(len(row))] for y, row in enumerate(grid)]
```

The two slices select a 3 × 3 square, clipped at the edges of the grid. Subtracting `grid[y][x]` leaves just the live neighbours. With three live neighbours a cell will be alive. With two it stays as it was. Otherwise it dies.

In the blinker, the middle cell has two live neighbours and survives. Each end has only one and dies. The cells above and below the middle each have three and come to life.

### Grid Rendering and User Interaction

`Grid` renders each cell as a clickable `Div`. The row gives its `y` coordinate and the column gives its `x` coordinate.

```python
def Cell(x, y, alive):
    cls = 'cell alive' if alive else 'cell dead'
    return Div(cls=cls, hx_post='/update', hx_vals={'x': x, 'y': y}, hx_swap='none')

def Grid():
    cells = [Cell(x, y, alive) for y, row in enumerate(game_state['grid']) for x, alive in enumerate(row)]
    return Div(*cells, id='grid')

@rt
async def update(x: int, y: int):
    game_state['grid'][y][x] ^= 1
    await update_players()
```

On a click, HTMX posts the coordinates in `hx_vals` to `/update`. The handler flips the bit at that position with `^= 1`. The HTTP response reaches only the tab that sent the click. We use `hx_swap='none'` to leave that tab's HTML alone and let `update_players` send the new grid to every tab, including the one you clicked in.

### FastHTML and WebSocket Integration

The app enables the [HTMX WebSocket extension](https://github.com/bigskysoftware/htmx-extensions/blob/main/src/ws/README.md) with `exts='ws'`. In `Home`, `hx_ws_connect="/gol"` opens a WebSocket for each tab.

```python
players = set()

async def on_connect(ws): players.add(ws)
async def on_disconnect(ws): players.discard(ws)

@app.ws(conn=on_connect, disconn=on_disconnect)
async def gol(msg:str, send): pass
```

FastHTML calls `on_connect` and `on_disconnect` to keep the set of sockets up to date. The body of `gol` is empty because clicks arrive by HTTP. The server uses the sockets to send HTML back.

### Real-time Updates

```python
async def update_players():
    html = to_xml(Grid()(hx_swap_oob='true'))
    for ws in players.copy():
        try: await ws.send_text(html)
        except (WebSocketDisconnect, RuntimeError): players.discard(ws)

@app.startup(bg=True)
async def background_task():
    while True:
        if game_state['running'] and players:
            game_state['grid'] = update_grid(game_state['grid'])
            await update_players()
        await asyncio.sleep(1.0)
```

`update_players` renders the grid once per broadcast. The extension applies the HTML as an out-of-band swap (`hx_swap_oob='true'`), replacing the element with the matching `grid` ID in each tab. A connection can close while a send is in progress, so the loop iterates over a copy of the set.

`@app.startup(bg=True)` starts the background task. Run and Pause switch `game_state['running']` on and off. The task advances the game once a second while it's running and at least one player is connected. Reset clears the grid and pauses the game.

## Running Locally

To run the app locally:

1. Clone the repository
2. Navigate to the project directory
3. Install dependencies (if any)
4. Run the following command: `uvicorn main:app --reload`
