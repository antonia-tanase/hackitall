"""Small Business Shopping Assistant - LocalFinds."""

from .models import CartItem, Product, ShoppingCart, UserRequirements

__all__ = [
    "Product",
    "CartItem",
    "ShoppingCart",
    "UserRequirements",
]


def __getattr__(name):
    """Lazy imports to avoid circular dependencies."""
    if name in ("add_to_cart", "checkout", "get_product_by_id", "search_products"):
        from . import tools
        return getattr(tools, name)
    if name == "create_workflow":
        from . import workflow
        return workflow.create_workflow
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
