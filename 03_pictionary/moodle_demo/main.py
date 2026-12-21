from fasthtml.common import *
from fastlite import database
from collections import OrderedDict, defaultdict
import threading, time, sys, pathlib, random, uuid, base64
from PIL import Image as PILImage
from PIL import ImageDraw, ImageFont
import pandas as pd

# Settings
max_concurrent_games = 3
game_max_duration = 30
thread_debug = False
domain = "https://moodle-game.com"

# Wordlist
words = ['lips', 'caterpillar', 'ants', 'jellyfish', 'cupcake', 'seashell', 'grass', 'island', 'coat', 'bee',
    'eye', 'lion', 'car', 'bus', 'boy', 'knee', 'bathroom', 'ball', 'jacket', 'flag', 'snowflake', 'football',
    'grapes', 'bumblebee', 'music', 'book', 'lemon', 'dragon', 'dream', 'eyes', 'balloon', 'triangle', 'sunglasses', 'zebra',
    'feet', 'ant', 'bed', 'rocket', 'river', 'candle', 'float', 'smile', 'alligator', 'bunny', 'plant', 'snake', 'bird', 'duck',
    'kitten', 'earth', 'starfish', 'ear', 'monkey', 'lollipop', 'sun', 'branch', 'blanket', 'orange', 'carrot', 'cube', 'dinosaur',
    'hippo', 'candy', 'jail', 'cow', 'drum', 'hamburger', 'hat', 'light', 'inchworm', 'snail', 'cat', 'shirt', 'nose', 'alive',
    'person', 'jar', 'tail', 'motorcycle', 'whale', 'zigzag', 'suitcase', 'backpack', 'feather', 'line', 'mitten', 'woman', 'robot',
    'cheese', 'chimney', 'comb', 'egg', 'worm', 'zoo', 'pizza', 'fly', 'pen', 'coin', 'apple', 'baseball', 'oval', 'skateboard', 'frog',
    'spoon', 'horse', 'beach', 'slide', 'ladybug', 'window', 'rabbit', 'helicopter', 'desk', 'head', 'leg', 'crayon', 'clock', 'boat',
    'diamond', 'bug', 'ears', 'box', 'face', 'night', 'square', 'pie', 'bear', 'finger', 'banana', 'mouth', 'nail', 'cherry', 'bike',
    'broom', 'fire', 'sea', 'beak', 'baby', 'bowl', 'popsicle', 'lamp', 'blocks', 'bark', 'elephant', 'spider', 'rock', 'purse', 'leaf',
    'ship', 'shoe', 'kite', 'mountains', 'moon', 'table', 'rain', 'sheep', 'curl', 'daisy', 'snowman', 'train', 'legs', 'swing', 'mountain',
    'cup', 'truck', 'flower', 'glasses', 'crab', 'owl', 'ring', 'love', 'lizard', 'door', 'heart', 'button', 'giraffe', 'chicken',
    'chair', 'bridge', 'key', 'neck', 'ghost', 'computer', 'bow', 'bread', 'corn', 'water', 'angel', 'fork', 'bone', 'candy', 'roof',
    'underwear', 'drum', 'spider', 'shoe', 'smile', 'cup', 'hat', 'bird', 'kite', 'snowman', 'doll', 'skateboard', 'sleep', 'sad',
    'butterfly', 'elephant', 'ocean', 'book', 'egg', 'house', 'dog', 'ball', 'star', 'shirt', 'cookie', 'fish', 'bed', 'phone', 'airplane', 'nose',
    'apple', 'sun', 'sandwich', 'cherry', 'bubble', 'moon', 'snow', 'rocket', 'cliff', 'stingray', 'horse', 'sack', 'paper', 'drumstick', 'teapot',
    'plug', 'button', 'cave', 'crumb', 'children', 'bib', 'panda', 'unite', 'eel', 'cocoon', 'cook', 'city', 'stove', 'apologize', 'maze',
    'sunset', 'step', 'organ', 'jump', 'ribbon', 'pizza', 'pop', 'tape', 'pot', 'table', 'calendar',
    'squirrel', 'letter', 'coconut', 'napkin', 'hero', 'newborn', 'doghouse', 'baby', 'turkey', 'cheetah', 'sidekick',
    'cucumber', 'crust', 'sunglasses', 'computer', 'scar', 'stick', 'grill', 'rat', 'teacher', 'farm', 'tusk',
    'lung', 'lock', 'refrigerator', 'ambulance', 'ship', 'harmonica', 'soda', 'eagle', 'rainstorm', 'hoof', 'fern',
    'platypus', 'pitchfork', 'pinecone', 'pencil', 'parent','trombone', 'midnight', 'sap', 'pharaoh','panda']

# App
def before(session):
  if not 'sid' in session: session['sid'] = str(uuid.uuid4())
bware = Beforeware(before, skip=[r'/favicon\.ico', r'/static/.*', r'.*\.css', '/data/images/.*'])
css = Style(open('multiplayer.css').read(), type="text/css", rel="stylesheet")
js = Script(open('multiplayer.js').read())
confetti = Script(src="https://cdn.jsdelivr.net/npm/canvas-confetti@1.9.3/dist/confetti.browser.min.js")
sakura = Style(open('modified_sakura.css').read(), type="text/css", rel="stylesheet")
app = FastHTML(hdrs=[sakura, css, js, confetti, MarkdownJS()], before=bware)
rt = app.route
app.static_route_exts()

# Set up the database with the tables we need
db = database('data/moodle.db')
games, guesses, drawings = db.t.games, db.t.guesses, db.t.drawings
if games not in db.t:
    games.create(id=int, word=str, player=str, last_drawing=float, start_time=float, end_time=float,
        player_name=str, game_gif=str, approved=bool, pk='id')
    guesses.create(id=int, drawing_fn=int, game=int, guess=str, guesser=str, word=str, correct=bool, pk='id')
    drawings.create(id=int, fn=str, game=int, time=float, pk='id')
Game, Guess, Drawing = games.dataclass(), guesses.dataclass(), drawings.dataclass()
db_lock = threading.Lock() # Since we're multi-threading here
pathlib.Path('data/images').mkdir(parents=True, exist_ok=True)

# Player and game management
player_queue = OrderedDict()
active_games = {}
recent_guesses = defaultdict(list)

def _active_games():
    with db_lock: return list(active_games.values())

# ROUTES #

def Navbar():
    navbar_script = Script("""
    document.querySelector('.navbar-toggle').addEventListener('click', function() {
        const navbarLinks = document.querySelector('.navbar-links');
        navbarLinks.classList.toggle('active');

        // Toggle aria-expanded attribute
        const expanded = this.getAttribute('aria-expanded') === 'true' || false;
        this.setAttribute('aria-expanded', !expanded);
    });
    """, type='text/javascript')

    nav = Nav(
        Div(
            Div(
                A('Moodle', href='/'),
                cls='navbar-title'),
            Div(
                A('Gallery', href='/gallery') ,
                A('Leaderboard', href='/leaderboard'),
                A('Stats', href='/stats'),
                A('About', href='/about'),
                cls='navbar-links'),
            cls='navbar-content'),
        Button("☰",
            aria_label='Toggle Navigation',
            cls='navbar-toggle'),
        Div(id="endgame"), # Hidden div for endgame redirect
        cls='navbar')

    return Div(nav, navbar_script, cls='navbar-container')

@rt
def index(session):
  return Title("Moodle"), Body(
      Navbar(),
      Div( # Most of the action is in the active area
          active_area(session),
          cls='content'))

@rt
def active_area(session, last_game_id:int=None):
    sid = session['sid']
    with db_lock:
        now = time.time()
        for player in list(player_queue):
            if now - player_queue[player] > 60: del player_queue[player]
        if sid in player_queue: player_queue[sid] = now
        while player_queue and len(active_games) < max_concurrent_games:
            player, _ = player_queue.popitem(last=False)
            active_games[player] = games.insert(Game(word=random.choice(words), player=player, start_time=now))
        active_game = active_games.get(sid)
        waiting, current = list(player_queue), list(active_games.values())
    if active_game:
        return Div(
            H2("Now Drawing: " + active_game.word, id="active-header"),
            P("Draw as best you can in the time remaining!", id="active-subheader"),
            Div(
                countdown(active_game.start_time),
                Div("NO GUESSES YET", id="latest-guess", cls="actitem latestguess",
                    style="border: 10px solid #4CAF50; width: 350px;"),
                Canvas(id="drawingCanvas", width="512", height="512", cls='actitem canvas'), # TODO style this
                Div(Div(B("Recent guesses:"), cls="guess", style="margin-bottom: 0.5rem;"),
                    Div(id="guess-area",
                        hx_trigger="every 0.3s", hx_get="/get_recent_guesses",
                        hx_target="#guess-area", hx_swap="afterbegin"),
                    style="border: 10px solid #FF4136; height: 512px; width: 350px; overflow-y: auto; text-align: left;",
                    cls="actitem guessarea"),
                cls="actcontainer"),
            id="active-area")

    if sid in waiting:
        pos = waiting.index(sid)
        remaining = sorted(game_max_duration + g.start_time - time.time() for g in current)
        estimate = int(remaining[pos]) if pos+1 < max_concurrent_games else game_max_duration * len(waiting) / max_concurrent_games
        return Div(
            P("Game(s) full. You have been added to the queue."),
            P(f"You are #{pos+1} in the queue."),
            P(f'There are {len(waiting)} players in the queue in total.'),
            P(f"Estimated wait time:{estimate} seconds."),
            hx_trigger="every 1s", hx_get="/active_area",
            hx_target="#active-area", hx_swap="outerHTML",
            id="active-area")

    # show previous games info if they've just played ("Play Again")
    btn_style = "width:300px; margin: 0.5rem;"
    if last_game_id is not None:
        game = games[last_game_id]
        return Div(
            P(""),
            P(f"Game {last_game_id} finished in {game.end_time - game.start_time:.2f} seconds."),
            Div(
                Div(nickname_form(session, game), id='nickname-area'),
                A(Button("View game summary",  style=btn_style), href=f"/game_summary?game_id={last_game_id}",
                    style="border-bottom: 0px;"),
                Form(Button("Play Again!",type="submit", style=btn_style), hx_post="/join",
                    hx_target="#active-area",hx_swap="outerHTML"),
                style="display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%;"),
            id="active-area")

    # If they're not in an active game or the queue, show the start game button
    intro = P("Welcome to Moodle!", "Put your drawing skills to the test while a team of AI models try to guess your word.",
        style="max-width: 600px; margin: 0 auto; text-align: center;")
    return Div(Br(), intro, Br(),
        P("Are you ready?"),
        Form(Button("Play Game!",type="submit"), hx_post="/join",
            hx_target="#active-area",hx_swap="outerHTML"),
        id="active-area")

@rt
def get_recent_guesses(session):
    if not (game := active_games.get(session['sid'])): return ""
    with db_lock: pending = recent_guesses.pop(game.id, [])
    if not pending: return ""
    def row(g):
        text = f"{g.guesser}: {g.guess}" + (" (correct!)" if g.correct else "")
        return Div(P(text, style="margin-bottom: 0.5rem;"), cls="guess")
    gs = [row(g) for g in pending]
    if any(g.correct for g in pending):
        # Could make this a script that uses htmx.ajax in a Timeout instead of using a hidden div
        gs.append(Hidden("endgame", hx_get=f"/active_area?last_game_id={game.id}", hx_target="#active-area",
            hx_trigger="load delay:3s",hx_swap="outerHTML", id="endgame", hx_swap_oob="outerHTML"))
        end_game(game)
    return *gs, ""

# JS: Countdown timer that navigates to /end-game when time is up
def countdown(start_time):
  return Div(
      Div(
          Div(id='progress'),
          id='progress-bar'),
      P('Time left: -- seconds', id='time-left', hidden=True),
      Hidden(start_time, id="start-time"),
      Hidden(game_max_duration, id="game-max-duration"),
      # See script for countdown timer javascript
      id="countdown-container", cls="actitem countdown")

# Ends game (if one running for this player) - called from JavaScript when countdown ends
@rt
def endgame(session):
    if not (game := active_games.get(session['sid'])):
        # Usually here after the countdown ends
        return Div(Br(), P("You ran out of time!"),
            Form(Button("Play Again?",type="submit"), hx_post="/join",
                hx_target="#active-area",hx_swap="outerHTML"),
            id="active-area")

    end_game(game)

    # Replace active area
    return active_area(session, last_game_id=game.id)

def end_game(game):
    with db_lock:
        if active_games.get(game.player) is not game: return
        del active_games[game.player]
        recent_guesses.pop(game.id, None)
        game.end_time = time.time()
        games.update(id=game.id, end_time=game.end_time, approved=False)
    if game.last_drawing: _save_replay(game)

@threaded
def _save_replay(game):
    with db_lock:
        by_image = defaultdict(list)
        for g in guesses('game=?', [game.id]): by_image[g.drawing_fn].append(f"{g.guesser}: {g.guess}")
        if not by_image: return
        images = drawings('game=?', [game.id])

    font = ImageFont.truetype("font.ttf", 20)
    frames = []
    for img in images:
        lines = by_image.get(img.fn, [])
        last = img is images[-1]
        if not (lines or last): continue
        frame = PILImage.new('RGB', (840, 512), color='white')
        with PILImage.open(img.fn) as pic: frame.paste(pic.resize((512, 512)), (0, 0))
        draw = ImageDraw.Draw(frame)
        for i, text in enumerate(lines): draw.text((532, 10+i*30), text, font=font, fill='black')
        if lines: frames.append(frame)
        if last:
            draw.text((532, 10+len(lines)*30), "Word was: "+game.word, font=font, fill='black')
            frames.append(frame)

    gif_path = None
    if len(frames)>1:
        gif_path = f"data/images/game_{game.id}.gif"
        frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=1000, loop=0)
    with db_lock: games.update(id=game.id, game_gif=gif_path, approved=True)

# Get the image from a canvas and process it
@rt
def process_canvas(image: str, session):
    with db_lock:
        if not (game := active_games.get(session['sid'])): return {"active_game": "no"}
        fn = f"data/images/{uuid.uuid4()}.png"
        pathlib.Path(fn).write_bytes(image.file.read())
        drawing = drawings.insert(Drawing(fn=fn, game=game.id, time=time.time()))
        game.last_drawing = drawing.id
        games.update(id=game.id, last_drawing=drawing.id)
    return {'active_game': 'yes', 'latest_image': fn}

@rt
def join(session):
    sid = session['sid']
    with db_lock:
        if sid not in active_games: player_queue[sid] = time.time()
    return active_area(session)

def _fastest_games():
    return games(where="end_time IS NOT NULL AND end_time > strftime('%s', 'now', '-1 day') AND approved",
        order_by="(end_time - start_time) ASC", limit=10)
@rt
def leaderboard():
    def row(rank, game):
        return Tr(Td(str(rank)), Td(game.player_name or "Anonymous"), Td(game.word),
            Td(f"{game.end_time-game.start_time:.2f} seconds"), Td(A("View", href=f"/game_summary?game_id={game.id}")))
    rows = [row(i, game) for i,game in enumerate(_fastest_games(), 1)]

    table = Table(Thead(
        Tr(Th("Rank"), Th("Player"), Th("Word"), Th("Duration"),
            Th("Details"))),
        Tbody(*rows),
        cls="table table-striped table-hover")

    return Title("Leaderboard - Fastest Games"),  Navbar(),  Main(
        H1("Top 10 Fastest Games (past 24 hours):", style="text-align: left;"),
        table,
        A("Back to Home", href="/"),
        cls='container')

# Ask for nickname if relevant - shown in game summary and play again screen
def nickname_form(session, game):
    is_player = session['sid'] == game.player
    nickname_form = ""
    if is_player and not game.player_name:
        if 'nickname' in session:
            with db_lock:
                game.player_name = session['nickname']
                games.update(id=game.id, player_name=game.player_name)
        else: # need a nickname from them
            if game in _fastest_games():
                nickname_form = Div(
                    P("You're in the top 10! Set a nickname for the leaderboard:"),
                    Form(Input(type="text",name="nickname", placeholder="Enter your nickname"),
                        Input(type="submit", value="Save Nickname"),
                        hx_post=save_nickname.to(game_id=game.id),
                        hx_target="#nickname-area"))
    return nickname_form

@rt
def game_summary(game_id: int, session):
    game = games[game_id]
    is_player = session['sid'] == game.player
    gif = Img(src=f"/{game.game_gif}", width=840, height=512) if game.game_gif else ""
    gs = [Li(f"{guess.guesser} guessed: {guess.guess}" + (" (correct!)" if guess.guess == game.word else "")) for guess in guesses(where=f'game={game_id}')]
    # Create Twitter share button if the player is viewing their own game
    twitter_share = ""
    if is_player and game.end_time:
        share_text = f"I just drew '{game.word}' in {game.end_time - game.start_time:.2f} seconds on Moodle! Can you beat my time?"
        share_url = domain + f"/game_summary?game_id={game_id}"
        twitter_url = f"https://twitter.com/intent/tweet?text={share_text}&url={share_url}"
        twitter_share = Div(
            P("Show off your prowess on X/Twitter:"),
            A(Button("Share Game"),
                href=twitter_url,
                target="_blank",
                cls="btn btn-primary twitter-share-button"),
            P(""),)
    content = [
        H3(f"Game {game_id} Summary"),
        P(f"Word: {game.word}"),
        P(f"Game duration: {game.end_time - game.start_time:.2f} seconds") if game.end_time else P("Game still active."),
        Div(
            P(f"Player: {game.player_name}") if game.player_name else "",
            nickname_form(session, game),
            id="nickname-area"),
        twitter_share,
        gif]

    # Twitter meta tags
    metas = [
        Meta(name="twitter:card", content="summary_large_image"),
        Meta(name="twitter:site", content="@johnowhitaker"),
        Meta(name="twitter:title", content=f"Game {game_id} Summary"),
        Meta(name="twitter:description", content=f"Word: {game.word}"),
        Meta(name="twitter:image", content=f"{domain}/{game.game_gif}" if game.game_gif else f"{domain}/{game.last_drawing}")]

    return Title("Moodle Game Summary"), *metas, Navbar(), Main(*content, cls='container')

# When they set a nickname for the leaderbaord
@rt
def save_nickname(game_id: int, nickname: str, session):
    game = games[game_id]
    if session['sid'] == game.player:
        game.player_name = nickname
        with db_lock: games.update(id=game.id, player_name=nickname)
        session['nickname'] = nickname
        return P(f"Player: {game.player_name}")
    else: return P("You are not authorized to set a nickname for this game.")

@rt
def past_games_area(page:int=1):
   # Infinite scroll sort of deal, but with button to load more
    games_list = games(where="end_time IS NOT NULL", order_by="end_time DESC", limit=10, offset=(page-1)*10)
    content = Div(*[Img(src=f"/{game.game_gif}", alt=f"game {game.id}") for game in games_list if game.game_gif], id="past-games")
    new_btn = Button("Load More", hx_get=f"/past_games_area?page={page+1}", hx_target="#past-games-area", hx_swap="beforeend",
        id="load-more", hx_swap_oob="outerHTML"),
    return content, new_btn

@rt
def gallery():
    content, new_btn = past_games_area()
    return Title("Moodle - Recent Games"), Body(
        Navbar(),
        Div(
            H1('Gallery'),
            P("Some recent games:"),
            Div(content, id="past-games-area"),
            new_btn,
            cls='content'))

# TODO - game stats once we have enough games
@rt
def stats():
  return Title("Moodle"), Body(
      Navbar(),
      Div(
          H1('Stats'),
          P("Coming soon: stats on which models play best!"),
          cls='content'))

about_md = """## About

Moodle was born from a demo that got a little out of control. I wanted to see if any of these multi-modal
LLMs could play pictionary. It turns out they can! And it's rather fun...

### Technical Details

This app is built with a new framework we're working on - [FastHTML](https://fastht.ml). It's a Python framework
that makes it easy to build web apps with Python and HTML. It's still in development, but it's already pretty powerful!

The canvas (HTML/JS) sends images to the backend, which ships them off to a few different models that try to guess the word.

### Future Plans

I think this will be a fun, quirky eval for models. I'm saving all the drawings (I hope you don't draw anything bad) and the progressions
will make a good classification problem. Can a model guess from the final image? from the sequence? etc..."""

@rt
def about():
  return Title("About"), Body(
      Navbar(),
      Div(about_md, cls='marked', style='text-align: left;'),
      A("Back to Home", href="/"),
      cls='content')

# Option for us to download the data as a CSV
@rt
def download_dbs(table:str):
    with db_lock:
        if table == "games": df = pd.DataFrame(games())
        elif table == "guesses": df = pd.DataFrame(guesses())
        elif table == "drawings": df = pd.DataFrame(drawings())
        else: return "Invalid table name."
    df.to_csv(f"data/{table}.csv", index=False)
    return FileResponse(f"data/{table}.csv", media_type='text/csv', filename=f"{table}.csv")




# Threaded guess loop #
# For each game, for each model, we have a thread going that
# sends the image to the model and gets the guess back

## API clients ##
import google.generativeai as genai
from openai import OpenAI
import anthropic

genai.configure(api_key=os.environ.get("G_API_KEY"))
# openai_client = AzureOpenAI(
#   azure_endpoint='https://answeroai-eus2.openai.azure.com',
#   api_key=os.environ.get("AZURE_KEY"),
#   api_version="2024-02-01",
# )
openai_client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
anthropic_client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

## Guess functions ##
def make_prompt(guess_history=None):
    prompt = "Guess the pictionary prompt. Reply with a single word only."
    if guess_history: prompt += f"\nPast guesses: {', '.join([g['guess'] for g in guess_history])}"
    return prompt

def guess_gemini(image_fn, guess_history=None):
    img = PILImage.open(image_fn)
    model = genai.GenerativeModel('gemini-1.5-flash')
    response = model.generate_content([make_prompt(guess_history), img])
    response.resolve()
    return "Flash 1.5", response.text

def guess_gpt_4o(image_fn, guess_history=None):
    base64_image = base64.b64encode(open(image_fn, 'rb').read()).decode('utf-8')
    completion = openai_client.chat.completions.create(
        model="gpt-4o-mini", # gpt-4o if Azure since mini not on there yet
        messages=[{
            "role":
            "user",
            "content": [{
                "type": "text",
                "text": make_prompt(guess_history)
            }, {
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{base64_image}"}}]}])
    return "4o-mini", completion.choices[0].message.content

def guess_haiku(image_fn, guess_history=None):
  image_bytes = open(image_fn, "rb").read()
  image_base64 = base64.b64encode(image_bytes).decode('utf-8')
  message = anthropic_client.messages.create(model="claude-3-haiku-20240307", max_tokens=100, temperature=0.5,
      messages=[{"role": "user", "content": [{"type": "image", "source": dict(type="base64", media_type="image/png", data=image_base64)}, {"type": "text", "text": make_prompt(guess_history)}]}])
  caption = message.content[0].text
  return "Haiku", caption

def random_guess(image_fn, guess_history=None):
  if guess_history:
    all_guesses = [g['guess'] for g in guess_history]
    print("(random) all past guesses:)", all_guesses)
  return 'Random', random.choice(words)

def game_ender():
    for game in _active_games():
        if time.time() - game.start_time > game_max_duration + 1: end_game(game)

# guessers = {"random": random_guess, 'random2':random_guess} # for debugging
guessers = {"gemini": guess_gemini, "gpt-4o": guess_gpt_4o, "haiku": guess_haiku}
class BackgroundTask(threading.Thread):
    def __init__(self, task_name, stop_event, func, game_idx=None, interval=3):
        threading.Thread.__init__(self)
        self.task_name = task_name
        self.stop_event = stop_event
        self.func = func
        self.game_idx = game_idx
        self.interval = interval
    def _run_guess(self, game):
        if not game.last_drawing: return
        word, game_id = game.word, game.id
        with db_lock:
            image_fn = drawings[game.last_drawing].fn
            guess_history = [dict(guesser=g.guesser, guess=g.guess) for g in guesses('game=?', [game_id])]
        try:
            if thread_debug: print(f"Game idx {self.game_idx} is running for game {game_id} with word {word}, image {image_fn}")
            guesser_name, guess_text = self.func(image_fn, guess_history)
            guess_text = ''.join(e for e in guess_text.strip().lower() if e.isalnum() or e.isspace())
            is_correct = guess_text == word
            with db_lock:
                if active_games.get(game.player) is not game: return
                guess = guesses.insert(Guess(drawing_fn=image_fn, game=game_id, guess=guess_text,
                    guesser=guesser_name, word=word, correct=is_correct))
                recent_guesses[game_id].append(guess)
            if thread_debug: print(f"Game idx {self.game_idx} guess by {guesser_name}: {guess_text} (correct: {is_correct})")
        except Exception as e: print(f"Error: {e}")

    def run(self):
        if thread_debug:
            msg = f"with func {self.func}" if self.game_idx is None else f"for game {self.game_idx} with guesser {self.func}"
            print(f"Task {self.task_name} is starting {msg}")
        while not self.stop_event.is_set():
            start_time = time.time()
            if thread_debug: print(f"Task {self.task_name} is running")
            if self.game_idx is None: self.func()
            else:
                games_now = _active_games()
                if self.game_idx >= len(games_now):
                    time.sleep(1)
                    continue
                self._run_guess(games_now[self.game_idx])
            # Sleep for the remaining time with a bit of randomness added
            time.sleep(max(0, self.interval - (time.time() - start_time)) + random.random() * 0.5)
        if thread_debug: print(f"Task {self.task_name} is stopping")
        return True

stop_event = threading.Event()
tasks = []

def start_background_tasks():
    global tasks
    if len(tasks) > 0: return print("Tasks already running")
    for i in range(max_concurrent_games):
        for guesser in guessers:
            task = BackgroundTask(f'game_{i}_guesser_{guesser}', stop_event, guessers[guesser], i)
            tasks.append(task)
    tasks.append(BackgroundTask('game_ender', stop_event, game_ender, interval=1))
    for task in tasks: task.start()

def stop_background_tasks():
    print("Stopping all tasks...")
    stop_event.set()
    for task in tasks: task.join()
    print("All tasks stopped")

app.startup(start_background_tasks)
app.shutdown(stop_background_tasks)

if __name__ == "__main__":
    try: serve()
    except KeyboardInterrupt: pass
    finally:
        stop_background_tasks()
        sys.exit(0)

