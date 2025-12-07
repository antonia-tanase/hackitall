"""Shared API utilities for SerpAPI and Overpass queries."""

import requests
from serpapi import GoogleSearch
from urllib.parse import urlparse


def overpass_query(query: str):
    """Execute a raw Overpass API query."""
    url = "https://overpass-api.de/api/interpreter"
    response = requests.post(url, data=query)
    response.raise_for_status()
    return response.json()


def overpass_req(text: dict, black_list: bool):
    """Query Overpass API for locations.

    Args:
        text: Dict with query parameters (e.g., {"name": "H&M"} or {"amenity": "cafe"})
        black_list: If True, search by name in wide area. If False, search by tags locally.

    Returns:
        List of OSM elements matching the query
    """
    if black_list:
        name = text["name"]
        filters = f"[\"name\"=\"{name}\"]"
        query = f"[out:json];node{filters}(around:500000,45.9432,24.9668);out;"
    else:
        filters = "".join([f'["{k}"="{v}"]' for k, v in text.items()])
        query = f"[out:json];node{filters}(around:15000,44.4268,26.1025);out;"

    data = overpass_query(query)
    return data["elements"]


def serp_req(text: str):
    """Search Google via SerpAPI.

    Args:
        text: Search query string

    Returns:
        Tuple of (sites dict, all_products list)
    """
    all_products = []
    sites = {}  # {link: {name, count, locations}}

    for i in range(0, 2):
        params = {
            "engine": "google",
            "q": text,
            "start": i * 10,
            "location": "Bucharest, Romania",
            "api_key": "bb29cdf48ca2cd1b1f40e067460118311afaab9e2e85fb66fb82316fb8874320"
        }

        search = GoogleSearch(params)
        results = search.get_dict()

        if "inline_images" in results:
            inline_img = results["inline_images"]
            for prod in inline_img:
                parsed = urlparse(prod["source"])
                link_site = f"{parsed.scheme}://{parsed.netloc}"
                if link_site not in sites:
                    name = prod["source_name"]
                    count = 1
                    locations = overpass_req({"name": name}, True)
                    sites[link_site] = {"name": name, "count": count, "locations": locations}
                else:
                    sites[link_site]["count"] = sites[link_site]["count"] + 1

                x = {"link_prod": prod["source"], "image_prod": prod["original"], "link_site": link_site}
                all_products.append(x)

        if "organic_results" in results:
            organic_res = results["organic_results"]
            for prod in organic_res:
                parsed = urlparse(prod["link"])
                link_site = f"{parsed.scheme}://{parsed.netloc}"
                if link_site not in sites:
                    name = prod["source"]
                    count = 1
                    locations = overpass_req({"name": name}, True)
                    sites[link_site] = {"name": name, "count": count, "locations": locations}
                else:
                    sites[link_site]["count"] = sites[link_site]["count"] + 1

                image_prod = prod["thumbnail"] if "thumbnail" in prod else None
                x = {"link_prod": prod["link"], "image_prod": image_prod, "link_site": link_site}
                all_products.append(x)

    return sites, all_products
