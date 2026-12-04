'Another pure FastHTML method, only dependency is python-fasthtml.'
import asyncio, random
from fasthtml.common import *
from starlette.responses import StreamingResponse

app, rt = fast_app(exts='sse4')

@rt
def index():
    return Titled("SSE Random Number Generator",
        Div("Random numbers coming...", hx_sse_connect="/number_stream"))

async def number_generator():
    "Generate a random number every second"
    while True:
        yield sse_message(Div(random.randint(1, 100)))
        await asyncio.sleep(1)

@rt
async def number_stream():
    "Send random numbers to all connected clients every second"
    return StreamingResponse(number_generator(), media_type="text/event-stream")

serve()
