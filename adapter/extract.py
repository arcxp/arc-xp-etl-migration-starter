import requests


def extract_cms_source():
    return_data = {}
    source_url = "http://127.0.0.1:8000/"
    req = requests.get(source_url)
    # connect to fake-news and fetch cms items
    if req.ok:
        return_data = req.json()
    return return_data


if __name__ == "__main__":
    extract = extract_cms_source()
    print(extract)
