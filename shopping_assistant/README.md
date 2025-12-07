# LocalFinds Shopping Assistant

An AI-powered conversational assistant that helps users discover products and places from small, local, ethical businesses. Built with LangGraph and LangChain, using a local LLM via LM Studio.

## Features

- **Product Search**: Natural language search for clothing (shirts, pants) with filters for size, color, material, and price
- **Place Search**: Find local businesses (cafes, restaurants, bakeries, bars, bookstores, ice cream shops) by type and distance
- **Shopping Cart**: Add items to cart, view cart, and checkout
- **Streaming Output**: Real-time token streaming for responsive conversations
- **Tool Calling**: Native LLM tool calling for structured interactions

## Architecture

```
shopping_assistant/
├── models.py       # Data models (Product, Place, CartItem, ShoppingCart)
├── tools.py        # Mock databases and search/cart functions
├── workflow.py     # LangGraph workflow, LLM tools, and streaming logic
├── demo.py         # Entry point for running the assistant
└── README.md       # This file
```

## Quick Start

```bash
# Run with streaming (default)
conda run -n torch python demo.py

# Run without streaming
conda run -n torch python demo.py --no-stream
```

## Data Models

### Product (`models.py`)

```python
@dataclass
class Product:
    id: str                    # e.g., "shirt-001"
    name: str                  # e.g., "Heritage Cotton Tee"
    description: str
    price: float
    material: str              # e.g., "100% organic cotton"
    made_in: str               # e.g., "Portland, Oregon"
    is_local: bool
    is_ethical: bool
    category: str              # "shirts", "pants"
    colors: list[str]          # Available colors
    sizes: list[str]           # Available sizes
    store_name: str
    store_location: str
    is_family_owned: bool
```

### Place (`models.py`)

```python
@dataclass
class Place:
    id: str                    # e.g., "cafe-001"
    name: str                  # e.g., "The Cozy Bean"
    description: str
    place_type: str            # "cafe", "restaurant", "bakery", etc.
    address: str
    distance_km: float         # Distance from user
    rating: float              # 1-5 stars
    review_count: int
    price_level: str           # "$", "$$", "$$$", "$$$$"
    is_local: bool
    is_family_owned: bool
    specialties: list[str]     # e.g., ["Lavender Latte", "Croissants"]
    features: list[str]        # e.g., ["wifi", "outdoor seating"]
    hours: str
```

## Tools

### 1. Product Search

**Tool Definition** (for LLM):
```python
search_products(query: str) -> str
```

**Examples**:
- `"organic cotton tee in charcoal size M under $50"`
- `"blue jeans size 32 from family-owned store"`

**What it understands**:
- Sizes: `XS`, `S`, `M`, `L`, `XL`, `XXL`, or numeric like `32`, `34`
- Colors: white, black, blue, charcoal, navy, cream, etc.
- Price constraints: `under $50`, `max $100`, `below $75`
- Family-owned preference: `family-owned`, `family business`

### 2. Place Search

**Tool Definition** (for LLM):
```python
search_places(
    place_type: str,           # "cafe", "restaurant", "bakery", "bar", "bookstore", "ice_cream"
    max_distance_km: float,    # 0.5, 1.0, 1.5, 2.0, 3.0, 5.0
    only_family_owned: bool    # Filter for family-owned only
) -> str
```

**Examples**:
```json
{"place_type": "cafe", "max_distance_km": 1.0}
{"place_type": "restaurant", "max_distance_km": 0.5, "only_family_owned": true}
```

### 3. Cart Operations

```python
add_item_to_cart(product_id: str, color: str, size: str, quantity: int)
view_cart()
complete_checkout()
```

## Workflow

The assistant follows this flow:

```
User Input → Agent Node → Tool Calls? → Tool Executor → Agent Node → Response
                ↓ No
            Direct Response
```

1. **Greetings**: No tool calls, just friendly response
2. **Product Requests**: Gather requirements (size, color, budget) → search → present results → add to cart
3. **Place Requests**: Gather requirements (type, distance) → search → present results

## Replacing Mock Data with Real Implementations

### Step 1: Understand the Current Mock Structure

The mock data lives in `tools.py`:

```python
MOCK_PRODUCTS: list[Product] = [...]  # 8 products
MOCK_PLACES: list[Place] = [...]      # 13 places
```

### Step 2: Replace `search_products`

**Current Implementation** (`tools.py:391-497`):
```python
def search_products(query: str) -> list[tuple[Product, float]]:
    # Parses natural language query
    # Searches MOCK_PRODUCTS
    # Returns (product, relevance_score) tuples
```

**To integrate a real API** (e.g., Elasticsearch, Algolia, or your database):

```python
import requests

def search_products(query: str) -> list[tuple[Product, float]]:
    """
    Replace this with your real product search API.
    """
    # Option 1: REST API call
    response = requests.post(
        "https://your-api.com/products/search",
        json={"query": query, "filters": {"is_local": True, "is_ethical": True}},
        headers={"Authorization": "Bearer YOUR_API_KEY"}
    )
    data = response.json()

    results = []
    for item in data["results"]:
        product = Product(
            id=item["id"],
            name=item["name"],
            description=item["description"],
            price=item["price"],
            material=item.get("material", ""),
            made_in=item.get("origin", ""),
            is_local=item.get("is_local", True),
            is_ethical=item.get("is_ethical", True),
            category=item.get("category", ""),
            colors=item.get("colors", []),
            sizes=item.get("sizes", []),
            store_name=item.get("store", {}).get("name", ""),
            store_location=item.get("store", {}).get("location", ""),
            is_family_owned=item.get("store", {}).get("family_owned", False),
        )
        results.append((product, item.get("score", 1.0)))

    return results

    # Option 2: Database query (SQLAlchemy example)
    # from sqlalchemy import or_
    # from your_app.models import ProductModel
    #
    # products = ProductModel.query.filter(
    #     or_(
    #         ProductModel.name.ilike(f"%{query}%"),
    #         ProductModel.description.ilike(f"%{query}%"),
    #     ),
    #     ProductModel.is_local == True,
    #     ProductModel.is_ethical == True,
    # ).all()
    #
    # return [(p.to_domain_model(), 1.0) for p in products]
```

### Step 3: Replace `search_places`

**Current Implementation** (`tools.py:634-681`):
```python
def search_places(
    place_type: str,
    max_distance_km: float = 1.0,
    only_family_owned: bool = False,
) -> list[Place]:
    # Filters MOCK_PLACES by type, distance, family-owned
    # Returns sorted by rating
```

**To integrate a real API** (e.g., Google Places, Yelp, Foursquare):

```python
import requests

# Google Places API example
def search_places(
    place_type: str,
    max_distance_km: float = 1.0,
    only_family_owned: bool = False,
) -> list[Place]:
    """
    Replace with Google Places API or similar.
    """
    # Map our types to Google Places types
    type_mapping = {
        "cafe": "cafe",
        "restaurant": "restaurant",
        "bakery": "bakery",
        "bar": "bar",
        "bookstore": "book_store",
        "ice_cream": "ice_cream_shop",
    }

    google_type = type_mapping.get(place_type, place_type)

    # Your user's location (would come from frontend/GPS)
    user_lat, user_lng = 37.7749, -122.4194  # Example: San Francisco

    response = requests.get(
        "https://maps.googleapis.com/maps/api/place/nearbysearch/json",
        params={
            "location": f"{user_lat},{user_lng}",
            "radius": int(max_distance_km * 1000),  # Convert km to meters
            "type": google_type,
            "key": "YOUR_GOOGLE_API_KEY",
        }
    )
    data = response.json()

    results = []
    for item in data.get("results", []):
        # Calculate distance (simplified)
        place_lat = item["geometry"]["location"]["lat"]
        place_lng = item["geometry"]["location"]["lng"]
        distance = calculate_distance(user_lat, user_lng, place_lat, place_lng)

        place = Place(
            id=item["place_id"],
            name=item["name"],
            description=item.get("vicinity", ""),
            place_type=place_type,
            address=item.get("vicinity", ""),
            distance_km=round(distance, 2),
            rating=item.get("rating", 0),
            review_count=item.get("user_ratings_total", 0),
            price_level="$" * item.get("price_level", 2),
            is_local=True,  # You'd need additional logic to determine this
            is_family_owned=False,  # Not available from Google
            specialties=[],
            features=[],
            hours="",
        )
        results.append(place)

    # Sort by rating
    results.sort(key=lambda p: -p.rating)

    # Filter family-owned if needed (requires your own database)
    if only_family_owned:
        results = [p for p in results if is_family_owned_business(p.id)]

    return results


def calculate_distance(lat1, lng1, lat2, lng2) -> float:
    """Haversine formula for distance in km."""
    from math import radians, sin, cos, sqrt, atan2

    R = 6371  # Earth's radius in km
    dlat = radians(lat2 - lat1)
    dlng = radians(lng2 - lng1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    return R * c
```

### Step 4: Add User Location Support

For real place searches, you need the user's location. Add it to the workflow state:

```python
# In workflow.py, modify AgentState
class AgentState(BaseModel):
    messages: Annotated[list[BaseMessage], add_messages] = Field(default_factory=list)
    cart: ShoppingCart = Field(default_factory=ShoppingCart)
    user_location: tuple[float, float] | None = None  # (lat, lng)
    # ... rest of fields
```

Then pass it to your search function:

```python
# In the tool executor
elif tool_name == "search_places":
    result = search_places_fn(
        place_type=tool_args["place_type"],
        max_distance_km=tool_args.get("max_distance_km", 1.0),
        only_family_owned=tool_args.get("only_family_owned", False),
        user_location=state.user_location,  # Pass location
    )
```

### Step 5: Environment Variables

For real APIs, use environment variables:

```python
import os

GOOGLE_PLACES_API_KEY = os.getenv("GOOGLE_PLACES_API_KEY")
PRODUCT_API_URL = os.getenv("PRODUCT_API_URL")
PRODUCT_API_KEY = os.getenv("PRODUCT_API_KEY")
```

Create a `.env` file:
```
GOOGLE_PLACES_API_KEY=your_key_here
PRODUCT_API_URL=https://your-api.com
PRODUCT_API_KEY=your_key_here
```

## LLM Configuration

The assistant uses a local LLM via LM Studio. Configure in `workflow.py`:

```python
def create_llm():
    return ChatOpenAI(
        base_url="http://localhost:1234/v1",  # LM Studio default port
        api_key="not-needed",
        model="mistralai/ministral-3-14b-reasoning",
        temperature=0.3,
    )
```

### Supported Models

Models that work well with tool calling:
- `mistralai/Mistral-7B-Instruct-v0.3`
- `mistralai/Mistral-Nemo-Instruct-2407`
- `Qwen/Qwen2.5-7B-Instruct`
- `Qwen/Qwen2.5-14B-Instruct`
- `NousResearch/Hermes-3-Llama-3.1-8B`

## Extending the System

### Adding New Product Categories

1. Add products to `MOCK_PRODUCTS` in `tools.py`
2. The natural language search will automatically work with new categories

### Adding New Place Types

1. Add the type to `PLACE_TYPES` in `tools.py`:
   ```python
   PLACE_TYPES = ["cafe", "restaurant", "bakery", "bar", "bookstore", "ice_cream", "gym"]
   ```

2. Add places to `MOCK_PLACES`:
   ```python
   Place(
       id="gym-001",
       name="Local Fitness",
       place_type="gym",
       # ...
   )
   ```

3. Update the system prompt in `workflow.py` to include the new type

### Adding New Tools

1. Define the tool in `workflow.py`:
   ```python
   @tool
   def my_new_tool(param: str) -> str:
       """Tool description for the LLM."""
       result = my_function(param)
       return json.dumps(result)
   ```

2. Add to tools list:
   ```python
   tools = [search_products, search_places, my_new_tool, ...]
   ```

3. Add handler in `tool_executor` if needed

4. Update `SYSTEM_PROMPT` to explain when to use the tool

## Testing

Test individual functions:

```python
# Test product search
from tools import search_products
results = search_products("cotton shirt size M charcoal")
for product, score in results:
    print(f"{product.name}: {score}")

# Test place search
from tools import search_places
results = search_places("cafe", max_distance_km=1.0, only_family_owned=True)
for place in results:
    print(f"{place.name}: {place.rating}*")
```

## License

MIT
