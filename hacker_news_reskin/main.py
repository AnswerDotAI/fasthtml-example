from fasthtml.common import *
from fastlite import database
import asyncio, aiohttp, time
from bs4 import BeautifulSoup
from openai import AsyncOpenAI

client = AsyncOpenAI()

style = Style("""
    body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 800px; margin: 0 auto; padding: 20px; }
    h1 { color: #2c3e50; }
    .article { border: 1px solid #ddd; border-radius: 5px; padding: 15px; margin-bottom: 20px; }
    .article h2 { margin-top: 0; }
    .article img { max-width: 100%; height: auto; }
    .article a { color: #3498db; text-decoration: none; }
    .article a:hover { text-decoration: underline; }
"""),

app = FastHTML(hdrs=(style))
rt = app.route

# Database setup
db = database('data/summaries.db')
summaries = db.t.summaries
if summaries not in db.t: summaries.create(url=str, title=str, summary=str, image_url=str, hn_comments=str, created_at=float, pk='url')
Summary = summaries.dataclass()

def Article(s):
    return Div(
        H2(A(s.title, href=s.url)),
        Img(src=s.image_url) if s.image_url else None,
        P(s.summary),
        P(A("HN Comments", href=s.hn_comments)),
        cls="article")


@rt
async def index():
    latest_summaries = summaries(order_by='-created_at', limit=20)
    return Title("CoolHN"), Body(
        H1("AI Summarized Hacker News"),
        P("Front-page articles summarized hourly."),
        *(Article(s) for s in latest_summaries),
        cls='container')


sp = """You are a helpful assistant that summarizes articles. Given an article text, possibly including unrelated scraping artefacts, return a summary of the article. If the text is just something like 'enable javascript' or 'turn off your ad blocker', just respond with "Could not summarize article." Otherwise, respond with just the summary (no preamble). Favour extremely conciseness and brevity. Start directly with the contents. Aim for <100 words."""
async def summarize_text(text):
    messages = [dict(role="system", content=sp), dict(role="user", content=f"Please summarize the following text: {text}")]
    response = await client.chat.completions.create(model="gpt-4o-mini", messages=messages)
    return response.choices[0].message.content.strip()

async def refresh():
    base = 'https://hacker-news.firebaseio.com/v0'
    async with aiohttp.ClientSession() as session:
        async with session.get(f'{base}/topstories.json') as r: ids = await r.json()
        for story_id in ids[:30]:
            try:
                async with session.get(f'{base}/item/{story_id}.json') as r: story = await r.json()
                if story and story.get('url'): await process_article(session, story)
            except Exception as e: print(f"Failed to process HN story {story_id}", e)

async def article_image(session, soup):
    tag = soup.find('meta', property='og:image')
    if not tag or not (url := tag.get('content')): return
    try:
        async with session.get(url, timeout=3) as r:
            if r.status == 200: return url
    except (aiohttp.ClientError, TimeoutError): return

async def process_article(session, story):
    url = story['url']
    if summaries('url=?', [url]): return
    async with session.get(url) as r: soup = BeautifulSoup(await r.text(), 'html.parser')
    for tag in soup(['script', 'style']): tag.decompose()
    summary = await summarize_text(' '.join(soup.stripped_strings))
    print(f"Summary for {url}:\n", summary)
    summaries.upsert(url=url, title=story['title'], summary=summary, image_url=await article_image(session, soup),
        hn_comments=f"https://news.ycombinator.com/item?id={story['id']}", created_at=time.time())

@app.startup(bg=True)
async def update_summaries():
    while True:
        try: await refresh()
        except Exception as e: print("Failed to fetch HN stories", e)
        await asyncio.sleep(3600)


serve()
