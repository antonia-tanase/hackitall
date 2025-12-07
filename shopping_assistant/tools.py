"""Mock tools for the shopping assistant.

These will be replaced with real API calls later.
"""

from typing import Any
from urllib.parse import urlparse

from models import CartItem, Place, Product, ShoppingCart
from api_utils import overpass_req, serp_req
from diana import analyze_sites, generate_blacklist, filter_products
from scoring import compute_site_scores, compute_product_scores


def search_products_real(query: str) -> dict:
    """
    Search products via SerpAPI, return full JSON for frontend.

    Args:
        query: Natural language search query

    Returns:
        Dict with products, count, and sites data for frontend rendering
    """
    import random

    sites, all_products = serp_req(query)
    analyzed_data = analyze_sites(sites)
    blacklist = generate_blacklist(analyzed_data)
    filtered_prod = filter_products(all_products, blacklist)

    domain_flag: dict[str, int] = {domain: 0 for domain in sites}
    site_scores, _ = compute_site_scores(domain_flag)
    product_links = [prod["link_prod"] for prod in filtered_prod]
    product_to_domain: dict[str, str] = {
        url: urlparse(url).netloc for url in product_links
    }

    product_scores, _ = compute_product_scores(
        product_links,
        product_to_domain,
        site_scores,
    )

    sorted_scores = sorted(product_scores.items(), key=lambda x: x[1], reverse=True)
    final_scores = sorted_scores[0:5]


    product_lookup = {p["link_prod"]: p for p in filtered_prod}
    final_products = [product_lookup[url] for url, score in final_scores]


    # Add site info to each product
    enriched_products = []
    for product in final_products:
        site_info = sites.get(product["link_site"], {})
        enriched_products.append({
            "product_id": product["link_prod"],  # URL as ID
            "link": product["link_prod"],
            "image": product["image_prod"],
            "price": round(random.uniform(30, 150), 2),  # Mock price $30-$150
            "store_name": site_info.get("name", "Unknown"),
            "store_site": product["link_site"],
            "store_locations": site_info.get("locations", []),
            "store_product_count": site_info.get("count", 0),
        })

    return {
        "products": enriched_products,
        "count": len(enriched_products),
        "sites": sites,  # Full site data for frontend
    }


# =============================================================================
# MOCK PRODUCT DATABASE
# =============================================================================

MOCK_PRODUCTS: list[Product] = [
    # Cotton Shirts
    Product(
        id="shirt-001",
        name="Heritage Cotton Tee",
        description="Classic 100% organic cotton t-shirt, handcrafted with attention to detail. "
        "Pre-shrunk and garment-dyed for a lived-in feel.",
        price=45.00,
        material="100% organic cotton",
        made_in="Portland, Oregon",
        is_local=True,
        is_ethical=True,
        category="shirts",
        colors=["Natural White", "Sage Green", "Dusty Rose", "Charcoal"],
        sizes=["XS", "S", "M", "L", "XL"],
        store_name="Green Thread Co.",
        store_description="Family-owned since 2015, committed to sustainable fashion.",
        store_location="Portland, OR",
        is_family_owned=True,
    ),
    Product(
        id="shirt-002",
        name="Artisan Button-Down",
        description="Elegant button-down shirt made from 100% cotton grown by local farmers. "
        "Features hand-stitched buttons from recycled materials.",
        price=78.00,
        material="100% locally-sourced cotton",
        made_in="Austin, Texas",
        is_local=True,
        is_ethical=True,
        category="shirts",
        colors=["Classic White", "Light Blue", "Cream"],
        sizes=["S", "M", "L", "XL", "XXL"],
        store_name="Lone Star Threads",
        store_description="Texas-proud clothiers supporting local cotton farmers.",
        store_location="Austin, TX",
        is_family_owned=True,
    ),
    Product(
        id="shirt-003",
        name="Urban Comfort Henley",
        description="Relaxed-fit henley with a modern cut. Made from premium cotton "
        "in a zero-waste facility.",
        price=52.00,
        material="100% premium cotton",
        made_in="Brooklyn, New York",
        is_local=True,
        is_ethical=True,
        category="shirts",
        colors=["Midnight Blue", "Forest Green", "Burgundy", "Black"],
        sizes=["S", "M", "L", "XL"],
        store_name="Borough Made",
        store_description="Small-batch clothing made in Brooklyn with love.",
        store_location="Brooklyn, NY",
        is_family_owned=False,
    ),
    Product(
        id="shirt-004",
        name="Mountain Cotton Flannel",
        description="Warm and cozy flannel shirt, perfect for cooler weather. "
        "Double-brushed for extra softness.",
        price=65.00,
        material="100% cotton flannel",
        made_in="Denver, Colorado",
        is_local=True,
        is_ethical=True,
        category="shirts",
        colors=["Red Plaid", "Blue Plaid", "Green Plaid", "Grey Plaid"],
        sizes=["S", "M", "L", "XL", "XXL"],
        store_name="Rocky Mountain Wear",
        store_description="Outdoor apparel crafted in Colorado since 1998.",
        store_location="Denver, CO",
        is_family_owned=True,
    ),
    Product(
        id="shirt-005",
        name="Coastal Linen-Cotton Blend",
        description="Lightweight summer shirt with a relaxed beach vibe. "
        "Breathable blend perfect for warm days.",
        price=58.00,
        material="70% cotton, 30% linen",
        made_in="San Diego, California",
        is_local=True,
        is_ethical=True,
        category="shirts",
        colors=["Ocean Blue", "Sandy Beige", "Coral", "White"],
        sizes=["XS", "S", "M", "L", "XL"],
        store_name="Pacific Stitch",
        store_description="California lifestyle clothing, sustainably made.",
        store_location="San Diego, CA",
        is_family_owned=False,
    ),
    # Non-cotton alternatives for variety
    Product(
        id="shirt-006",
        name="Eco Bamboo Tee",
        description="Super soft bamboo fiber t-shirt with natural antibacterial properties.",
        price=42.00,
        material="95% bamboo viscose, 5% spandex",
        made_in="Seattle, Washington",
        is_local=True,
        is_ethical=True,
        category="shirts",
        colors=["Moss", "Slate", "Oatmeal"],
        sizes=["S", "M", "L", "XL"],
        store_name="Evergreen Apparel",
        store_description="Eco-conscious basics from the Pacific Northwest.",
        store_location="Seattle, WA",
        is_family_owned=True,
    ),
    # Pants
    Product(
        id="pants-001",
        name="Workwear Cotton Chinos",
        description="Durable everyday chinos made from heavyweight organic cotton. "
        "Built to last with reinforced stitching.",
        price=89.00,
        material="100% organic cotton twill",
        made_in="Detroit, Michigan",
        is_local=True,
        is_ethical=True,
        category="pants",
        colors=["Khaki", "Navy", "Olive", "Black"],
        sizes=["28", "30", "32", "34", "36", "38"],
        store_name="Motor City Garments",
        store_description="American-made workwear with a heritage feel.",
        store_location="Detroit, MI",
        is_family_owned=True,
    ),
    Product(
        id="pants-002",
        name="Artisan Denim Jeans",
        description="Selvedge denim jeans crafted by skilled artisans. "
        "Raw denim that develops unique character over time.",
        price=145.00,
        material="100% cotton selvedge denim",
        made_in="Los Angeles, California",
        is_local=True,
        is_ethical=True,
        category="pants",
        colors=["Indigo", "Black", "Light Wash"],
        sizes=["28", "30", "32", "34", "36"],
        store_name="LA Denim Works",
        store_description="Hand-crafted jeans made in downtown LA.",
        store_location="Los Angeles, CA",
        is_family_owned=False,
    ),
]


# =============================================================================
# MOCK PLACES DATABASE
# =============================================================================

MOCK_PLACES: list[Place] = [
    # Cafes
    Place(
        id="cafe-001",
        name="The Cozy Bean",
        description="Artisan coffee roasted in-house daily. Known for their signature lavender latte and freshly baked pastries.",
        place_type="cafe",
        address="123 Main Street",
        distance_km=0.3,
        rating=4.7,
        review_count=234,
        price_level="$$",
        is_local=True,
        is_family_owned=True,
        specialties=["Lavender Latte", "Sourdough Croissants", "Pour-over Coffee"],
        features=["wifi", "outdoor seating", "laptop-friendly", "vegan options"],
        hours="7am-6pm daily",
    ),
    Place(
        id="cafe-002",
        name="Morning Glory Coffee",
        description="Bright and airy cafe specializing in single-origin beans sourced directly from farmers.",
        place_type="cafe",
        address="456 Oak Avenue",
        distance_km=0.8,
        rating=4.5,
        review_count=189,
        price_level="$$",
        is_local=True,
        is_family_owned=False,
        specialties=["Cold Brew", "Avocado Toast", "Matcha Latte"],
        features=["wifi", "outdoor seating", "bike parking"],
        hours="6:30am-5pm Mon-Sat",
    ),
    Place(
        id="cafe-003",
        name="Brew & Page",
        description="Half cafe, half bookstore. Perfect for spending a rainy afternoon with a good book and better coffee.",
        place_type="cafe",
        address="789 Library Lane",
        distance_km=1.2,
        rating=4.8,
        review_count=312,
        price_level="$$",
        is_local=True,
        is_family_owned=True,
        specialties=["Chai Latte", "Book Pairings", "Reading Nooks"],
        features=["wifi", "quiet atmosphere", "book sales", "cozy seating"],
        hours="8am-9pm daily",
    ),
    # Restaurants
    Place(
        id="restaurant-001",
        name="Farm to Fork",
        description="Seasonal menu featuring ingredients from local farms within 50 miles. Menu changes weekly.",
        place_type="restaurant",
        address="234 Green Street",
        distance_km=0.5,
        rating=4.6,
        review_count=456,
        price_level="$$$",
        is_local=True,
        is_family_owned=True,
        specialties=["Seasonal Tasting Menu", "Local Beef", "Garden Salads"],
        features=["reservations recommended", "outdoor patio", "vegetarian menu", "wine list"],
        hours="5pm-10pm Tue-Sun",
    ),
    Place(
        id="restaurant-002",
        name="Mama Rosa's Kitchen",
        description="Authentic Italian recipes passed down through generations. Handmade pasta daily.",
        place_type="restaurant",
        address="567 Olive Court",
        distance_km=0.7,
        rating=4.8,
        review_count=678,
        price_level="$$",
        is_local=True,
        is_family_owned=True,
        specialties=["Fresh Pasta", "Tiramisu", "Sunday Gravy"],
        features=["family-friendly", "takeout", "catering", "private dining"],
        hours="11am-9pm daily",
    ),
    Place(
        id="restaurant-003",
        name="The Green Plate",
        description="Plant-based restaurant proving vegan food can be exciting. Creative dishes that even meat-lovers enjoy.",
        place_type="restaurant",
        address="890 Sprout Street",
        distance_km=1.0,
        rating=4.4,
        review_count=234,
        price_level="$$",
        is_local=True,
        is_family_owned=False,
        specialties=["Jackfruit Tacos", "Mushroom Burger", "Raw Desserts"],
        features=["vegan", "gluten-free options", "sustainable", "compostable packaging"],
        hours="11am-9pm Mon-Sat",
    ),
    Place(
        id="restaurant-004",
        name="Harbor Fresh",
        description="Seafood restaurant with daily catches from local fishermen. Waterfront views and fresh oysters.",
        place_type="restaurant",
        address="12 Dock Way",
        distance_km=1.5,
        rating=4.5,
        review_count=389,
        price_level="$$$",
        is_local=True,
        is_family_owned=True,
        specialties=["Oysters", "Fish & Chips", "Lobster Roll"],
        features=["waterfront", "outdoor seating", "happy hour", "fresh daily"],
        hours="11:30am-10pm daily",
    ),
    # Bakeries
    Place(
        id="bakery-001",
        name="Rise & Shine Bakery",
        description="Early morning bakery with breads baked overnight. Line forms early for their famous sourdough.",
        place_type="bakery",
        address="321 Baker Street",
        distance_km=0.4,
        rating=4.9,
        review_count=567,
        price_level="$",
        is_local=True,
        is_family_owned=True,
        specialties=["Sourdough Bread", "Cinnamon Rolls", "Croissants"],
        features=["early hours", "cash only", "organic flour", "naturally leavened"],
        hours="5am-2pm Tue-Sun",
    ),
    Place(
        id="bakery-002",
        name="Sweet Traditions",
        description="French-trained pastry chef creating European-style pastries and wedding cakes.",
        place_type="bakery",
        address="654 Pastry Lane",
        distance_km=0.9,
        rating=4.7,
        review_count=298,
        price_level="$$",
        is_local=True,
        is_family_owned=False,
        specialties=["Macarons", "Wedding Cakes", "Pain au Chocolat"],
        features=["custom orders", "wedding cakes", "gluten-free options", "delivery"],
        hours="7am-6pm Tue-Sat",
    ),
    # Bars
    Place(
        id="bar-001",
        name="The Craft Corner",
        description="Rotating selection of 24 local craft beers on tap. Knowledgeable staff and flight options.",
        place_type="bar",
        address="111 Hop Street",
        distance_km=0.6,
        rating=4.6,
        review_count=412,
        price_level="$$",
        is_local=True,
        is_family_owned=False,
        specialties=["Local Craft Beer", "Beer Flights", "Pretzel Bites"],
        features=["24 taps", "outdoor seating", "dog-friendly patio", "trivia nights"],
        hours="4pm-midnight Mon-Sat",
    ),
    Place(
        id="bar-002",
        name="Velvet Room",
        description="Speakeasy-style cocktail bar with prohibition-era drinks and live jazz on weekends.",
        place_type="bar",
        address="222 Hidden Alley",
        distance_km=0.8,
        rating=4.7,
        review_count=234,
        price_level="$$$",
        is_local=True,
        is_family_owned=True,
        specialties=["Classic Cocktails", "Old Fashioned", "Live Jazz"],
        features=["live music", "intimate setting", "craft cocktails", "dress code"],
        hours="6pm-2am Thu-Sat",
    ),
    # Bookstores
    Place(
        id="bookstore-001",
        name="Turning Pages",
        description="Independent bookstore with carefully curated selection and passionate staff recommendations.",
        place_type="bookstore",
        address="333 Novel Street",
        distance_km=0.5,
        rating=4.8,
        review_count=345,
        price_level="$$",
        is_local=True,
        is_family_owned=True,
        specialties=["Staff Picks", "Local Authors", "Book Clubs"],
        features=["author events", "book clubs", "special orders", "gift wrapping"],
        hours="10am-8pm daily",
    ),
    # Ice Cream
    Place(
        id="icecream-001",
        name="Scoop Dreams",
        description="Small-batch ice cream made with local dairy. Creative seasonal flavors that change weekly.",
        place_type="ice cream shop",
        address="444 Dairy Drive",
        distance_km=0.3,
        rating=4.9,
        review_count=567,
        price_level="$",
        is_local=True,
        is_family_owned=True,
        specialties=["Honey Lavender", "Brown Butter Cookie", "Seasonal Flavors"],
        features=["dairy-free options", "waffle cones made fresh", "local ingredients"],
        hours="12pm-10pm daily",
    ),
]


# =============================================================================
# TOOL IMPLEMENTATIONS
# =============================================================================


def search_products(query: str) -> list[tuple[Product, float]]:
    """
    Search for products using natural language query (like a search engine).

    Args:
        query: Natural language search query, e.g.,
               "organic cotton tee in charcoal size medium under $50"
               "blue jeans size 32"
               "bamboo shirt from family-owned store"

    Returns:
        List of (product, relevance_score) tuples, sorted by relevance
    """
    import re

    query_lower = query.lower()
    results = []

    # Extract potential size from query (S, M, L, XL, or numeric like 32, 34)
    size_pattern = r'\b(xs|s|m|l|xl|xxl|\d{2})\b'
    size_matches = re.findall(size_pattern, query_lower)

    # Extract price constraint (under $X, below $X, max $X, < $X)
    price_pattern = r'(?:under|below|max|less than|<)\s*\$?(\d+(?:\.\d{2})?)'
    price_match = re.search(price_pattern, query_lower)
    max_price = float(price_match.group(1)) if price_match else None

    # Common color names to look for
    color_keywords = [
        "white", "black", "blue", "red", "green", "yellow", "orange", "purple",
        "pink", "brown", "grey", "gray", "charcoal", "navy", "cream", "beige",
        "khaki", "olive", "burgundy", "coral", "indigo", "rose", "sage", "moss",
        "slate", "oatmeal", "plaid"
    ]
    found_colors = [c for c in color_keywords if c in query_lower]

    # Check for family-owned preference
    # wants_family_owned = any(term in query_lower for term in ["family-owned", "family owned", "family business"])

    for product in MOCK_PRODUCTS:
        # Start with base score
        score = 0.0

        # Must be local and ethical (core values)
        if not product.is_local or not product.is_ethical:
            continue

        # Price filter (hard constraint)
        if max_price and product.price > max_price:
            continue

        # Build searchable text from all product fields
        searchable = " ".join([
            product.name,
            product.description,
            product.material,
            product.category,
            product.store_name,
            product.store_location,
            product.made_in,
            " ".join(product.colors),
        ]).lower()

        # Score based on query term matches
        query_terms = [t for t in query_lower.split() if len(t) > 2 and t not in
                       ["the", "a", "an", "in", "for", "and", "or", "with", "from", "size", "under", "below", "max"]]

        for term in query_terms:
            if term in searchable:
                score += 1.0
            # Partial match bonus
            if term in product.name.lower():
                score += 2.0  # Name matches are more important
            if term in product.material.lower():
                score += 1.5  # Material matches are important

        # Size availability check
        if size_matches:
            size_available = False
            for size in size_matches:
                if size.upper() in [s.upper() for s in product.sizes]:
                    size_available = True
                    score += 3.0  # Big bonus for size match
                    break
            if not size_available:
                continue  # Skip if requested size not available

        # Color match bonus
        for color in found_colors:
            if any(color in c.lower() for c in product.colors):
                score += 2.5

        # Family-owned preference
        # if wants_family_owned:
        #     if product.is_family_owned:
        #         score += 2.0
        #     else:
        #         score -= 1.0

        # Only include if there's some relevance
        if score > 0:
            results.append((product, score))

    # Sort by relevance score (highest first)
    results.sort(key=lambda x: x[1], reverse=True)

    return results


def add_to_cart(
    cart: ShoppingCart,
    product_id: str,
    quantity: int = 1,
    color: str | None = None,
    size: str | None = None,
) -> dict[str, Any]:
    """
    Add a product to the shopping cart.

    Args:
        cart: The current shopping cart
        product_id: ID of the product to add
        quantity: Number of items to add
        color: Selected color
        size: Selected size

    Returns:
        Result dict with success status and message
    """
    # Find the product
    product = None
    for p in MOCK_PRODUCTS:
        if p.id == product_id:
            product = p
            break

    if not product:
        return {
            "success": False,
            "message": f"Product with ID '{product_id}' not found.",
        }

    # Validate color if specified
    if color and not any(color.lower() in c.lower() for c in product.colors):
        return {
            "success": False,
            "message": f"Color '{color}' is not available. Available colors: {', '.join(product.colors)}",
        }

    # Validate size if specified
    if size and size.upper() not in [s.upper() for s in product.sizes]:
        return {
            "success": False,
            "message": f"Size '{size}' is not available. Available sizes: {', '.join(product.sizes)}",
        }

    # Add to cart
    cart_item = CartItem(
        product=product,
        quantity=quantity,
        selected_color=color,
        selected_size=size,
    )
    cart.add_item(cart_item)

    return {
        "success": True,
        "message": f"Added {quantity}x {product.name} to your cart.",
        "cart_total": cart.total,
        "cart_item_count": cart.item_count,
    }


def checkout(cart: ShoppingCart) -> dict[str, Any]:
    """
    Process checkout for the cart.

    Args:
        cart: The shopping cart to checkout

    Returns:
        Result dict with order confirmation
    """
    if not cart.items:
        return {
            "success": False,
            "message": "Your cart is empty. Add some items before checking out.",
        }

    # Generate mock order ID
    import random
    import string

    order_id = "ORD-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))

    # Calculate totals
    subtotal = cart.total
    tax = subtotal * 0.08  # 8% tax
    shipping = 5.99 if subtotal < 75 else 0  # Free shipping over $75
    total = subtotal + tax + shipping

    # Build order summary
    items_summary = []
    for item in cart.items:
        items_summary.append(
            {
                "name": item.product.name,
                "store": item.product.store_name,
                "quantity": item.quantity,
                "color": item.selected_color,
                "size": item.selected_size,
                "price": item.total_price,
            }
        )

    return {
        "success": True,
        "order_id": order_id,
        "message": f"Order {order_id} confirmed! Thank you for supporting small businesses.",
        "items": items_summary,
        "subtotal": subtotal,
        "tax": tax,
        "shipping": shipping,
        "total": total,
        "shipping_note": "Free shipping!" if shipping == 0 else "Standard shipping",
    }


def get_product_by_id(product_id: str) -> Product | None:
    """Get a product by its ID."""
    for p in MOCK_PRODUCTS:
        if p.id == product_id:
            return p
    return None


# Valid place types for search_places
PLACE_TYPES = ["cafe", "restaurant", "bakery", "bar", "bookstore", "ice_cream"]

# Valid distance ranges in km
DISTANCE_RANGES = [0.5, 1.0, 1.5, 2.0, 3.0, 5.0]

# Map our place types to OSM tags (https://wiki.openstreetmap.org/wiki/Map_features)
OSM_PLACE_TYPES = {
    "cafe": {"amenity": "cafe"},
    "restaurant": {"amenity": "restaurant"},
    "bar": {"amenity": "bar"},
    "bakery": {"shop": "bakery"},
    "bookstore": {"shop": "books"},
    "ice_cream": {"amenity": "ice_cream"},
}


def search_places_real(
    place_type: str,
    max_distance_km: float = 1.0,
) -> list[dict]:
    """
    Search for local places via Overpass API using OSM Map Features.

    Args:
        place_type: Type of place. Must be one of:
                   "cafe", "restaurant", "bakery", "bar", "bookstore", "ice_cream"
        max_distance_km: Maximum distance in kilometers (used in Overpass radius)

    Returns:
        List of place dicts from Overpass API
    """
    osm_tags = OSM_PLACE_TYPES.get(place_type.lower())
    if not osm_tags:
        return []

    # Always use black_list=False for place searches
    results = overpass_req(osm_tags, black_list=False)


    # Format results for the agent
    places = []
    for element in results:
        tags = element.get("tags", {})
        places.append({
            "place_id": str(element.get("id", "")),
            "name": tags.get("name", "Unknown"),
            "lat": element.get("lat"),
            "lon": element.get("lon"),
            "place_type": place_type,
            "address": {
                "street": tags.get("addr:street", ""),
                "housenumber": tags.get("addr:housenumber", ""),
                "postcode": tags.get("addr:postcode", ""),
                "city": tags.get("addr:city", ""),
            },
            "opening_hours": tags.get("opening_hours", ""),
            "phone": tags.get("phone", ""),
            "website": tags.get("website", ""),
            "cuisine": tags.get("cuisine", ""),  # For restaurants
            "outdoor_seating": tags.get("outdoor_seating", ""),
        })

    return places


def search_places(
    place_type: str,
    max_distance_km: float = 1.0,
    only_family_owned: bool = False,
) -> list[Place]:
    """
    Search for local places/businesses by type and distance.

    Args:
        place_type: Type of place to search for. Must be one of:
                   "cafe", "restaurant", "bakery", "bar", "bookstore", "ice_cream"
        max_distance_km: Maximum distance in kilometers. Common values:
                        0.5, 1.0, 1.5, 2.0, 3.0, 5.0
        only_family_owned: If True, only return family-owned businesses

    Returns:
        List of matching places, sorted by rating (best first)
    """
    results = []

    # Normalize place type (handle ice_cream vs "ice cream shop")
    normalized_type = place_type.lower().replace("_", " ")
    if normalized_type == "ice cream":
        normalized_type = "ice cream shop"

    for place in MOCK_PLACES:
        # Must be local (our core value)
        if not place.is_local:
            continue

        # Distance filter
        if place.distance_km > max_distance_km:
            continue

        # Place type filter
        if place.place_type != normalized_type:
            continue

        # Family-owned filter
        if only_family_owned and not place.is_family_owned:
            continue

        results.append(place)

    # Sort by rating (highest first), then by distance (closest first)
    results.sort(key=lambda p: (-p.rating, p.distance_km))

    return results


def get_place_by_id(place_id: str) -> Place | None:
    """Get a place by its ID."""
    for p in MOCK_PLACES:
        if p.id == place_id:
            return p
    return None
