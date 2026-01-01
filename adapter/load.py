import requests
import json
from decouple import config

def migration_center_to_arcxp(mc_payload, org, env, arc_auth_header):
    org = f"sandbox.{org}" if env == "sandbox" else org
    mc_url = f"https://api.{org}.arcpublishing.com/migrations/v3/content/ans"
    req = requests.post(mc_url, json=mc_payload, headers=arc_auth_header, timeout=30)

    if req.ok:
        data = req.json()
        print(data)
    else:
        print(req.status_code, req.text)

def migration_center_to_arcxp_bulk(mc_payload, org, env, website, story_arc_id, arc_auth_header):
    org = f"sandbox.{org}" if env == "sandbox" else org
    mc_url = f"https://api.{org}.arcpublishing.com/migrations/v3/content/ans/bulk"
    bulk_payload = {"defaultPriority": "historical", "defaultWebsite": website, "defaultGroupId": f"story_{story_arc_id}", "content": mc_payload}
    req = requests.post(mc_url, json=bulk_payload, headers=arc_auth_header, timeout=120)

    # TODO if there are more than 50 items in mc_payload, break the payload into parts of less than 50 and submit each payload as its own request
    if req.ok:
        data = req.json()
        print(data)
    else:
        print(req.status_code, req.text)

if __name__ == "__main__":
    from pathlib import Path

    org = "cetest"
    env = "sandbox"
    token = config("BEARER_TOKEN")
    website="cetest"
    arc_auth_header = {"Authorization": f"Bearer {token}"}
    current_dir = Path(__file__).parent

    # convert fake-news article
    fixture_path = (
        current_dir.parent
        / "fixtures"
        / "fake_news_with_content_image_mc_bulk.json"
    )
    with open(fixture_path, "r") as f:
        fixture_data = json.load(f)

    migration_center_to_arcxp_bulk(fixture_data, org, env, website, "URIPFYZ74ZKOHPFX4B4Y7ESISA", arc_auth_header)