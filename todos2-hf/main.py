from fasthtml.common import *
from fasthtml.pico import *
from fasthtml_hf import setup_hf_backup

def tid(id): return f'todo-{id}'
def lookup_user(u,p):
    try: user = users[u]
    except NotFoundError: user = users.insert(name=u, pwd=p)
    return user.pwd==p

authmw = user_pwd_auth(lookup_user, skip=[r'/favicon\.ico', r'/static/.*', r'.*\.css'])
def before(auth): todos.xtra(name=auth)

app,rt,(users,User),(todos,Todo) = fast_app('data/utodos.db', middleware=authmw, before=before, users=dict(name=str, pwd=str, pk='name'),
    todos=dict(id=int, title=str, done=bool, name=str, details=str, priority=int, pk='id'))

@patch
def __ft__(self:Todo):
    ashow = AX(self.title, retr.to(id=self.id), 'current-todo')
    aedit = AX('edit',     edit.to(id=self.id), 'current-todo')
    dt = ' (done)' if self.done else ''
    return Li(ashow, dt, ' | ', aedit, id=tid(self.id))

def mk_input(**kw): return Input(id="new-title", name="title", placeholder="New Todo", **kw)
def clr_details(): return Div(hx_swap_oob='innerHTML', id='current-todo')

@rt
def index(request, auth):
    add = Form(Group(mk_input(), Button("Add")),
        hx_post=create, target_id='todo-list', hx_swap="beforeend")
    card = Card(Ul(*todos(), id='todo-list'), header=add, footer=Div(id='current-todo')),
    title = 'Todo list'
    top = Grid(
        H1(f"{auth}'s {title}"),
        Div(A('logout', href=basic_logout(request), target="_blank"), style='text-align: right'))
    return Title(title), Main(top, card, cls='container')

@rt
def remove(id:int):
    todos.delete(id)
    return clr_details()

@rt
def create(todo:Todo): return todos.insert(todo), mk_input(hx_swap_oob='true')

@rt
def edit(id:int):
    res = Form(Group(Input(id="title"), Button("Save")),
        Hidden(id="id"), CheckboxX(id="done", label='Done'),
        hx_post=replace, target_id=tid(id), id="edit")
    return fill_form(res, todos[id])

@rt
def replace(todo: Todo): return todos.upsert(todo), clr_details()

@rt
def retr(id:int):
    todo = todos[id]
    btn = Button('delete', hx_post=remove.to(id=todo.id), target_id=tid(todo.id), hx_swap="outerHTML swapEmpty:true")
    return Div(Div(todo.title), btn)

setup_hf_backup(app)
serve()
