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
    extract = extract_cms_source()
    print(extract)
