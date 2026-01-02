import json
from pathlib import Path

from fastapi import FastAPI

from .fake_content import set_of_articles

app = FastAPI()


@app.get("/")
async def root():
    """Return set of articles with error fixtures inserted."""
    articles = set_of_articles()

    project_root = Path(__file__).parent.parent

    # Load the identification error fixture
    identify_error_path = (
        project_root / "fixtures" / "fake_news_error_identify_source.json"
    )
    with open(identify_error_path, "r") as f:
        identify_error_fixture = json.load(f)

    # Load the conversion error fixture (wrong date format and missing extra_properties)
    conversion_error_path = (
        project_root / "fixtures" / "fake_news_error_during_conversion.json"
    )
    with open(conversion_error_path, "r") as f:
        conversion_error_fixture = json.load(f)

    # Insert identification error fixture at position 2 first
    articles.insert(2, identify_error_fixture)
    # Insert conversion error fixture at position 5 (in the final list after first insert)
    articles.insert(5, conversion_error_fixture)

    return articles


# fastapi dev fake-news/main.py
