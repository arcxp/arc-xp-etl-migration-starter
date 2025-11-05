from dataclasses import dataclass
from faker import Faker
from faker.providers import DynamicProvider
from typing import List, Optional, Dict

import random
import pprint
import uuid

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
fake = Faker()
fake.add_provider(news_associations_provider)
fake.add_provider(section_provider)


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
            f"{fake.image_url()}/{fake.word()}.jpg",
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
        f"{fake.image_url()}/{fake.word()}.jpg",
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
    item.many_lines_of_content = new_content
    item.extra_properties["num_content_elements"] = 1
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
    return articles
