from fastapi import FastAPI

from .fake_content import set_of_articles

app = FastAPI()


@app.get("/")
async def root():
    return set_of_articles()


# fastapi dev fake-news/main.py
