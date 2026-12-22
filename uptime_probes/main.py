"""A FastHTML partial can also be a whole page. Try the filter with JS off."""

import csv
from pathlib import Path
from secrets import token_urlsafe
from statistics import median

from fasthtml.common import (
    H1,
    H2,
    A,
    Article,
    Div,
    FastHTML,
    Main,
    P,
    Small,
    Style,
    Title,
)
from starlette.responses import PlainTextResponse

with Path(__file__).with_name("traffic.csv").open(newline="") as f:
    events = list(csv.DictReader(f))

filters = {"all": "All traffic", "sample": "Users", "probe": "Probes"}
schedules = {"off": "No monitor", "300s": "Every 5 minutes", "30s": "Every 30 seconds"}
# This stateless sample never writes a session key to the application directory.
app = FastHTML(
    sess_cls=None,
    secret_key=token_urlsafe(32),
    hdrs=(
        Style("""
body { max-width: 48rem; margin: 6vh auto; padding: 0 1.2rem; font: 18px/1.5 system-ui;
       color: #143b39; background: #f3f6f4 }
h1 { line-height: 1.1; letter-spacing: -.035em }
h2 { margin: 0; font-size: 1.15rem }
article { background: white; border: 1px solid #ccdcd6; padding: 1.2rem; margin: .7rem 0;
          border-radius: .65rem }
article p { margin: .3rem 0 }
#choices { display:flex; flex-wrap:wrap; gap:.4rem; margin:1.5rem 0 }
#choices a { padding:.45rem .8rem; border:1px solid #166658; border-radius:99px;
             text-decoration:none; color:#166658 }
#choices a[aria-current=page] { background:#166658; color:white }
small { color:#536e66 }
"""),
    ),
)


def card(mode, path):
    rows = [r for r in events if r["mode"] == mode and (path == "all" or r["path"] == path)]
    users = sum(r["path"] == "sample" for r in rows)
    times = [float(r["elapsed_ms"]) for r in rows]
    latency = f"Median response time {median(times):.1f} ms" if times else "No observations"
    return Article(
        H2(schedules[mode]),
        P(f"{len(rows)} requests · {users} user calls · {len(rows) - users} probes"),
        Small(latency),
    )


def panel(path):
    links = []
    for key, label in filters.items():
        url = f"/?path={key}"
        links.append(
            A(
                label,
                href=url,
                hx_get=url,
                hx_target="#traffic",
                hx_swap="outerHTML",
                hx_push_url="true",
                aria_current="page" if path == key else None,
            )
        )
    return Div(
        Div(*links, id="choices"),
        *(card(mode, path) for mode in schedules),
        id="traffic",
        aria_live="polite",
    )


@app.get("/")
def index(path: str = "all", hx_request: bool = False):
    if path not in filters:
        return PlainTextResponse("Unknown path filter", status_code=400)
    if hx_request:
        return panel(path)
    title = "Who is calling the API?"
    return Title(title), Main(
        H1(title),
        P(
            "The same 15 user requests ran under each monitoring schedule. Filter the log to see which requests came from the monitor."
        ),
        panel(path),
        Small("Recorded FastAPI traffic · 3 rounds of 5 minutes per schedule"),
    )


@app.get("/ready")
def health():
    return PlainTextResponse("ok")
