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


if __name__ == "__main__":
    from pathlib import Path

    org = "cetest"
    env = "sandbox"
    token = config("BEARER_TOKEN")
    arc_auth_header = {"Authorization": f"Bearer {token}"}
    current_dir = Path(__file__).parent

    # convert fake-news article
    fixture_path = (
        current_dir.parent
        / "fixtures"
        / "fake_news_with_content_image_mc.json"
    )
    with open(fixture_path, "r") as f:
        fixture_data = json.load(f)

    migration_center_to_arcxp(fixture_data, org, env, arc_auth_header)