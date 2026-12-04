from fasthtml.common import *
from fasthtml.oauth import GoogleAppClient, OAuth

cli = GoogleAppClient.from_file('client_secret.json')

class Auth(OAuth):
    def get_auth(self, info, ident, session, state):
        email = info.email or ''
        if info.email_verified and email.split('@')[-1]=='answer.ai': return RedirectResponse('/', status_code=303)

app = FastHTML()
rt = app.route
oauth = Auth(app, cli)

@rt
def index(auth): return P('Logged in!'), A('Log out', href='/logout')

@rt
def login(req): return Div(P("Not logged in"), A('Log in', href=oauth.login_link(req)))

serve()

