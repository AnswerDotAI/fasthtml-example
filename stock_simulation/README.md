# Come back to a running calculation

How often will a shop run out of stock? Try three starting quantities against the same million months of synthetic demand. A separate Python process does the arithmetic while FastHTML serves the page.

## Run locally

Use Python 3.11+ with SQLite 3.35+. Activate a virtual environment in this directory and run the app.

```sh
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Open [the shop](http://127.0.0.1:8000/), select **300 units** and refresh. The result should show **494,056 of 1,000,000 months**. Select the same quantity again to reuse the result. Open a private window to start with a different session.

The calculation needs no account or network. The page loads HTMX from a CDN. If scripts are unavailable, use **Check again** or refresh the page.

## Where the job lives

- A normal form POST saves a pending row in `stock.db` before scheduling work. The session and stock level identify the row. A second POST for the same pending or finished calculation just redirects home.
- The pending `Section` polls its own URL. The FastHTML handler looks up the stock level in the current session. A final paragraph replaces the entire section, so polling stops.
- After a server restart, the app reschedules pending rows. A calculation can run twice if the server stops before saving its answer. Repeating this deterministic calculation is safe. Sending an email or charging a card would need different handling.

Run a **single web process** without auto-reload. Keep `.sesskey` and `stock.db` together to resume after a restart. If you change the simulation, stop the server and start with a fresh database so old results cannot be mistaken for new ones. This local demo has no login, queue capacity limit or cleanup policy.

## What if a separate service runs the calculation?

The [offline Python example for the same simulation](https://github.com/primitivesystemsdev/examples/blob/d1064f8d398d5456bd50f85f8347397d08fe196e/python/README.md#reproduce-the-lost-reply-offline) drops the submission reply after the service accepts the job. It uses a saved request key to recover the original run. Its shorter test covers the first 100,000 months, with 49,415 shortages at 300 units.
