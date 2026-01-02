import json
import pprint
from pathlib import Path

import requests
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


def migration_center_to_arcxp_bulk(
    mc_payload, org, env, website, story_arc_id, arc_auth_header
):
    org = f"sandbox.{org}" if env == "sandbox" else org
    mc_url = f"https://api.{org}.arcpublishing.com/migrations/v3/content/ans/bulk"
    bulk_payload = {
        "defaultPriority": "historical",
        "defaultWebsite": website,
        "defaultGroupId": f"story_{story_arc_id}",
        "content": mc_payload,
    }
    req = requests.post(mc_url, json=bulk_payload, headers=arc_auth_header, timeout=120)

    # Note: The Bulk Migration Center API has a 50-item limit per request.
    # If you have more than 50 items, you need to chunk them manually.
    # The Temporal adapter (adapter_temporal/activities.py) implements automatic chunking.
    if req.ok:
        data = req.json()
        print(data)
    else:
        print(req.status_code, req.text)


if __name__ == "__main__":
    """
    Test examples for loading content to Arc XP via Migration Center API.

    Uncomment the examples you want to run. Each example demonstrates different
    aspects of loading content:
    - Single item loading
    - Bulk loading (multiple items)

    NOTE: These examples require a valid BEARER_TOKEN in your .env file.
    """
    org = config("ORG", "cetest")
    env = config("ENV", "sandbox")
    website = config("WEBSITE", "cetest")
    token = config("BEARER_TOKEN", default="")
    if not token:
        raise ValueError(
            "BEARER_TOKEN environment variable is required. "
            "Please set it in your .env file."
        )
    arc_auth_header = {"Authorization": f"Bearer {token}"}
    current_dir = Path(__file__).parent
    fixtures_dir = current_dir.parent / "fixtures"

    # ============================================================================
    # EXAMPLE 1: Load a single item (non-bulk endpoint)
    # ============================================================================
    # print("\n=== Example 1: Load a single item ===")
    # fixture_path = fixtures_dir / "fake_news_with_content_image_mc.json"
    # with open(fixture_path, "r") as f:
    #     single_payload = json.load(f)
    #
    # print("Loading single item to Arc XP...")
    # migration_center_to_arcxp(single_payload, org, env, arc_auth_header)

    # ============================================================================
    # EXAMPLE 2: Load multiple items using bulk endpoint
    # ============================================================================
    print("\n=== Example 2: Load multiple items using bulk endpoint ===")
    fixture_path = fixtures_dir / "fake_news_with_content_image_mc_bulk.json"
    with open(fixture_path, "r") as f:
        bulk_payload = json.load(f)

    # The story_arc_id should match the story's ANS ID in the payload
    story_arc_id = "URIPFYZ74ZKOHPFX4B4Y7ESISA"

    print(f"Loading {len(bulk_payload)} items to Arc XP (bulk)...")
    print(f"Story Arc ID: {story_arc_id}")
    migration_center_to_arcxp_bulk(
        bulk_payload, org, env, website, story_arc_id, arc_auth_header
    )

    # ============================================================================
    # EXAMPLE 3: Handle 50-item limit (manual chunking)
    # ============================================================================
    # print("\n=== Example 6: Handle 50-item limit (manual chunking) ===")
    # # Note: The bulk endpoint has a 50-item limit per request
    # # If you have more than 50 items, you need to chunk them
    #
    # fixture_path = fixtures_dir / "fake_news_with_content_image_mc_bulk.json"
    # with open(fixture_path, "r") as f:
    #     bulk_payload = json.load(f)
    #
    # # Simulate having more than 50 items (for demonstration)
    # # In practice, you'd have a large payload
    # chunk_size = 50
    # story_arc_id = "URIPFYZ74ZKOHPFX4B4Y7ESISA"
    #
    # if len(bulk_payload) > chunk_size:
    #     print(f"Payload has {len(bulk_payload)} items, chunking into batches of {chunk_size}...")
    #     for i in range(0, len(bulk_payload), chunk_size):
    #         chunk = bulk_payload[i:i + chunk_size]
    #         chunk_num = (i // chunk_size) + 1
    #         print(f"\nLoading chunk {chunk_num} ({len(chunk)} items)...")
    #         migration_center_to_arcxp_bulk(chunk, org, env, website, story_arc_id, arc_auth_header)
    # else:
    #     print(f"Payload has {len(bulk_payload)} items (within {chunk_size} limit)")
    #     migration_center_to_arcxp_bulk(bulk_payload, org, env, website, story_arc_id, arc_auth_header)
