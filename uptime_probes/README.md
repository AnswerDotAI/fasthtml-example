# Filter a request log with FastHTML

Why did an API that served 15 user requests log 45 calls? In this sample, an uptime monitor made the other 30. Select **Users** or **Probes** to separate them and recalculate the median response time for each group.

## Run locally

From this directory, use Python 3.13 and a virtual environment.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn main:app --port 8000
```

Open [the app](http://127.0.0.1:8000/) and try the filters. Reload [the probes view](http://127.0.0.1:8000/?path=probe) directly. The selected filter survives a reload, and the first card shows “No observations” because the unmonitored service received no probes.

## One route, two responses

Each link uses the same URL for `href` and `hx-get`. A normal GET returns the full page. For a request with the `HX-Request` header, FastHTML supplies `hx_request` to the route and the handler returns just the traffic panel. The replacement includes its own controls and uses the same ID. Try both responses in a second terminal.

```sh
curl 'http://127.0.0.1:8000/?path=probe'
curl -H 'HX-Request: true' 'http://127.0.0.1:8000/?path=probe'
```

The filter lives in the URL. The app reads a small CSV once at startup and keeps no per-user state. It disables session middleware and supplies an in-memory key so FastHTML can start from a read-only directory. If you add persistent sessions, configure a stable signing key outside the source code.

Run `python -m unittest` in this directory to check both response types, including the empty group and an invalid filter.

## Data

The 78 rows come from [Gregale’s FastAPI monitoring study](https://gregale.dev/research/uptime-probes-2026-12-17). The contributor is a Gregale co-founder. The log contains only synthetic traffic. FastHTML displays the recorded measurements. Running this example makes no monitoring requests.

- `mode` identifies the monitoring interval in seconds or `off`.
- `path` separates simulated user calls (`sample`) from monitor calls (`probe`).
- `elapsed_ms` records the client’s elapsed time in milliseconds.
