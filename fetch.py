import time
from datetime import datetime, timezone

import requests

URL = "https://api.fatsoma.com/v1/events"
PAGE_ID = "cf1c5642-94c6-4078-a72a-125d49a7b90d"
HEADERS = {"User-Agent": "ticket-management-tool/0.1 (personal monitor)"}
PAGE_DELAY_SECONDS = 2  # pause between pages so we stay polite
MAX_PAGES = 20  # safety stop in case links.next ever loops


def fetch_page(url, params=None):
    r = requests.get(url, params=params, headers=HEADERS, timeout=10)
    r.raise_for_status()
    return r.json()


def fetch_events():
    """Fetch every page of events and merge them into one JSON:API payload.

    Page 1 is requested with our params. After that we follow links.next,
    which already has all the params baked into the URL.
    """
    params = {
        "filter[status]": "active",
        "filter[page.id]": PAGE_ID,
        "filter[ends-at][gte]": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
        "include": "location,ticket-options",
        "page[number]": 1,
        "page[size]": 12,
        "sort": "starts-at-day,relevance",
        "with-co-promoted": "true",
    }

    merged = {"data": [], "included": []}
    seen_included = set()  # the same location/ticket can appear on several pages

    page = fetch_page(URL, params)
    for page_number in range(1, MAX_PAGES + 1):
        merged["data"].extend(page.get("data", []))
        for item in page.get("included", []):
            key = (item["type"], item["id"])
            if key not in seen_included:
                seen_included.add(key)
                merged["included"].append(item)

        next_url = (page.get("links") or {}).get("next")
        if not next_url:
            break
        time.sleep(PAGE_DELAY_SECONDS)
        page = fetch_page(next_url)

    return merged


if __name__ == "__main__":
    payload = fetch_events()
    print(f"{len(payload['data'])} events, {len(payload['included'])} included objects")
