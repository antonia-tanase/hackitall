"""Big site detection and blacklist generation."""

from urllib.parse import urlparse
from collections import Counter

from api_utils import overpass_req, serp_req


def extract_domain(url):
    """Extract clean domain from URL"""
    parsed = urlparse(url)
    domain = parsed.netloc or parsed.path
    # Remove www. prefix
    domain = domain.replace('www.', '')
    return domain


def count_products_per_site(products_data):
    """Count number of products per site from product_links list"""
    sites = []
    for product in products_data:
        # if 'link_site' in product:
        domain = extract_domain(product)
        name = extract_domain(products_data[product]['name'])
        sites.append((domain, name))

    return Counter(sites)


def check_osm_locations(site_name, country_code='RO'):
    """
    Query OpenStreetMap Nominatim API for physical locations
    site_name: company/brand name to search
    country_code: ISO country code (default: Romania)
    """
    return len(overpass_req({"name": site_name}, True))


def analyze_sites(products_data, thresholds=None):
    """
    Main analysis function
    thresholds: dict with 'products', 'locations', 'ads' keys
    """
    if thresholds is None:
        thresholds = {
            'products': 5,      # Sites with 5+ products in dataset
            'locations': 3,     # Sites with 3+ physical locations
            'sites': 4
        }

    # Count products per site
    product_counts = count_products_per_site(products_data)

    results = {}

    for (domain, name), product_count in product_counts.items():
        print(f"\nAnalyzing {domain}...")

        site_info = {
            'domain': domain,
            'product_count': product_count,
            'is_big': False,
            'reasons': []
        }

        # Check 1: Number of products found on search
        if product_count >= thresholds['products']:
            site_info['is_big'] = True
            site_info['reasons'].append(
                f"High product count: {product_count} products"
            )

        # Check 2: OSM locations
        osm_count = check_osm_locations(name)
        site_info['osm_locations'] = osm_count

        if osm_count >= thresholds['locations']:
            site_info['is_big'] = True
            site_info['reasons'].append(
                f"Multiple locations: {osm_count} found on OSM"
            )

        # Check 3: How many link redirect to actual site
        # DISABLED: This causes O(n²) API calls - one full serp_req per domain!
        # serp_res_sites, serp_res_prod = serp_req(name)
        # count_site = 0
        # for prod in serp_res_prod:
        #     if prod["link_site"] == domain:
        #         count_site += 1
        #
        # if count_site >= thresholds['sites']:
        #     site_info['is_big'] = True
        #     site_info['reasons'].append(
        #         f"Redirects: {count_site} found on Serp"
        #     )

        results[domain] = site_info

    return results


def generate_blacklist(results):
    """Generate list of big sites to blacklist"""
    blacklist = [
        domain for domain, info in results.items()
        if info['is_big']
    ]
    return blacklist

def filter_products(products_data, blacklist):
    """Filter out products from blacklisted sites"""
    filtered = []
    removed_count = 0

    for product in products_data:
        # product is a dict with link_site key - extract domain from that
        domain = extract_domain(product.get("link_site", ""))
        if domain not in blacklist:
            filtered.append(product)
        else:
            removed_count += 1

    print(f"\n Filtered {removed_count} products from {len(blacklist)} blacklisted sites")
    print(f" Kept {len(filtered)} products from small retailers")

    return filtered


def print_report(results):
    """Print formatted analysis report"""
    print("\n" + "=" * 70)
    print("BIG SITE DETECTION REPORT")
    print("=" * 70)

    big_sites = [d for d, info in results.items() if info['is_big']]
    small_sites = [d for d, info in results.items() if not info['is_big']]

    print(f"\n BIG SITES (to blacklist): {len(big_sites)}")
    for domain in sorted(big_sites):
        info = results[domain]
        print(f"\n  * {domain}")
        print(f"    Products: {info['product_count']}")
        print(f"    OSM Locations: {info.get('osm_locations', 'N/A')}")
        print(f"    Ads/Tracking: {info.get('ads_count', 'N/A')}")
        for reason in info['reasons']:
            print(f"    x {reason}")

    print(f"\n\n SMALL SITES (keep): {len(small_sites)}")
    for domain in sorted(small_sites):
        info = results[domain]
        print(f"  * {domain} ({info['product_count']} products)")

    print("\n" + "=" * 70)
