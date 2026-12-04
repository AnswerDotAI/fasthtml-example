'Pure FastHTML method, only dependency is python-fasthtml.'
import asyncio
from datetime import datetime
from fasthtml.common import *
from starlette.responses import StreamingResponse

app, rt = fast_app(exts='sse4')

@rt
def index(): return Titled("SSE Clock", P("XX:XX", hx_sse_connect="/time_sender"))

async def time_generator():
    while True:
        yield sse_message(P(datetime.now().strftime('%H:%M:%S')))
        await asyncio.sleep(1)

@rt
async def time_sender():
    "Send time to all connected clients every second"
    return StreamingResponse(time_generator(), media_type="text/event-stream")

serve()
