"""Data models for the shopping assistant."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Product:
    """A product from a small business."""

    id: str
    name: str
    description: str
    price: float
    currency: str = "USD"
    # Production details
    material: str = ""
    made_in: str = ""
    is_local: bool = True
    is_ethical: bool = True
    # Product attributes
    category: str = ""
    colors: list[str] = field(default_factory=list)
    sizes: list[str] = field(default_factory=list)
    # Store info
    store_name: str = ""
    store_description: str = ""
    store_location: str = ""
    is_family_owned: bool = False

    def to_display_string(self) -> str:
        """Format product for display to user."""
        ethical_badge = " [Ethical]" if self.is_ethical else ""
        local_badge = " [Local]" if self.is_local else ""
        family_badge = " [Family-Owned]" if self.is_family_owned else ""

        return f"""
**{self.name}**{ethical_badge}{local_badge}{family_badge}
- Price: {self.currency} {self.price:.2f}
- Material: {self.material}
- Made in: {self.made_in}
- Available colors: {', '.join(self.colors)}
- Available sizes: {', '.join(self.sizes)}
- Store: {self.store_name} ({self.store_location})
  {self.store_description}
- Description: {self.description}
""".strip()


@dataclass
class CartItem:
    """An item in the shopping cart."""

    product: Product
    quantity: int = 1
    selected_color: Optional[str] = None
    selected_size: Optional[str] = None

    @property
    def total_price(self) -> float:
        return self.product.price * self.quantity

    def to_display_string(self) -> str:
        """Format cart item for display."""
        options = []
        if self.selected_color:
            options.append(f"Color: {self.selected_color}")
        if self.selected_size:
            options.append(f"Size: {self.selected_size}")
        options_str = f" ({', '.join(options)})" if options else ""

        return f"{self.product.name}{options_str} x{self.quantity} - {self.product.currency} {self.total_price:.2f}"


@dataclass
class ShoppingCart:
    """The user's shopping cart."""

    items: list[CartItem] = field(default_factory=list)

    @property
    def total(self) -> float:
        return sum(item.total_price for item in self.items)

    @property
    def item_count(self) -> int:
        return sum(item.quantity for item in self.items)

    def add_item(self, item: CartItem) -> None:
        """Add an item to the cart."""
        # Check if same product with same options exists
        for existing in self.items:
            if (
                existing.product.id == item.product.id
                and existing.selected_color == item.selected_color
                and existing.selected_size == item.selected_size
            ):
                existing.quantity += item.quantity
                return
        self.items.append(item)

    def to_display_string(self) -> str:
        """Format cart for display."""
        if not self.items:
            return "Your cart is empty."

        lines = ["**Your Cart:**"]
        for i, item in enumerate(self.items, 1):
            lines.append(f"{i}. {item.to_display_string()}")
        lines.append(f"\n**Total: USD {self.total:.2f}**")
        return "\n".join(lines)


@dataclass
class UserRequirements:
    """Collected requirements from the user."""

    original_query: str = ""
    product_type: str = ""
    material_preference: str = ""
    color_preference: Optional[str] = None
    size_preference: Optional[str] = None
    price_range: Optional[tuple[float, float]] = None
    must_be_local: bool = True
    must_be_ethical: bool = True
    additional_notes: str = ""
    is_complete: bool = False


@dataclass
class Place:
    """A local business/place recommendation."""

    id: str
    name: str
    description: str
    place_type: str  # cafe, restaurant, bakery, bar, bookstore, etc.
    address: str
    distance_km: float  # distance from user's location
    # Ratings and reviews
    rating: float  # 1-5 stars
    review_count: int
    price_level: str  # $, $$, $$$, $$$$
    # Business details
    is_local: bool = True
    is_family_owned: bool = False
    specialties: list[str] = field(default_factory=list)
    features: list[str] = field(default_factory=list)  # outdoor seating, wifi, pet-friendly, etc.
    hours: str = ""
    phone: str = ""
    website: str = ""

    def to_display_string(self) -> str:
        """Format place for display to user."""
        local_badge = " [Local]" if self.is_local else ""
        family_badge = " [Family-Owned]" if self.is_family_owned else ""

        features_str = f"\n- Features: {', '.join(self.features)}" if self.features else ""
        specialties_str = f"\n- Known for: {', '.join(self.specialties)}" if self.specialties else ""

        return f"""
**{self.name}** ({self.place_type.title()}){local_badge}{family_badge}
- Rating: {'⭐' * int(self.rating)} {self.rating}/5 ({self.review_count} reviews)
- Price: {self.price_level}
- Distance: {self.distance_km} km
- Address: {self.address}{specialties_str}{features_str}
- {self.description}
""".strip()
