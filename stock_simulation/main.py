"""A stock simulation you can leave and come back to."""

import sqlite3
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from multiprocessing import get_context
from secrets import token_hex

from fasthtml.common import A, Button, FastHTML, Form, H1, HttpHeader, Main, P, Section, Title
from starlette.responses import RedirectResponse, Response

STOCKS = (275, 300, 325)
MONTHS = 1_000_000
no_store = HttpHeader('Cache-Control', 'no-store')


def simulate(stock):
    # The same synthetic demand for every comparison, even after a restart.
    seed, stockouts = 41, 0
    for _ in range(MONTHS):
        demand = 0
        for _ in range(30):
            seed = seed * 48271 % 2147483647
            demand += seed * 21 // 2147483647
        stockouts += demand > stock
    return stockouts


def query(sql, args=()):
    with closing(sqlite3.connect('stock.db')) as db, db:
        return db.execute(sql, args).fetchall()


def schedule(owner, stock):
    def save(count):
        state = 'failed' if count is None else 'done'
        query('UPDATE jobs SET state=?, count=? WHERE owner=? AND stock=?',
              (state, count, owner, stock))

    try:
        future = app.state.pool.submit(simulate, stock)
    except RuntimeError:  # A broken process pool needs a server restart.
        save(None)
    else:
        future.add_done_callback(lambda f: save(None if f.exception() else f.result()))


async def lifespan(app):
    query('''CREATE TABLE IF NOT EXISTS jobs (
             owner TEXT, stock INTEGER, state TEXT, count INTEGER,
             PRIMARY KEY (owner, stock))''')
    # Run one web process. Only this startup hook recovers unfinished work.
    with ProcessPoolExecutor(max_workers=1, mp_context=get_context('spawn')) as app.state.pool:
        for owner, stock in query("SELECT owner, stock FROM jobs WHERE state='pending'"):
            schedule(owner, stock)
        yield


app = FastHTML(lifespan=lifespan, session_cookie='shop', htmx4=False, surreal=False)


def panel(stock, state, count):
    if state == 'pending':
        return Section(P(f'Simulating {stock} units…'), A('Check again', href='/'),
                       hx_get=f'/status/{stock}', hx_trigger='every 1s', hx_swap='outerHTML')
    if state == 'failed':
        return P(f'Simulation failed for {stock} units. Restart the server and select it again.')
    return P(f'{stock} units ran out in {count:,} of {MONTHS:,} months.')


@app.get('/')
def home(session):
    owner = session.setdefault('owner', token_hex(16))
    jobs = query('SELECT stock, state, count FROM jobs WHERE owner=? ORDER BY stock', (owner,))
    buttons = [Button(f'{n} units', name='stock', value=str(n)) for n in STOCKS]
    return no_store, Title('Stock simulation'), Main(
        H1('How often will the shop run out?'),
        P('Pick a starting stock for each simulated month. Come back here to see the results.'),
        Form(*buttons, method='post', action='/simulate'),
        *[panel(*row) for row in jobs])


@app.post('/simulate')
def start(stock: int, session):
    owner = session.get('owner')
    if not owner or stock not in STOCKS:
        return Response('Choose a stock level on the home page.', status_code=400)
    # Commit before scheduling. A second click on a pending or completed job returns no row.
    claimed = query("""INSERT INTO jobs VALUES (?, ?, 'pending', NULL)
                       ON CONFLICT(owner, stock) DO UPDATE SET state='pending'
                       WHERE state='failed' RETURNING stock""", (owner, stock))
    if claimed:
        schedule(owner, stock)
    return RedirectResponse('/', status_code=303)


@app.get('/status/{stock}')
def status(stock: int, session):
    if stock not in STOCKS:
        return Response(status_code=404)
    rows = query('SELECT stock, state, count FROM jobs WHERE owner=? AND stock=?',
                 (session.get('owner'), stock))
    if not rows:
        return no_store, P('No simulation here. ', A('Back to the shop', href='/'))
    return no_store, panel(*rows[0])
