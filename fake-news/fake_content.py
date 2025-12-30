import json
import pprint
import random
import uuid
from dataclasses import dataclass
from typing import Dict, List, Optional

from faker import Faker
from faker.providers import DynamicProvider

news_associations_provider = DynamicProvider(
    provider_name="news_association",
    elements=[
        "Associated Press",
        "Reuters",
        "Getty",
        "Bloomberg",
        "The Washington Post",
        "The New York Times",
    ],
)
section_provider = DynamicProvider(
    provider_name="section",
    elements=[
        "Opinion",
        "Style",
        "World",
        "Nation",
        "Elections",
        "Politics",
        "Business",
        "Local",
        "Health",
        "Climate",
        "Tech",
    ],
)

image_url_provider = DynamicProvider(
    provider_name="src",
    elements=[
        "https://images.pexels.com/photos/177809/pexels-photo-177809.jpeg",
        "https://images.pexels.com/photos/416160/pexels-photo-416160.jpeg",
        "https://images.pexels.com/photos/96428/pexels-photo-96428.jpeg",
        "https://images.pexels.com/photos/979503/pexels-photo-979503.jpeg",
        "https://images.pexels.com/photos/2558605/pexels-photo-2558605.jpeg",
        "https://images.pexels.com/photos/923360/pexels-photo-923360.jpeg",
        "https://images.pexels.com/photos/991831/pexels-photo-991831.jpeg",
        "https://images.pexels.com/photos/1573324/pexels-photo-1573324.jpeg",
        "https://images.pexels.com/photos/33537/cat-animal-cat-portrait-mackerel.jpg",
        "https://images.pexels.com/photos/193255/pexels-photo-193255.jpeg",
        "https://images.pexels.com/photos/1049764/pexels-photo-1049764.jpeg",
        "https://images.pexels.com/photos/804475/pexels-photo-804475.jpeg",
        "https://images.pexels.com/photos/2870510/pexels-photo-2870510.jpeg",
    ],
)
fake = Faker()
fake.add_provider(news_associations_provider)
fake.add_provider(section_provider)
fake.add_provider(image_url_provider)


@dataclass
class DataItem:
    headline: str
    publish_date: str
    many_lines_of_content: List[str]
    url: str
    section: str
    blurb: Optional[str] = None
    author: Optional[str] = None
    hero: Optional[str] = None
    extra_properties: Optional[Dict] = None


def random_iterations():
    new_list = []
    # create a random number of content items
    num_iterations = random.randint(3, 10)
    for i in range(num_iterations):
        new_list.append(fake.text())
    # decide if there will be an image in the text
    toss_dice = random.randint(1, 31)
    if toss_dice % 2 == 0:
        # pick which place to put the image
        insert_at = random.randint(1, num_iterations)
        new_list.insert(
            insert_at,
            fake.src(),
        )
    return new_list


def article():
    content = random_iterations()
    item = DataItem(
        fake.catch_phrase(),
        fake.date_time().isoformat(),
        content,
        fake.uri(),
        fake.section(),
        fake.sentence(),
        f"{fake.name()}, {fake.news_association()}",
        fake.src(),
        {"num_content_elements": len(content), "identifier": str(uuid.uuid4())},
    )
    return item


def article_no_hero():
    item = article()
    item.hero = ""
    return item


def article_no_author():
    item = article()
    item.author = ""
    return item


def article_no_blurb():
    item = article()
    item.blurb = ""
    return item


def article_html_content():
    item = article()
    new_content = """<h1>HTML Ipsum Presents</h1>
<p>
  <strong>Pellentesque habitant morbi tristique</strong>
  senectus et netus et malesuada fames ac turpis egestas. Vestibulum tortor quam, feugiat vitae, ultricies eget, tempor sit amet, ante. Donec eu libero sit amet quam egestas semper.
  <em>Aenean ultricies mi vitae est.</em>
  Mauris placerat eleifend leo. Quisque sit amet est et sapien ullamcorper pharetra. Vestibulum erat wisi, condimentum sed,
  <code>commodo vitae</code>, ornare sit amet, wisi. Aenean fermentum, elit eget tincidunt condimentum, eros ipsum rutrum orci, sagittis tempus lacus enim ac dui.
  <a href="#">Donec non enim</a>
  in turpis pulvinar facilisis. Ut felis.</p>
<h2>Header Level 2</h2>
<ol>
  <li>Lorem ipsum dolor sit amet, consectetuer adipiscing elit.</li>
  <li>Aliquam tincidunt mauris eu risus.</li>
</ol>
<blockquote>
  <p>Lorem ipsum dolor sit amet, consectetur adipiscing elit. Vivamus magna. Cras in mi at felis aliquet congue. Ut a est eget ligula molestie gravida. Curabitur massa. Donec eleifend, libero at sagittis mollis, tellus est malesuada tellus, at luctus turpis elit sit amet quam. Vivamus pretium ornare est.</p>
</blockquote>
<h3>Header Level 3</h3>
<ul>
  <li>Lorem ipsum dolor sit amet, consectetuer adipiscing elit.</li>
  <li>Aliquam tincidunt mauris eu risus.</li>
</ul>
<pre><code>
				#header h1 a {
				  display: block;
				  width: 300px;
				  height: 80px;
				}
				</code></pre>
<p>Pellentesque habitant morbi tristique senectus et netus et malesuada fames ac turpis egestas.</p>
<ul>
  <li>Lorem ipsum dolor sit amet, consectetuer adipiscing elit.</li>
  <li>Aliquam tincidunt mauris eu risus.</li>
  <li>Vestibulum auctor dapibus neque.</li>
</ul>						 
"""
    item.many_lines_of_content = json.dumps(new_content)
    item.extra_properties["num_content_elements"] = 1
    return item


def article_recipie():
    item = {
        "name": "Simple Omelette",
        "description": "A classic, fluffy omelette.",
        "servings": 1,
        "prep_time_minutes": 5,
        "cook_time_minutes": 10,
        "ingredients": [
            {"item": "eggs", "quantity": 2, "unit": "large"},
            {"item": "milk", "quantity": 1, "unit": "tbsp"},
            {"item": "butter", "quantity": 1, "unit": "tbsp"},
            {"item": "salt", "quantity": 0.25, "unit": "tsp"},
            {"item": "pepper", "quantity": 0.1, "unit": "tsp"},
        ],
        "recipe_steps": {
            "0": "In a small bowl, whisk together the eggs, milk, salt, and pepper.",
            "1": "Melt the butter in a small non-stick skillet over medium heat.",
            "2": "Pour the egg mixture into the skillet. As the eggs set, gently push the cooked edges toward the center with a spatula, tilting the pan to allow the uncooked egg to flow underneath.",
            "3": "When the eggs are mostly set but the top is still moist, fold the omelette in half.",
            "4": "Slide the omelette onto a plate and serve immediately.",
        },
    }
    return item


def set_of_articles():
    articles = []
    for i in range(13):
        if i % 3 == 0:
            articles.append(article_no_blurb().__dict__)
        elif i % 4 == 0:
            articles.append(article_no_author().__dict__)
        elif i % 5 == 0:
            articles.append(article_no_hero().__dict__)
        else:
            articles.append(article().__dict__)
    articles.append(article_html_content().__dict__)
    articles.append(article_recipie())
    return articles


if __name__ == "__main__":
    articles = set_of_articles()
    pprint.pprint(articles)
