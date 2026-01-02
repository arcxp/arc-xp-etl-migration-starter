import ast
import json
from pathlib import Path
from urllib.parse import urlparse

import arrow
import jmespath
from decouple import config

try:
    from adapter.extract import extract_cms_source
    from adapter.utils import generate_ans_id
except ImportError:
    # Fallback for when running as a script directly
    from extract import extract_cms_source
    from utils import generate_ans_id

from html2ans.default import Html2Ans

VERSION = "0.10.11"


class StoryConverter:
    def __init__(
        self, org: str, env: str, website: str, ans_id: str, source_data: dict
    ):
        self.org = org
        self.env = env
        self.website = website
        self.ans_id = ans_id
        self.source_data = source_data
        self.ans = self.base_ans
        self.circulation = self.base_circulation
        self.mc = self.mc_wrapper
        self.images_to_convert = []

    @property
    def base_ans(self):
        ans = {
            "_id": self.ans_id,
            "version": VERSION,
            "type": "story",
            "canonical_website": self.website,
            "source": {
                "source_id": self.source_data.get("extra_properties").get("identifier"),
                "system": "fake-news",  # TODO: Replace "fake-news" with your CMS name
            },
            "owner": {
                "id": f"sandbox.{self.org}" if self.env == "sandbox" else self.org
            },
            "content_elements": [],
            "headlines": {"basic": ""},
        }
        return ans

    @property
    def base_circulation(self):
        circulation = {
            "document_id": self.ans_id,
            "website_id": self.website,
            "website_primary_section": {"type": "reference", "referent": {}},
            "website_sections": [],
        }
        return circulation

    @property
    def mc_wrapper(self):
        wrapper = {
            "ANS": self.ans,
            "circulations": [],
            "arcAdditionalProperties": {"story": {"publish": False}},
        }
        return wrapper

    @property
    def image_reference(self):
        return {
            "_id": "",
            "type": "reference",
            "referent": {"id": "", "type": "image"},
            "additional_properties": {"original_url": ""},
        }

    @property
    def section_reference(self):
        return {
            "type": "reference",
            "referent": {"id": "", "type": "section", "website": self.website},
        }

    def set_headline(self, text: str = ""):
        """
        CUSTOMIZE: Update field name to match your CMS.

        Maps your CMS headline field to ANS headlines.basic
        """
        # set the headline from source data. method allows for an override though converter won't use it.
        # TODO: Update "headline" to match your CMS field name
        self.ans["headlines"]["basic"] = (
            text if text else self.source_data.get("headline", "")
        )

    def set_subheadline(self, text: str = ""):
        # fake-news source data not expected to exist; method stub still included.
        if text:
            self.ans["subheadlines"]["basic"] = text

    def set_description(self, text: str = ""):
        # fake-news source data not expected to exist; method stub still included.
        if text:
            self.ans["description"] = {"basic": text}

    def set_publish(self):
        # fake-news source data to set publish date, display date and set migration center's publish flag
        # fake-news source dates contain more than the strictly 3 miliseconds required by Arc XP, so reformat dates for Arc XP format
        publish_date = self.source_data.get("publish_date")
        if publish_date:
            # Parse and reformat the date to have 3 decimal places (milliseconds) and Z timezone
            publish_date = (
                arrow.get(publish_date).format("YYYY-MM-DDTHH:mm:ss.SSS") + "Z"
            )
            self.ans["publish_date"] = self.ans["display_date"] = publish_date
            self.mc["arcAdditionalProperties"]["story"]["publish"] = True

    def set_subtype(self, text: str = ""):
        # fake-news source data not expected to exist; method stub still included.
        if text:
            self.ans["subtype"] = text

    def set_credits(self, reference_format=False):
        # fake-news source data to attach an author to story. author format can be reference (an arc XP object) or guest (local to story only)
        author = self.source_data.get("author", "")
        failed_reference_format = False
        if author:
            name = author.split(",")
            # use reference format when expecting to write ANS for an Author stored in Author Service
            if reference_format:
                # you need to query Author service here to locate the author_id
                # the below code shows the concept of querying Arc to return existing Author, but references components that don't existi in this codebase
                #     author_id = slugify(name[0])
                #     existing_author = arc_client.author.get_by_id(author_id)
                # This is the format of writing an author reference
                #     if existing_author:
                #         self.ans["credits"] = {"by": [{"type": "reference", "referent": {"type": author, "id": author_id}}]}
                #     else:
                #         failed_reference_format = True
                # if it doesn't exist you can't write in reference format
                failed_reference_format = True

            # guest/local-to-the-story author
            if not reference_format or failed_reference_format:
                # we know in fake-news source data if an author exists then the 2nd item a comma delimited string is the organization
                org = "" if len(name) < 2 else name[1].strip()
                self.ans["credits"] = {
                    "by": [{"name": name[0], "org": org, "type": "author"}]
                }

    def set_taxonomy_tags(self, tags_list=None):
        # fake-news source data not expected to exist; method stub still included.
        if tags_list:
            tags = []
            for tag in tags_list:
                tags.append({"text": tag})
            self.ans["taxonomy"]["tags"] = tags

    def set_section(self, primary=True, text=""):
        """
        CUSTOMIZE: Update field name and add section mapping if needed.

        Maps your CMS section field to Arc XP section references.
        You may want to add a mapping dictionary if section names differ or you are restructuring your section hierarchy.
        """
        # set the Arc XP section based on fake-news source data for section.
        # we expect fake-news source data's section name to be the arc xp section name
        # however, we allow a way to pass an override section name and use that if it exists
        # TODO: Update "section" to match your CMS field name
        # TODO: Add section name mapping if your CMS sections differ from Arc XP sections
        # TODO: Create external file mapping old source data section names to new arc xp section names, reference that mapping in the logic for selecting arc xp section
        if text:
            name = text.lower()
        else:
            name = self.source_data.get("section", "").lower()
        section_reference = self.section_reference
        section = f"/{name}"
        section_reference["referent"]["id"] = section
        if primary:
            self.circulation["website_primary_section"] = section_reference
        self.circulation["website_sections"].append(section_reference)
        self.mc["circulations"].append(self.circulation)

    def set_canonical_url(self, text=""):
        url = text if text else self.source_data.get("url")
        if url:
            # To reuse a published URL in Arc XP, it must start with a / and not contain any query parameters
            # fake-news urls are fully qualified so will need to be processed to get them valid for reuse in Arc XP
            self.circulation["website_url"] = urlparse(url).path

    def set_content_elements(self, story_data=None):
        """
        CUSTOMIZE: Every organization needs to customize this method.

        This method processes the CMS content into ANS content_elements, the "body" of your Arc XP story.
        Most organizations will need to either:
        1. Override this method in a subclass, or
        2. Modify the logic here to match your content structure

        Content formats vary significantly between CMSs, so this is the
        most commonly customized method in the converter.
        """
        data = (
            story_data if story_data else self.source_data.get("many_lines_of_content")
        )

        # fake-news data mostly isn't html, but using html2ans will work to convert the straight text items, wrapping them
        # with the correct json to describe a line of content in an Arc XP story.
        # TODO: Update "many_lines_of_content" to match your CMS content field name
        # TODO: Adjust processing logic to handle your content format (HTML, markdown, structured blocks, etc.)
        if data:
            # we should pre modify the source data if necessary, for example, to remove \n characters, which we know are there from reviewing data samples
            cleaned = list(map(lambda s: s.replace("\n", ""), data))
            parser = Html2Ans(ans_version=VERSION)
            # because the source data is a json array, need to loop over each item and convert it individually
            for x in cleaned:
                # when fake-news contains an image, write an image reference, save the image url so it can be converted into ans
                # we expect the fake-news export to send the image by itself, not embedded within other text
                if self.is_http_image_url(x):
                    content_elements = [self.set_image_reference(x)]
                else:
                    content_elements = parser.generate_ans(x)
                self.ans["content_elements"] += content_elements

    def set_promo_item(self, text=""):
        # fake-news hero items are images.
        # promo_items in Arc are sometimes also videos or can be custom embeds.
        # one would customize the references to account for these other options.
        image_url = text if text else self.source_data.get("hero", "")
        if image_url and self.is_http_image_url(image_url):
            reference = self.set_image_reference(image_url)
            self.ans["promo_items"] = {"basic": reference}

    def is_http_image_url(self, url: str) -> bool:
        """Check if a string starts with 'http' and ends with an image extension."""
        image_extensions = (".jpg", ".jpeg", ".png", ".gif")
        return (
            url
            and url.lower().startswith("http")
            and url.lower().endswith(image_extensions)
        )

    def set_image_reference(self, text):
        # write an ANS reference for the image,
        # add the image url to the list of images that need to be turned into image ANS, use the format we wrote into identifier method
        # generate the image ans id
        self.images_to_convert.append({"url": text})
        image_ans_id = generate_ans_id(text.lower(), self.org)
        reference = self.image_reference
        reference["_id"] = reference["referent"]["id"] = image_ans_id
        # set an optional field in the reference for documentation purposes
        reference["additional_properties"]["original_url"] = text
        return reference

    def build_ans(self):
        """
        Builds the complete ANS object by calling all setter methods.

        CUSTOMIZE: Override this method in a subclass to add custom ANS fields.
        Call super().build_ans() first, then add your custom field setters.

        Example:
            def build_ans(self):
                super().build_ans()  # Set standard fields
                self.set_custom_field()  # Add your custom fields
                return self.ans
        """
        self.set_headline()
        self.set_subheadline()
        self.set_description()
        self.set_publish()
        self.set_subtype()
        self.set_credits()
        self.set_taxonomy_tags()
        self.set_promo_item()
        self.set_section()
        self.set_canonical_url()
        self.set_content_elements()

        return self.ans


class StoryConverterHTMLBody(StoryConverter):
    """
    Example of subclassing StoryConverter to handle different content formats.

    This demonstrates how to override set_content_elements() for HTML content.
    Most organizations will need to create similar subclasses for their content types.
    """

    def set_content_elements(self, story_data=None):
        """
        CUSTOMIZE: Example of overriding set_content_elements() for HTML content.

        This is a common pattern - subclass StoryConverter and override
        set_content_elements() to handle your specific content format.
        """
        # fake-news content that is actual HTML uses HTML2ANS library,
        # but the instantiation is different from the more prevalent fake-news content
        data = (
            story_data if story_data else self.source_data.get("many_lines_of_content")
        )
        if data:
            # fake-news html contains //n//t, Convert the escaped string into real HTML text
            cleaned = ast.literal_eval(data)
            parser = Html2Ans(ans_version=VERSION)
            content_elements = parser.generate_ans(cleaned)
            self.ans["content_elements"] = content_elements


class StoryConverterRecipeBody(StoryConverter):
    def set_headline(self, text: str = ""):
        self.ans["headlines"]["basic"] = (
            text if text else self.source_data.get("name", "")
        )

    def set_description(self, text: str = ""):
        description = text if text else self.source_data.get("description", "")
        if description:
            self.ans["description"] = {"basic": description}

    def set_section(self, primary=True, text="Recipe"):
        return super().set_section(primary, text)

    def set_content_elements(self, story_data=None):
        data = story_data if story_data else self.source_data
        # fake-news recipe data has body elements distributed across many source content fields
        # create the content_elements ANS manually, rather than using HTML2ANS library
        if data:
            content_elements = []
            content_elements.append(
                {
                    "type": "text",
                    "content": f"Prep time: {self.source_data['prep_time_minutes']} minutes",
                }
            )
            content_elements.append(
                {
                    "type": "text",
                    "content": f"Cook time: {self.source_data['cook_time_minutes']} minutes",
                }
            )
            content_elements.append({"type": "heading1", "content": "Ingredients"})
            list_content = {"type": "list", "list_type": "unordered"}
            list_items = []
            for item in self.source_data["ingredients"]:
                list_items.append(
                    {
                        "type": "text",
                        "content": f"{item['quantity']} {item['unit']} {item['item']}",
                    }
                )
            list_content["items"] = list_items
            content_elements.append(list_content)
            content_elements.append({"type": "heading1", "content": "Instructions"})
            list_content = {"type": "list", "list_type": "ordered"}
            list_items = []
            for item in self.source_data["recipe_steps"]:
                list_items.append(
                    {"type": "text", "content": self.source_data["recipe_steps"][item]}
                )
            list_content["items"] = list_items
            content_elements.append(list_content)
            self.ans["content_elements"] = content_elements


# Mapping of converter names to their classes
CONVERTER_CLASSES = {
    "StoryConverter": StoryConverter,
    "StoryConverterHTMLBody": StoryConverterHTMLBody,
    "StoryConverterRecipeBody": StoryConverterRecipeBody,
}


def get_converter_class(converter_name: str):
    """
    Get a converter class by name.
    Args:
        converter_name: Name of the converter class (e.g., "StoryConverter", "StoryConverterHTMLBody")
    Returns:
        The converter class
    Raises:
        ValueError: If the converter name is not found
    """
    converter_class = CONVERTER_CLASSES.get(converter_name)
    if converter_class is None:
        raise ValueError(
            f"Unknown converter: {converter_name}. Available converters: {list(CONVERTER_CLASSES.keys())}"
        )
    return converter_class


if __name__ == "__main__":
    """
    Test examples for story conversion to Arc XP ANS format.

    Uncomment the examples you want to run. Each example demonstrates different
    aspects of story conversion:
    - Different converter types (standard, HTML, recipe)
    - Dynamic converter selection
    - Image handling
    - Migration Center payload structure
    """
    org = config("ORG", "cetest")
    env = config("ENV", "sandbox")
    website = config("WEBSITE", "cetest")
    current_dir = Path(__file__).parent
    fixtures_dir = current_dir.parent / "fixtures"

    # ============================================================================
    # EXAMPLE 1: Convert a standard story (StoryConverter)
    # ============================================================================
    print("\n=== Example 1: Convert a standard story ===")
    fixture_path = fixtures_dir / "fake_news_with_content_image_identified.json"
    with open(fixture_path, "r") as f:
        fixture_data = json.load(f)

    converted = StoryConverter(
        org=org,
        env=env,
        website=website,
        ans_id=fixture_data["ans_id"],
        source_data=fixture_data["content"],
    )
    converted.build_ans()
    print(f"ANS ID: {converted.ans['_id']}")
    print(f"Headline: {converted.ans['headlines']['basic']}")
    print(f"Content elements: {len(converted.ans['content_elements'])} items")
    print(f"Images to convert: {len(converted.images_to_convert)}")
    if converted.images_to_convert:
        print("  Image URLs:")
        for img in converted.images_to_convert:
            print(f"    - {img['url']}")

    # ============================================================================
    # EXAMPLE 2: Convert an HTML story (StoryConverterHTMLBody)
    # ============================================================================
    # print("\n=== Example 2: Convert an HTML story ===")
    # fixture_path = fixtures_dir / "fake_news_html_identified.json"
    # with open(fixture_path, "r") as f:
    #     fixture_data = json.load(f)
    #
    # converted = StoryConverterHTMLBody(
    #     org=org,
    #     env=env,
    #     website=website,
    #     ans_id=fixture_data["ans_id"],
    #     source_data=fixture_data["content"],
    # )
    # converted.build_ans()
    # print(f"ANS ID: {converted.ans['_id']}")
    # print(f"Content elements: {len(converted.ans['content_elements'])} items")
    # print("\nCirculations:")
    # pprint.pprint(converted.mc["circulations"])

    # ============================================================================
    # EXAMPLE 3: Convert a recipe (StoryConverterRecipeBody)
    # ============================================================================
    # print("\n=== Example 3: Convert a recipe ===")
    # fixture_path = fixtures_dir / "fake_news_recipe_identified.json"
    # with open(fixture_path, "r") as f:
    #     fixture_data = json.load(f)
    #
    # converted = StoryConverterRecipeBody(
    #     org=org,
    #     env=env,
    #     website=website,
    #     ans_id=fixture_data["ans_id"],
    #     source_data=fixture_data["content"],
    # )
    # converted.build_ans()
    # print(f"ANS ID: {converted.ans['_id']}")
    # print(f"Headline: {converted.ans['headlines']['basic']}")
    # print(f"Description: {converted.ans.get('description', {}).get('basic', 'N/A')}")
    # print(f"Content elements: {len(converted.ans['content_elements'])} items")
    # print("\nContent elements structure:")
    # pprint.pprint(converted.ans["content_elements"])
    # print("\nCirculations:")
    # pprint.pprint(converted.mc["circulations"])

    # ============================================================================
    # EXAMPLE 4: Dynamic converter selection
    # ============================================================================
    # print("\n=== Example 4: Dynamic converter selection ===")
    # fixture_path = fixtures_dir / "fake_news_with_content_image_identified.json"
    # with open(fixture_path, "r") as f:
    #     fixture_data = json.load(f)
    #
    # # Get converter name from identified item
    # converter_name = fixture_data.get("converter_name", "StoryConverter")
    # print(f"Using converter: {converter_name}")
    #
    # # Get the converter class dynamically
    # ConverterClass = get_converter_class(converter_name)
    #
    # # Instantiate and convert
    # converted = ConverterClass(
    #     org=org,
    #     env=env,
    #     website=website,
    #     ans_id=fixture_data["ans_id"],
    #     source_data=fixture_data["content"],
    # )
    # converted.build_ans()
    # print(f"Successfully converted using {converter_name}")

    # ============================================================================
    # EXAMPLE 5: Inspect Migration Center payload structure
    # ============================================================================
    # print("\n=== Example 5: Inspect Migration Center payload structure ===")
    # fixture_path = fixtures_dir / "fake_news_with_content_image_identified.json"
    # with open(fixture_path, "r") as f:
    #     fixture_data = json.load(f)
    #
    # converted = StoryConverter(
    #     org=org,
    #     env=env,
    #     website=website,
    #     ans_id=fixture_data["ans_id"],
    #     source_data=fixture_data["content"],
    # )
    # converted.build_ans()
    #
    # print("Migration Center Payload Structure:")
    # print(f"  ANS._id: {converted.mc['ANS']['_id']}")
    # print(f"  ANS.type: {converted.mc['ANS']['type']}")
    # print(f"  ANS.headlines.basic: {converted.mc['ANS']['headlines']['basic']}")
    # print(f"  Circulations count: {len(converted.mc['circulations'])}")
    # print(f"  Publish flag: {converted.mc['arcAdditionalProperties']['story']['publish']}")
    # print("\nFull MC payload:")
    # pprint.pprint(converted.mc)

    # ============================================================================
    # EXAMPLE 6: Inspect content elements structure
    # ============================================================================
    # print("\n=== Example 6: Inspect content elements structure ===")
    # fixture_path = fixtures_dir / "fake_news_with_content_image_identified.json"
    # with open(fixture_path, "r") as f:
    #     fixture_data = json.load(f)
    #
    # converted = StoryConverter(
    #     org=org,
    #     env=env,
    #     website=website,
    #     ans_id=fixture_data["ans_id"],
    #     source_data=fixture_data["content"],
    # )
    # converted.build_ans()
    #
    # print(f"Content elements ({len(converted.ans['content_elements'])} items):")
    # for idx, element in enumerate(converted.ans['content_elements'], 1):
    #     element_type = element.get("type", "unknown")
    #     if element_type == "text":
    #         content_preview = element.get("content", "")[:50]
    #         print(f"  {idx}. {element_type}: {content_preview}...")
    #     elif element_type == "reference":
    #         referent_type = element.get("referent", {}).get("type", "unknown")
    #         referent_id = element.get("referent", {}).get("id", "N/A")
    #         print(f"  {idx}. {element_type} ({referent_type}): {referent_id}")
    #     else:
    #         print(f"  {idx}. {element_type}")

    # ============================================================================
    # EXAMPLE 7: Test image reference generation
    # ============================================================================
    # print("\n=== Example 7: Test image reference generation ===")
    # fixture_path = fixtures_dir / "fake_news_with_content_image_identified.json"
    # with open(fixture_path, "r") as f:
    #     fixture_data = json.load(f)
    #
    # converted = StoryConverter(
    #     org=org,
    #     env=env,
    #     website=website,
    #     ans_id=fixture_data["ans_id"],
    #     source_data=fixture_data["content"],
    # )
    # converted.build_ans()
    #
    # print(f"Images found: {len(converted.images_to_convert)}")
    # for img in converted.images_to_convert:
    #     image_url = img["url"]
    #     image_ans_id = generate_ans_id(image_url.lower(), org)
    #     print(f"\nImage URL: {image_url}")
    #     print(f"Generated ANS ID: {image_ans_id}")
    #
    #     # Find the image reference in content_elements
    #     for element in converted.ans["content_elements"]:
    #         if element.get("type") == "reference" and element.get("referent", {}).get("type") == "image":
    #             if element.get("referent", {}).get("id") == image_ans_id:
    #                 print("Image reference in content_elements:")
    #                 pprint.pprint(element)
