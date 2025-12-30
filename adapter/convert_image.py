import datetime
import pprint

import arrow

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
                "published": True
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
        # fake-news images will all come in as published by default. Use this to switch that flagg to unpublished instead.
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
    org = "cetest"
    env = "sandbox"

    fixture_data = {
        "ans_id": "fake-ans-id",
        "content": {
            "url": "https://images.pexels.com/photos/177809/pexels-photo-177809.jpeg"
        },
        "converter": "ImageConverter"
    }
    converted = ImageConverter(
        org=org,
        env=env,
        ans_id=fixture_data["ans_id"],
        source_data=fixture_data["content"],
    )
    print("-- fake news image --")
    converted.build_ans()
    print(converted.ans)
