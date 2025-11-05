import jmespath
from dataclasses import dataclass
from typing import Optional
from .extract import extract_cms_source
from .utils import generate_arc_id

@dataclass
class ContentItem:
    content: dict
    arc_xp_type: str
    arc_id: str = ""

def process_sources_for_identify(queryset):
    if queryset:
        pass
    pass

def identify_content_type(content):
    # in order to identify content you need to understand the source json.
    # what elements there positively identify this item as an arc xp content type?
    if content.get("headline") and content.get("url"):
        pass


if __name__ == "__main__":
    extract = extract_cms_source()
    process_sources_for_identify(extract)
