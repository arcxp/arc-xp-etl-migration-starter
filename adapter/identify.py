import pprint
import re
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional
from bs4 import BeautifulSoup

import jmespath
try:
    from adapter.extract import extract_cms_source
    from adapter.utils import generate_ans_id
except ImportError:
    # Fallback for when running as a script directly
    from extract import extract_cms_source
    from utils import generate_ans_id

VERSION = "0.10.11"


@dataclass
class ContentItem:
    content: dict
    arc_xp_type: str = ""
    ans_id: str = ""
    converter_name: str = ""


class ContentTypeArcXP(str, Enum):
    STORY = "story"
    IMAGE = "image"
    VIDEO = "video"
    GALLERY = "gallery"


class ConverterNames(str, Enum):
    STORY = "StoryConverter"
    HTML_STORY = "StoryConverterHTMLBody"
    RECEPIE = "StoryConverterRecipeBody"
    IMAGE = "ImageConverter"


class UnidentifiedContentException(Exception):
    def __init__(
        self,
        message="Source content cannot be identified as Arc XP content type. Update logic in identify_content_type().",
    ):
        self.message = message
        super().__init__(self.message)


class MissingArcIdException(Exception):
    def __init__(
        self,
        message="Arc ID could not generate. You may need to update the logic in identify_content_type() to find a unique identifer.",
    ):
        self.message = message
        super().__init__(self.message)


def identify_content_type(content_item: ContentItem, org: str):
    """
    CUSTOMIZE: Update this function to identify your content types.
    
    This function determines:
    1. What Arc XP content type this item is (story, image, video, etc.)
    2. Which converter class to use for transformation
    
    Key customization points:
    - Update field names that identify stories (line 68)
    - Update image detection logic (line 78)
    - Add detection for your custom content types (line 84+)
    """
    # determine the arc xp content type. this determines the converter to use in transformation process.
    # in order to identify content you need to understand the source json.
    # what elements in the source positively identify this item as an arc xp content type?
    content = content_item.content
    image_extensions = (".jpg", ".jpeg", ".png", ".gif")

    # story identification
    # TODO: Update field names to match your CMS structure (e.g., "headline" → "title")
    if content.get("headline") and content.get("url"):
        content_item.arc_xp_type = ContentTypeArcXP.STORY.value
        # html content will use a different converter
        string = content_item.content.get("many_lines_of_content", "")
        has_html = bool(re.search(r'<[^>]+>', ' '.join(string) if isinstance(string, list) else string))
        if has_html:
            content_item.converter_name = ConverterNames.HTML_STORY.value
        else:
            content_item.converter_name = ConverterNames.STORY.value
    # image identification
    elif content.get("url", "") and content.get("url").lower().endswith(
        image_extensions
    ):
        content_item.arc_xp_type = ContentTypeArcXP.IMAGE.value
        content_item.converter_name = ConverterNames.IMAGE.value
    # recipe identification
    else:
        # fake-news recipes don't have a proper native identifier, so include creating one for it here
        for key in content_item.content.keys():
            if re.search(r"recipe", key):
                content_item.arc_xp_type = ContentTypeArcXP.STORY.value
                content_item.converter_name = ConverterNames.RECEPIE.value
                extra_properties = content_item.content.get("extra_properties", {})
                extra_properties["identifier"] = (
                    f"{content_item.content['name']} {content_item.content['description']}".lower()
                )  # TODO improve by slugifying, changing to include slugify will change the generated arc id so make the change during development
                content_item.content["extra_properties"] = extra_properties
                break

    # you may not know how to identify everything so check for this
    if not content_item.arc_xp_type:
        raise UnidentifiedContentException

    # create arc id
    if content_item.arc_xp_type == "image":
        set_ans_id(content_item)
    else:
        set_ans_id(content_item, org)
    return content_item


def set_ans_id(content_item: ContentItem, org: str = None):
    # 1. need to know where the identifier or unique value is in the source json
    # this will be different for different source CMSes and will require your customization
    #
    # 2. it is useful to calculate the arc id early even before the transformation.
    # then the id can be stored in an inventory database and used to track the health of this item's ingestion
    #
    # 3. include the org id as part of text that is used to generate the ans id when generating for a story or image.
    # including the org id adds more variablility to ensure that the same text used by another client does not create a clashing ans id.
    if content_item.content.get("extra_properties", {}).get("identifier"):
        content_item.ans_id = generate_ans_id(
            (content_item.content.get("extra_properties").get("identifier")), org
        )
    elif content_item.arc_xp_type == "image":
        content_item.ans_id = generate_ans_id(content_item.content.get("url"), org)
    else:
        raise MissingArcIdException


def process_sources_for_identify(queryset, org):
    # process all items in queryset to determine their arc xp type and prepare for transformation
    content_list = []
    if queryset:
        for item in queryset:
            content_item = identify_source_item(item, org)
            content_list.append(content_item)
    return content_list


def identify_source_item(source_item: dict, org: str) -> dict:
    # process a single item to determine its arc xp type and prepare for transformation
    content_item = ContentItem(source_item)
    content_item = identify_content_type(content_item, org)
    return content_item.__dict__


if __name__ == "__main__":
    import json
    from pathlib import Path

    org = "cetest"

    # # Version 1: the extract function
    # print("Extract data from fake-cms")
    # extract = extract_cms_source()
    # print(
    #     "Process source data to identify each item and record its content type and create its arc id"
    # )

    # Version 2: image fixture
    current_dir = Path(__file__).parent
    fixture_path = current_dir.parent / "fixtures" / "fake_news_with_content_image.json"
    with open(fixture_path, "r") as f:
        fixture_data = json.load(f)
    extract = [fixture_data]

    print("-- Identify using fake_news_with_content_image fixture ---")
    content_list = process_sources_for_identify(extract, org)
    print(content_list)

    print(
        "-- Idenfiy [https://images.pexels.com/photos/416160/pexels-photo-416160.jpeg] --"
    )
    extract = [
        {"url": "https://images.pexels.com/photos/416160/pexels-photo-416160.jpeg"}
    ]


    # IDENTIFY
    content_list = process_sources_for_identify(extract, org)
    print(content_list)
