import datetime
import json
import pprint
from pathlib import Path

import arrow
from decouple import config

try:
    from adapter.utils import generate_ans_id
except ImportError:
    # Fallback for when running as a script directly
    from utils import generate_ans_id

VERSION = "0.10.11"


class ImageConverter:
    def __init__(self, org: str, env: str, ans_id: str, source_data: dict):
        self.org = org
        self.env = env
        self.ans_id = ans_id
        self.source_data = source_data
        self.ans = self.base_ans

    @property
    def base_ans(self):
        ans = {
            "_id": self.ans_id,
            "version": VERSION,
            "type": "image",
            "source": {
                "source_id": self.source_data.get("url"),
                "system": "fake-news",
            },
            "owner": {
                "id": f"sandbox.{self.org}" if self.env == "sandbox" else self.org
            },
            "additional_properties": {
                "originalUrl": self.source_data["url"],
                "originalName": "",
                "published": True,
            },
        }
        return ans

    def set_caption(self, text=None):
        # fake-news image source won't contain caption text
        if text:
            self.ans["caption"] = text

    def set_subtitle(self, text=None):
        # fake-news image source won't contain subtitle text
        if text:
            self.ans["subtitle"] = text

    def set_alt_text(self, text=None):
        # fake-news images won't contain alt text
        if text:
            self.ans["alt_text"] = text

    def set_original_name(self, text=None):
        # fake-news images are coming from a simple url embedded in a fake-news article and so don't have additional name property
        # determine the image name from the image url
        name = text if text else self.source_data["url"].split("/")[-1]
        self.ans["additional_properties"]["originalName"] = name

    def set_publish_date(self, publish_date=None):
        # fake-news images are coming from a simple url embededded in a fake-news article, and so don't have a publish date
        # This example is written as if it is expecting an image source that contans a date formatted as 01-31-2025,
        if publish_date:
            publish_date = datetime.datetime.strptime(publish_date, "%Y-%m-%d")
            self.ans["publish_date"] = (
                arrow.get(publish_date).format("YYYY-MM-DDTHH:mm:ss") + "Z"
            )
            self.ans["display_date"] = self.ans["publish_date"]

    def set_distributor(self, name=""):
        # arc xp distributors must first be created in the arc xp admin so the distributor ids are known
        # converter needs a way to look up distributor ids so they can be applied, or an single id can be applied to all, or no distributor can be applied
        # a distributor can limit image use to only content on xyz website
        distributor_lookup = {"TWP": "fake-distributor-id"}
        if name and distributor_lookup.get(name, ""):
            self.ans["distributor"] = {
                "mode": "reference",
                "reference_id": distributor_lookup.get(name),
            }

    def set_expiration_date(self, expiry_date=""):
        # fake-news images are not coming from wires, so the expiration date does not need to be set
        # wire agreements often include stipulations that after x days of use the images must be removed,
        if expiry_date:
            expiry_date = datetime.datetime.strptime(expiry_date, "%Y-%m-%d")
            self.ans["additional_properties"]["expiration_date"] = (
                arrow.get(expiry_date).format("YYYY-MM-DDTHH:mm:ss") + "Z"
            )

    def set_unpublished(self, do=False):
        # fake-news images will all come in as published by default. Use this to switch that flag to unpublished instead.
        if do:
            self.ans["additional_properties"]["published"] = False

    def build_ans(self):
        self.set_original_name()
        self.set_caption()
        self.set_subtitle()
        self.set_alt_text()
        self.set_distributor()
        self.set_expiration_date()
        self.set_publish_date()
        self.set_unpublished()

        return self.ans


if __name__ == "__main__":
    """
    Test examples for image conversion to Arc XP ANS format.

    Uncomment the examples you want to run. Each example demonstrates different
    aspects of image conversion:
    - Basic image conversion
    - Setting optional fields (caption, alt text, etc.)
    - Migration Center payload structure
    - Different image sources
    - Different environments
    """
    org = config("ORG", "cetest")
    env = config("ENV", "sandbox")
    current_dir = Path(__file__).parent
    fixtures_dir = current_dir.parent / "fixtures"

    # ============================================================================
    # EXAMPLE 1: Convert a basic image
    # ============================================================================
    print("\n=== Example 1: Convert a basic image ===")
    image_url = "https://images.pexels.com/photos/177809/pexels-photo-177809.jpeg"
    # Generate ANS ID (in practice, this would come from identify.py)
    ans_id = generate_ans_id(image_url.lower(), org)

    source_data = {"url": image_url}
    converted = ImageConverter(
        org=org,
        env=env,
        ans_id=ans_id,
        source_data=source_data,
    )
    converted.build_ans()
    print(f"ANS ID: {converted.ans['_id']}")
    print(f"Image URL: {converted.ans['additional_properties']['originalUrl']}")
    print(f"Original Name: {converted.ans['additional_properties']['originalName']}")
    print(f"Published: {converted.ans['additional_properties']['published']}")

    # ============================================================================
    # EXAMPLE 2: Convert image from fixture data
    # ============================================================================
    # print("\n=== Example 2: Convert image from fixture data ===")
    # fixture_path = fixtures_dir / "fake_news_image_identified.json"
    # with open(fixture_path, "r") as f:
    #     fixture_data = json.load(f)
    #
    # # Generate ANS ID from URL
    # image_url = fixture_data["content"]["url"]
    # ans_id = generate_ans_id(image_url.lower(), org)
    #
    # converted = ImageConverter(
    #     org=org,
    #     env=env,
    #     ans_id=ans_id,
    #     source_data=fixture_data["content"],
    # )
    # converted.build_ans()
    # print(f"ANS ID: {converted.ans['_id']}")
    # print(f"Image URL: {converted.ans['additional_properties']['originalUrl']}")
    # print(f"Original Name: {converted.ans['additional_properties']['originalName']}")

    # ============================================================================
    # EXAMPLE 3: Convert image with optional fields
    # ============================================================================
    # print("\n=== Example 3: Convert image with optional fields ===")
    # image_url = "https://images.pexels.com/photos/177809/pexels-photo-177809.jpeg"
    # ans_id = generate_ans_id(image_url.lower(), org)
    #
    # source_data = {"url": image_url}
    # converted = ImageConverter(
    #     org=org,
    #     env=env,
    #     ans_id=ans_id,
    #     source_data=source_data,
    # )
    #
    # # Set optional fields before building
    # converted.set_caption("A beautiful landscape photo")
    # converted.set_alt_text("Mountain landscape at sunset")
    # converted.set_subtitle("Featured Image")
    # converted.set_publish_date("2024-01-15")
    #
    # converted.build_ans()
    # print("Image with optional fields:")
    # print(f"  Caption: {converted.ans.get('caption', 'N/A')}")
    # print(f"  Alt Text: {converted.ans.get('alt_text', 'N/A')}")
    # print(f"  Subtitle: {converted.ans.get('subtitle', 'N/A')}")
    # print(f"  Publish Date: {converted.ans.get('publish_date', 'N/A')}")

    # ============================================================================
    # EXAMPLE 4: Create Migration Center payload for image
    # ============================================================================
    # print("\n=== Example 4: Create Migration Center payload for image ===")
    # image_url = "https://images.pexels.com/photos/177809/pexels-photo-177809.jpeg"
    # ans_id = generate_ans_id(image_url.lower(), org)
    #
    # source_data = {"url": image_url}
    # converted = ImageConverter(
    #     org=org,
    #     env=env,
    #     ans_id=ans_id,
    #     source_data=source_data,
    # )
    # converted.build_ans()
    #
    # # Migration Center payload structure for images
    # mc_payload = {
    #     "ANS": converted.ans,
    #     "arcAdditionalProperties": {}  # Images use empty dict
    # }
    #
    # print("Migration Center Payload:")
    # print(f"  ANS._id: {mc_payload['ANS']['_id']}")
    # print(f"  ANS.type: {mc_payload['ANS']['type']}")
    # print(f"  ANS.additional_properties.originalUrl: {mc_payload['ANS']['additional_properties']['originalUrl']}")
    # print(f"  arcAdditionalProperties: {mc_payload['arcAdditionalProperties']}")

    # ============================================================================
    # EXAMPLE 5: Convert multiple images
    # ============================================================================
    # print("\n=== Example 5: Convert multiple images ===")
    # image_urls = [
    #     "https://images.pexels.com/photos/177809/pexels-photo-177809.jpeg",
    #     "https://images.pexels.com/photos/416160/pexels-photo-416160.jpeg",
    #     "https://images.pexels.com/photos/96428/pexels-photo-96428.jpeg",
    # ]
    #
    # converted_images = []
    # for url in image_urls:
    #     ans_id = generate_ans_id(url.lower(), org)
    #     source_data = {"url": url}
    #     converted = ImageConverter(
    #         org=org,
    #         env=env,
    #         ans_id=ans_id,
    #         source_data=source_data,
    #     )
    #     converted.build_ans()
    #     converted_images.append({
    #         "ANS": converted.ans,
    #         "arcAdditionalProperties": {}
    #     })
    #     print(f"Converted: {url} -> {ans_id}")
    #
    # print(f"\nTotal images converted: {len(converted_images)}")

    # ============================================================================
    # EXAMPLE 6: Test image with distributor (wire content)
    # ============================================================================
    # print("\n=== Example 6: Test image with distributor ===")
    # image_url = "https://images.pexels.com/photos/177809/pexels-photo-177809.jpeg"
    # ans_id = generate_ans_id(image_url.lower(), org)
    #
    # source_data = {"url": image_url}
    # converted = ImageConverter(
    #     org=org,
    #     env=env,
    #     ans_id=ans_id,
    #     source_data=source_data,
    # )
    #
    # # Set distributor (for wire content restrictions)
    # converted.set_distributor("TWP")
    # converted.build_ans()
    #
    # if "distributor" in converted.ans:
    #     print(f"Distributor: {converted.ans['distributor']}")
    # else:
    #     print("No distributor set")

    # ============================================================================
    # EXAMPLE 7: Test unpublished image
    # ============================================================================
    # print("\n=== Example 7: Test unpublished image ===")
    # image_url = "https://images.pexels.com/photos/177809/pexels-photo-177809.jpeg"
    # ans_id = generate_ans_id(image_url.lower(), org)
    #
    # source_data = {"url": image_url}
    # converted = ImageConverter(
    #     org=org,
    #     env=env,
    #     ans_id=ans_id,
    #     source_data=source_data,
    # )
    #
    # # Set as unpublished
    # converted.set_unpublished(do=True)
    # converted.build_ans()
    #
    # print(f"Published: {converted.ans['additional_properties']['published']}")

    # ============================================================================
    # EXAMPLE 8: Test image with expiration date
    # ============================================================================
    # print("\n=== Example 8: Test image with expiration date ===")
    # image_url = "https://images.pexels.com/photos/177809/pexels-photo-177809.jpeg"
    # ans_id = generate_ans_id(image_url.lower(), org)
    #
    # source_data = {"url": image_url}
    # converted = ImageConverter(
    #     org=org,
    #     env=env,
    #     ans_id=ans_id,
    #     source_data=source_data,
    # )
    #
    # # Set expiration date (for wire content with usage restrictions)
    # converted.set_expiration_date("2025-12-31")
    # converted.build_ans()
    #
    # if "expiration_date" in converted.ans["additional_properties"]:
    #     print(f"Expiration Date: {converted.ans['additional_properties']['expiration_date']}")
    # else:
    #     print("No expiration date set")

    # ============================================================================
    # EXAMPLE 9: Inspect full ANS structure
    # ============================================================================
    # print("\n=== Example 9: Inspect full ANS structure ===")
    # image_url = "https://images.pexels.com/photos/177809/pexels-photo-177809.jpeg"
    # ans_id = generate_ans_id(image_url.lower(), org)
    #
    # source_data = {"url": image_url}
    # converted = ImageConverter(
    #     org=org,
    #     env=env,
    #     ans_id=ans_id,
    #     source_data=source_data,
    # )
    # converted.build_ans()
    #
    # print("Full ANS structure:")
    # pprint.pprint(converted.ans)

    # ============================================================================
    # EXAMPLE 10: Production environment
    # ============================================================================
    # print("\n=== Example 10: Production environment ===")
    # # Override env for production (or use ENV=production in .env)
    # prod_env = config("ENV", "production")
    # prod_org = config("ORG", "cetest")
    #
    # image_url = "https://images.pexels.com/photos/177809/pexels-photo-177809.jpeg"
    # ans_id = generate_ans_id(image_url.lower(), prod_org)
    #
    # source_data = {"url": image_url}
    #
    # converted = ImageConverter(
    #     org=prod_org,
    #     env=prod_env,
    #     ans_id=ans_id,
    #     source_data=source_data,
    # )
    # converted.build_ans()
    #
    # print(f"Owner ID: {converted.ans['owner']['id']}")  # Should be org, not sandbox.org
