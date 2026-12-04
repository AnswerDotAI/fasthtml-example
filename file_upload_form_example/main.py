from fasthtml.common import *
from fasthtml.pico import *

app = FastHTML(hdrs=(picolink,))
rt = app.route

@rt
def index():
    add = Form(Group(Input(id="myFile", type="file"), Button("Add")),
        hx_post="/upload", target_id='todo-list', hx_swap="beforeend")
    card = Div(id='todo-list')
    title = 'File Upload Example'
    return Title(title), Main(H1(title), add, card, cls='container')

@rt
async def upload(myFile:UploadFile):
    print(myFile)
    contents = await myFile.read()
    print(contents)
    return "ok"

serve()

