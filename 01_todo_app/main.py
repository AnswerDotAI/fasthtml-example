from fasthtml.common import *
from fasthtml.pico import *

app,rt,todos,Todo = fast_app('data/todos.db', hdrs=[Style(':root { --pico-font-size: 100%; }')], id=int, task=str, done=bool, pk='id')

id_curr = 'current-todo'
def tid(id): return f'todo-{id}'

@patch
def __ft__(self:Todo):
    ashow = AX(self.task, retr.to(id=self.id), id_curr)
    aedit = AX('edit',    edit.to(id=self.id), id_curr)
    dt = ' ✅' if self.done else ''
    return Li(ashow, dt, ' | ', aedit, id=tid(self.id))

def mk_input(**kw): return Input(id="new-task", name="task", placeholder="New Todo", required=True, **kw)

@rt
def index():
    add = Form(Group(mk_input(), Button("Add")),
        hx_post=create, target_id='todo-list', hx_swap="beforeend")
    card = Card(Ul(*todos(), id='todo-list'), header=add, footer=Div(id=id_curr)),
    title = 'Todo list'
    return Title(title), Main(H1(title), card, cls='container')

@rt
def remove(id:int):
    todos.delete(id)
    return clear(id_curr)

@rt
def create(todo:Todo): return todos.insert(todo), mk_input(hx_swap_oob='true')

@rt
def edit(id:int):
    res = Form(Group(Input(id="task"), Button("Save")),
        Hidden(id="id"), CheckboxX(id="done", label='Done'),
        hx_post=replace, hx_swap="outerHTML", target_id=tid(id), id="edit")
    return fill_form(res, todos.get(id))

@rt
def replace(todo: Todo): return todos.upsert(todo), clear(id_curr)

@rt
def retr(id:int):
    todo = todos.get(id)
    btn = Button('delete', hx_post=remove.to(id=todo.id), target_id=tid(todo.id), hx_swap="outerHTML swapEmpty:true")
    return Div(Div(todo.task), btn)

serve()
