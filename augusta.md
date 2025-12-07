Tot ce am implementat eu este in /shopping_assistant.

Am scris acum si un rezumat cu Claude in Readme.md

Tu in principal presupun ca o sa te concentrezi pe partea de tool calling, adica trebuie sa inlocuiesti:

- tools.py: 
    ```python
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
    <your actual implementation goes here>
    relevance score poti sa scoti daca vrei
    also disregard price for now, daca e il putem adauga dupa ca parametru def search_products(query: str, max_price: int)

    E f importanta documentatia de Args: Returns: ca sa inteleaga modelul cum se folosesc functiile astea
    ```

    ```python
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
        <your actual implementation goes here>
        only family owned am zis ca dispare
        poti sa pui chestia cu smoking / non smoking daca vrei
        La fel, sunt importante args si returns 
        Si la ala cu place_type, da-i lista cu toate variantele posibile in comment efectiv
    ```

- astea in tools.py sunt implementarile efective pentru apelurile de tool

- si mai ai de editat in workflow.py
    - aici sunt niste wrappere pentru ce primeste efectiv modelul
        ```python
                @tool
        def search_products(query: str) -> str:
            """
            Search for products from small, local, ethical businesses using natural language.

            Args:
                query: Natural language search query describing what the user wants.
                    Include all details like size, color, material, price constraints.
                    Examples:
                    - "organic cotton tee in charcoal size medium under $50"
                    - "blue jeans size 32 from family-owned store"
                    - "bamboo shirt in moss color size large"
                    - "warm flannel shirt size XL under $70"

            Returns:
                JSON string with list of matching products sorted by relevance
            """
            results = search_products_fn(query)

            if not results:
                return json.dumps({
                    "products": [],
                    "count": 0,
                    "message": "No products found. Try broader search terms or fewer constraints."
                })

            products_data = []
            for product, score in results[:5]:  # Return top 5 results
                products_data.append(
                    {
                        "product_id": product.id,  # Use this ID for add_item_to_cart
                        "name": product.name,
                        "price_usd": product.price,
                        "material": product.material,
                        "available_colors": product.colors,
                        "available_sizes": product.sizes,
                        "made_in": product.made_in,
                        "store": {
                            "name": product.store_name,
                            "location": product.store_location,
                            "description": product.store_description,
                            "is_family_owned": product.is_family_owned,
                        },
                        "relevance_score": round(score, 1),
                    }
                )

            return json.dumps({
                "products": products_data,
                "count": len(products_data),
                "instructions": "Use the product_id field when calling add_item_to_cart"
            })
    ```
    
    ```python
    @tool
    def search_places(
        place_type: str,
        max_distance_km: float = 1.0,
        only_family_owned: bool = False,
    ) -> str:
        """
        Search for local places and businesses by type and distance.

        Args:
            place_type: Type of place. Must be one of:
                    "cafe", "restaurant", "bakery", "bar", "bookstore", "ice_cream"
            max_distance_km: Maximum distance in km. Use: 0.5, 1.0, 1.5, 2.0, 3.0, or 5.0
            only_family_owned: Set to true to only show family-owned businesses

        Returns:
            JSON string with list of matching places sorted by rating
        """
        results = search_places_fn(
            place_type=place_type,
            max_distance_km=max_distance_km,
            only_family_owned=only_family_owned,
        )

        if not results:
            return json.dumps({
                "places": [],
                "count": 0,
                "message": f"No {place_type}s found within {max_distance_km}km. Try a larger distance."
            })

        places_data = []
        for place in results[:5]:  # Return top 5 results
            places_data.append(
                {
                    "place_id": place.id,
                    "name": place.name,
                    "type": place.place_type,
                    "description": place.description,
                    "address": place.address,
                    "distance_km": place.distance_km,
                    "rating": place.rating,
                    "review_count": place.review_count,
                    "price_level": place.price_level,
                    "is_family_owned": place.is_family_owned,
                    "specialties": place.specialties,
                    "features": place.features,
                    "hours": place.hours,
                }
            )

        return json.dumps({
            "places": places_data,
            "count": len(places_data),
        })
    ```
    - pt locatia curenta da-i hardcodat 44.481188, 26.114275 si sa discute el cu userul numai range-ul

    - la prompt si la restul pot sa mai umblu eu maine, acolo e mai mult creative freedom, daca te uiti la `SYSTEM_PROMPT =` ai chestii gen

    ```
    ## For PLACES (recommendations):
    1. Ask what TYPE of place they want and how FAR they're willing to go
    2. Call search_places with parameters:
    - place_type: "cafe", "restaurant", "bakery", "bar", "bookstore", or "ice_cream"
    - max_distance_km: 0.5, 1.0, 1.5, 2.0, 3.0, or 5.0
    - only_family_owned: true/false
    3. Present results with ratings, specialties, features, and hours
    ```
