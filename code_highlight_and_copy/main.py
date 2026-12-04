from fasthtml.common import *
from fasthtml.pico import *

app = FastHTML(hdrs=(picolink, MarkdownJS(), HighlightJS()))
rt = app.route

@rt
def index():
    title = 'Code Snippet Example'
    code_text = open(__file__, 'r').read()
    md = Div(f"""### Usage:
```python
{code_text}
```""", cls='marked')
    return Title(title), Main(H1(title), md, cls='container')

if __name__ == '__main__': uvicorn.run("main:app", host='0.0.0.0', port=8000, reload=True)

