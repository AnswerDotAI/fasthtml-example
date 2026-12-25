# FastHTML Todo App

This project implements a simple Todo list application using FastHTML, showcasing dynamic updates and database integration.

![Todo App Screenshot](todo_screenshot.png)

## Features

- Add, edit, and delete todo items
- Mark todos as complete
- Real-time updates without page reloads
- SQLite database integration

## Technology Stack

- [FastHTML](https://github.com/AnswerDotAI/fasthtml): A Python framework for building dynamic web applications
- HTMX: For seamless client-side updates without full page reloads
- SQLite: For persistent data storage

## Implementation Highlights

### App Setup and Database Integration

FastHTML makes it easy to set up a database-backed application:

```python
app,rt,todos,Todo = fast_app(
    'data/todos.db',
    hdrs=[Style(':root { --pico-font-size: 100%; }')],
    id=int, task=str, done=bool, pk='id')
```

`fast_app` returns the app, its route decorator, the `items` table and a dataclass for its rows. The input field and the column both use the name `task`. To name a column `title`, put it inside `tbls=` as in [todos1](../todos1/main.py). At the top level, `title` sets the page title.

You can also set up the same table with [Fastlite](https://github.com/AnswerDotAI/fastlite):

```python
from fastlite import database
app = FastHTML(hdrs=[Style(':root { --pico-font-size: 100%; }')])
rt = app.route
db = database('data/todos.db')
todos = db.t['items']
todos.create(id=int, task=str, done=bool, pk='id', transform=True)
Todo = todos.dataclass()
```

### Todo Item Rendering

Each todo item is rendered as an HTML component:

```python
@patch
def __ft__(self:Todo):
    ashow = AX(self.task, retr.to(id=self.id), id_curr)
    aedit = AX('edit',     edit.to(id=self.id), id_curr)
    dt = ' ✅' if self.done else ''
    return Li(ashow, dt, ' | ', aedit, id=tid(self.id))
```

FastHTML calls `Todo.__ft__` when it renders a row. The `@patch` decorator adds this method to the generated class.

### Adding New Todos

Here is how we setup the form for adding new todos:

```python
def mk_input(**kw): return Input(id="new-task", name="task", placeholder="New Todo", required=True, **kw)

@rt
def index():
    add = Form(Group(mk_input(), Button("Add")),
               hx_post=create, target_id='todo-list', hx_swap="beforeend")
    card = Card(Ul(*todos(), id='todo-list'),
                header=add, footer=Div(id=id_curr)),
    title = 'Todo list'
    return Title(title), Main(H1(title), card, cls='container')
```

This creates an input field and "Add" button, which uses HTMX to post new todos without a page reload.

### Editing Todos

Editing a todo item is handled by this route which takes the todo's id as a parameter:

```python
@rt
def edit(id:int):
    res = Form(Group(Input(id="task"), Button("Save")),
        Hidden(id="id"), CheckboxX(id="done", label='Done'),
        hx_post=replace, hx_swap="outerHTML", target_id=tid(id), id="edit")
    return fill_form(res, todos.get(id))
```

This allows us to dynamically fill the form with the todo's current data, allowing for easy editing.
**TIP:** What happens when `hx_swap="outerHTML"` is removed?  
**Answer:** When `hx_swap="outerHTML"` is omitted, the default behavior is to replace only the inner HTML of the target element. This results in a nested structure `<li><li>...</li></li>` instead of replacing the entire list item. Using `hx_swap="outerHTML"` ensures that the target element itself is replaced, preventing such nesting issues

### Deleting Todos

Similarly, we delete todos via a `remove` route taking the todo's id:

```python
@rt
def remove(id:int):
    todos.delete(id)
    return clear(id_curr)
```

## Running Locally

To run the app locally:

1. Clone the repository
2. Navigate to the project directory
3. Install dependencies (if any)
4. Run the following command: `python main.py`

