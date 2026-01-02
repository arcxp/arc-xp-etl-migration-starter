import requests


def extract_cms_source():
    """
    CUSTOMIZE: Replace this function to connect to your CMS API.
    
    This function should:
    1. Connect to your CMS API endpoint
    2. Authenticate if required
    3. Return a list of content items from your CMS
    
    Returns:
        list: List of content items (dicts) from your CMS
    """
    return_data = {}
    # TODO: Replace with your CMS API endpoint
    source_url = "http://127.0.0.1:8000/"
    # TODO: Add authentication headers if needed
    # headers = {"Authorization": "Bearer YOUR_TOKEN"}
    req = requests.get(source_url)  # Add headers=headers if using auth
    # connect to fake-news and fetch cms items
    if req.ok:
        return_data = req.json()
    return return_data


if __name__ == "__main__":
    """
    Test examples for extracting content from your CMS.
    
    Uncomment the examples you want to run. Each example demonstrates different
    aspects of content extraction:
    - Basic extraction
    - Inspecting extracted data
    - Error handling
    - Authentication
    - Pagination
    """
    import pprint
    import json
    from pathlib import Path

    # ============================================================================
    # EXAMPLE 1: Basic extraction
    # ============================================================================
    print("\n=== Example 1: Basic extraction ===")
    extract = extract_cms_source()
    print(f"Extracted {len(extract) if isinstance(extract, list) else 'unknown'} items")
    if isinstance(extract, list) and len(extract) > 0:
        print(f"First item keys: {list(extract[0].keys())}")

    # ============================================================================
    # EXAMPLE 2: Inspect extracted data structure
    # ============================================================================
    # print("\n=== Example 2: Inspect extracted data structure ===")
    # extract = extract_cms_source()
    # 
    # if isinstance(extract, list):
    #     print(f"Total items: {len(extract)}")
    #     if len(extract) > 0:
    #         print("\nFirst item structure:")
    #         pprint.pprint(extract[0])
    #         print("\nFirst item keys:")
    #         for key in extract[0].keys():
    #             print(f"  - {key}")
    # else:
    #     print(f"Unexpected data type: {type(extract)}")
    #     print("Data:", extract)

    # ============================================================================
    # EXAMPLE 3: Error handling
    # ============================================================================
    # print("\n=== Example 4: Error handling ===")
    # try:
    #     extract = extract_cms_source()
    #     if not extract:
    #         print("Warning: Empty response from CMS")
    #     elif not isinstance(extract, list):
    #         print(f"Warning: Expected list, got {type(extract)}")
    #     else:
    #         print(f"Successfully extracted {len(extract)} items")
    # except requests.exceptions.ConnectionError:
    #     print("Error: Could not connect to CMS. Is the fake-news service running?")
    #     print("Start it with: fastapi dev fake-news/main.py")
    # except requests.exceptions.Timeout:
    #     print("Error: Request timed out")
    # except requests.exceptions.RequestException as e:
    #     print(f"Error: {e}")
    # except json.JSONDecodeError:
    #     print("Error: Response is not valid JSON")

    # ============================================================================
    # EXAMPLE 4: Extract with authentication (customize for your CMS)
    # ============================================================================
    # print("\n=== Example 5: Extract with authentication ===")
    # # This example shows how to customize extract_cms_source() for authentication
    # # Uncomment and modify for your CMS
    # 
    # # from decouple import config
    # # source_url = "https://your-cms-api.com/content"
    # # token = config("CMS_API_TOKEN")
    # # headers = {"Authorization": f"Bearer {token}"}
    # # 
    # # req = requests.get(source_url, headers=headers, timeout=30)
    # # if req.ok:
    # #     extract = req.json()
    # #     print(f"Extracted {len(extract)} items with authentication")
    # # else:
    # #     print(f"Error: {req.status_code} - {req.text}")

    # ============================================================================
    # EXAMPLE 5: Extract with pagination (customize for your CMS)
    # ============================================================================
    # print("\n=== Example 6: Extract with pagination ===")
    # # This example shows how to handle paginated APIs
    # # Uncomment and modify for your CMS
    # 
    # # all_items = []
    # # page = 1
    # # page_size = 100
    # # 
    # # while True:
    # #     source_url = f"http://127.0.0.1:8000/?page={page}&size={page_size}"
    # #     req = requests.get(source_url)
    # #     if req.ok:
    # #         data = req.json()
    # #         items = data.get("items", [])
    # #         if not items:
    # #             break
    # #         all_items.extend(items)
    # #         print(f"Fetched page {page}: {len(items)} items")
    # #         page += 1
    # #     else:
    # #         break
    # # 
    # # print(f"\nTotal items extracted: {len(all_items)}")

