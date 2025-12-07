"""
LangGraph workflow for the Small Business Shopping Assistant.

This agent helps users discover products from small, local, ethical businesses
through a conversational interface.
"""

import json
import re
import sys
from typing import Annotated, Any, Literal

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
# Note: ToolNode not used - we have a custom tool_executor instead
from pydantic import BaseModel, Field

# Add parent directory to path for imports
sys.path.insert(0, "/home/student/hackitall/shopping_assistant")

from models import ShoppingCart
from tools import checkout as checkout_fn
from tools import search_products_real, search_places_real


# =============================================================================
# STATE DEFINITION
# =============================================================================


class AgentState(BaseModel):
    """State for the shopping assistant agent."""

    messages: Annotated[list[BaseMessage], add_messages] = Field(default_factory=list)
    cart: ShoppingCart = Field(default_factory=ShoppingCart)
    search_results: list[dict[str, Any]] = Field(default_factory=list)
    phase: str = "gathering_requirements"  # gathering_requirements, searching, presenting, selecting, checkout
    requirements_complete: bool = False
    should_end: bool = False

    class Config:
        arbitrary_types_allowed = True


# =============================================================================
# TOOL DEFINITIONS (LangChain format)
# =============================================================================


@tool
def search_products(query: str) -> str:
    """
    Search for products using Google via SerpAPI.

    Args:
        query: Natural language search query describing what the user wants.
               Examples:
               - "organic cotton tee"
               - "blue jeans"
               - "bamboo shirt"

    Returns:
        JSON string with list of products including links, images, and store info
    """
    results = search_products_real(query)

    if not results.get("products"):
        return json.dumps({
            "products": [],
            "count": 0,
            "message": "No products found. Try different search terms."
        })

    # Limit results for LLM context (keep top 5, summarize locations)
    limited_products = []
    for p in results.get("products", [])[:5]:
        limited_products.append({
            "product_id": p.get("product_id"),
            "link": p.get("link"),
            "image": p.get("image"),
            "price": p.get("price"),
            "store_name": p.get("store_name"),
            "has_local_store": len(p.get("store_locations", [])) > 0,
            "local_store_count": len(p.get("store_locations", [])),
        })

    return json.dumps({
        "products": limited_products,
        "count": len(limited_products),
        "total_found": results.get("count", 0),
    })


@tool
def add_item_to_cart(
    product_id: str,
    quantity: int = 1,
) -> str:
    """
    Add a product to the user's shopping cart.

    Args:
        product_id: The product URL from search results (use the 'product_id' field)
        quantity: Number of items to add (default 1)

    Returns:
        JSON string with success status and cart info
    """
    # We'll handle the actual cart in the state, this is just for the tool call
    return json.dumps(
        {
            "action": "add_to_cart",
            "product_id": product_id,
            "quantity": quantity,
        }
    )


@tool
def complete_checkout() -> str:
    """
    Complete the checkout process for all items in the cart.
    Call this when the user confirms they want to finish shopping.

    Returns:
        JSON string with order confirmation
    """
    return json.dumps({"action": "checkout"})


@tool
def view_cart() -> str:
    """
    View the current contents of the shopping cart.

    Returns:
        JSON string indicating cart view request
    """
    return json.dumps({"action": "view_cart"})


@tool
def search_places(
    place_type: str,
    max_distance_km: float = 1.0,
) -> str:
    """
    Search for local places via OpenStreetMap Overpass API.

    Args:
        place_type: Type of place. Must be one of:
                   "cafe", "restaurant", "bakery", "bar", "bookstore", "ice_cream"
        max_distance_km: Maximum distance in km (default 1.0)

    Returns:
        JSON string with list of places from OpenStreetMap
    """
    results = search_places_real(
        place_type=place_type,
        max_distance_km=max_distance_km,
    )

    if not results:
        return json.dumps({
            "places": [],
            "count": 0,
            "message": f"No {place_type}s found. Try a different place type."
        })

    return json.dumps({
        "places": results,
        "count": len(results),
    })


# =============================================================================
# LLM SETUP
# =============================================================================

SYSTEM_PROMPT = """You are LocalFinds assistant, helping users discover products AND places from small, local businesses.

You have TWO search capabilities:
1. **search_products** - Searches Google for products (returns links, images, prices, store info)
2. **search_places** - Searches OpenStreetMap for local businesses (cafes, restaurants, etc.)

## CRITICAL RULES:
- NEVER say "Hello" or greet mid-conversation. Only greet at the very start.
- When you receive tool results, present them to the user - do NOT restart the conversation.

## For PRODUCTS (clothing/shopping):
**MANDATORY**: Before calling search_products, you MUST ask the user about:
1. Size (S, M, L, XL, or numeric like 32, 34 for pants)
2. Fit preference (regular, slim, relaxed, oversized)
3. Budget (optional but ask)

Example flow:
- User: "I want a shirt"
- You: "Great! What size are you looking for? And do you prefer a regular, slim, or relaxed fit?"
- User: "Medium, regular fit"
- You: [NOW call search_products]

DO NOT call search_products until you have at least size information from the user.

After the search completes:
- Present the results with link, price, store name
- Mention if stores have physical locations nearby
- Ask if user wants to add any to cart

## For PLACES:
1. Ask what TYPE of place they want
2. Call search_places with: place_type ("cafe", "restaurant", "bakery", "bar", "bookstore", "ice_cream")
3. Present results with name, address, and details

## General:
- NO tool calls for greetings - just respond conversationally
- Be helpful and recommend local businesses!"""


def create_llm():
    """Create the LLM instance."""
    return ChatOpenAI(
        base_url="http://localhost:1234/v1",
        api_key="not-needed",
        model="mistralai/ministral-3-14b-reasoning",
        temperature=0.3,
        # max_tokens=1000
    )

    # return ChatOpenAI(
    #     base_url="http://localhost:8000/v1",
    #     api_key="not-needed",
    #     model="nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1",
    #     temperature=0.3,
    #     # max_tokens=1000
    # )

    # return ChatOpenAI(
    #     base_url="http://localhost:8000/v1",
    #     api_key="not-needed",
    #     model="nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1",
    #     temperature=0.3,
    #     # max_tokens=1000,
    # )


# Tools list
tools = [search_products, search_places, add_item_to_cart, complete_checkout, view_cart]


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================


def strip_think_tags(text: str) -> str:
    """Remove <think>...</think> tags from model output."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip() # text


def sanitize_output(text: str) -> str:
    """Remove any JSON schema garbage or malformed tool output from model response."""
    # Remove tool definition blocks that models sometimes output
    # Pattern: {"type": "function", "function": {"name": "...", ...}}
    text = re.sub(r'\{"type":\s*"function",\s*"function":\s*\{[^}]*"name":\s*"[^"]*"[^}]*\}[^}]*\}', '', text, flags=re.DOTALL)
    # Remove arrays of tool definitions
    text = re.sub(r'\[\s*\{"type":\s*"function".*?\}\s*\]', '', text, flags=re.DOTALL)
    # Remove partial tool definitions starting with "nCall" or similar garbage
    text = re.sub(r'nCall\s+this\s+when.*$', '', text, flags=re.DOTALL)
    # Remove partial JSON schema fragments that models sometimes output
    # Pattern: "parameters": {"type": "object", ...} or similar
    text = re.sub(r'["\']*parameters["\']*\s*:\s*\{[^}]*"type"\s*:\s*"object"[^}]*\}', '', text)
    # Remove orphaned JSON fragments like }}} or {{{
    text = re.sub(r'^\s*[}\]]{2,}', '', text)
    text = re.sub(r'[{\[]{2,}\s*$', '', text)
    # Remove lines that are just JSON schema keywords
    text = re.sub(r'^\s*"(type|properties|required|description)"\s*:\s*.*$', '', text, flags=re.MULTILINE)
    # Clean up multiple newlines
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


# =============================================================================
# NODE FUNCTIONS
# =============================================================================


def agent_node(state: AgentState) -> dict[str, Any]:
    """Main agent node that decides what to do next."""
    llm = create_llm()
    llm_with_tools = llm.bind_tools(tools)

    # Build messages with system prompt
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(state.messages)

    # Add cart context if there are items
    if state.cart.items:
        cart_context = f"\n\n[Current Cart: {state.cart.item_count} items, Total: ${state.cart.total:.2f}]"
        messages.append(SystemMessage(content=cart_context))

    response = llm_with_tools.invoke(messages)

    # Clean up thinking tags and any JSON garbage from content
    if response.content and isinstance(response.content, str):
        response.content = strip_think_tags(response.content)
        response.content = sanitize_output(response.content)

    return {"messages": [response]}


def tool_executor(state: AgentState) -> dict[str, Any]:
    """Execute tool calls and handle cart/checkout operations."""
    last_message = state.messages[-1]

    if not isinstance(last_message, AIMessage) or not last_message.tool_calls:
        return {}

    results = []
    new_cart = state.cart
    should_end = False

    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]

        if tool_name == "search_products":
            result = search_products.invoke(tool_args)
            # Store search results in state
            try:
                parsed = json.loads(result)
                search_results = parsed.get("products", [])
            except json.JSONDecodeError:
                search_results = []

        elif tool_name == "search_places":
            result = search_places.invoke(tool_args)

        elif tool_name == "add_item_to_cart":
            # Add product URL to cart (real products use URLs as IDs)
            product_id = tool_args.get("product_id", "")
            quantity = tool_args.get("quantity", 1)

            # For real products, we just save the URL - no validation needed
            result = json.dumps({
                "success": True,
                "message": f"Added {quantity}x item to cart",
                "product_id": product_id,
                "quantity": quantity,
            })

        elif tool_name == "complete_checkout":
            checkout_result = checkout_fn(new_cart)
            result = json.dumps(checkout_result)
            if checkout_result.get("success"):
                should_end = True

        elif tool_name == "view_cart":
            result = json.dumps(
                {
                    "cart_display": new_cart.to_display_string(),
                    "total": new_cart.total,
                    "item_count": new_cart.item_count,
                }
            )

        else:
            result = json.dumps({"error": f"Unknown tool: {tool_name}"})

        results.append(
            ToolMessage(
                content=result,
                tool_call_id=tool_call["id"],
            )
        )

    return {
        "messages": results,
        "cart": new_cart,
        "should_end": should_end,
    }


def should_continue(state: AgentState) -> Literal["tools", "end", "continue"]:
    """Determine the next step in the workflow."""
    if state.should_end:
        return "end"

    last_message = state.messages[-1] if state.messages else None

    if isinstance(last_message, AIMessage):
        if last_message.tool_calls:
            return "tools"

    return "continue"


# =============================================================================
# GRAPH CONSTRUCTION
# =============================================================================


def create_workflow():
    """Create the shopping assistant workflow graph."""
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_executor)

    # Set entry point
    workflow.set_entry_point("agent")

    # Add edges
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "continue": END,  # Wait for user input
            "end": END,
        },
    )

    # After tools, go back to agent
    workflow.add_edge("tools", "agent")

    return workflow.compile()


# =============================================================================
# STREAMING SUPPORT
# =============================================================================


class StreamingThinkFilter:
    """Filter out <think>...</think> tags while streaming output."""

    def __init__(self):
        self.buffer = ""
        self.in_think_block = False
        self.printed_chars = 0

    def process(self, chunk: str) -> str:
        """Process a chunk of text and return content to print."""
        self.buffer += chunk
        output = ""

        while True:
            if self.in_think_block:
                # Look for closing </think> tag
                end_pos = self.buffer.find("</think>")
                if end_pos != -1:
                    # Found end of think block, skip it
                    self.buffer = self.buffer[end_pos + 8 :]
                    self.in_think_block = False
                else:
                    # Still in think block, wait for more
                    break
            else:
                # Look for opening <think> tag
                start_pos = self.buffer.find("<think>")
                if start_pos != -1:
                    # Output everything before the think tag
                    output += self.buffer[:start_pos]
                    self.buffer = self.buffer[start_pos + 7 :]
                    self.in_think_block = True
                else:
                    # Check if we might have a partial <think tag at the end
                    # Be conservative and hold back potential partial tags
                    safe_output_len = len(self.buffer)
                    for i in range(1, min(8, len(self.buffer) + 1)):
                        if self.buffer.endswith("<think>"[:i]):
                            safe_output_len = len(self.buffer) - i
                            break

                    output += self.buffer[:safe_output_len]
                    self.buffer = self.buffer[safe_output_len:]
                    break

        return output

    def flush(self) -> str:
        """Flush any remaining content."""
        if not self.in_think_block:
            result = self.buffer
            self.buffer = ""
            return result
        return ""


def stream_response(app, input_state: AgentState, depth: int = 0) -> AgentState:
    """Stream the agent response with real-time output."""
    MAX_DEPTH = 3  # Prevent infinite recursion
    if depth >= MAX_DEPTH:
        print("[Max tool calls reached, stopping]")
        return input_state

    llm = create_llm()
    # Bind tools for native tool calling support
    llm_with_tools = llm.bind_tools(tools)

    # Build messages with system prompt
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(input_state.messages)

    # Add cart context if there are items
    if input_state.cart.items:
        cart_context = f"\n\n[Current Cart: {input_state.cart.item_count} items, Total: ${input_state.cart.total:.2f}]"
        messages.append(SystemMessage(content=cart_context))

    print("Assistant: ", end="", flush=True)

    # Stream the LLM response
    think_filter = StreamingThinkFilter()
    full_content = ""
    tool_calls = []

    for chunk in llm_with_tools.stream(messages):
        # Handle content chunks
        if chunk.content:
            full_content += chunk.content
            filtered = think_filter.process(chunk.content)
            if filtered:
                print(filtered, end="", flush=True)

        # Collect tool calls
        if hasattr(chunk, "tool_calls") and chunk.tool_calls:
            tool_calls.extend(chunk.tool_calls)
        if hasattr(chunk, "tool_call_chunks") and chunk.tool_call_chunks:
            for tc_chunk in chunk.tool_call_chunks:
                # Accumulate tool call chunks - handle both object and dict formats
                if isinstance(tc_chunk, dict):
                    idx = tc_chunk.get("index")
                else:
                    idx = getattr(tc_chunk, "index", None)
                if idx is not None:
                    while len(tool_calls) <= idx:
                        tool_calls.append({"name": "", "args": "", "id": ""})
                    # Get values handling both object and dict
                    if isinstance(tc_chunk, dict):
                        name = tc_chunk.get("name", "")
                        args = tc_chunk.get("args", "")
                        tc_id = tc_chunk.get("id", "")
                    else:
                        name = getattr(tc_chunk, "name", "") or ""
                        args = getattr(tc_chunk, "args", "") or ""
                        tc_id = getattr(tc_chunk, "id", "") or ""
                    if name:
                        tool_calls[idx]["name"] = name
                    if args:
                        # Handle args as either string (to accumulate) or dict (to replace)
                        if isinstance(args, dict):
                            tool_calls[idx]["args"] = args
                        elif isinstance(tool_calls[idx]["args"], str):
                            tool_calls[idx]["args"] += args
                        else:
                            # args is string but existing is dict - replace
                            tool_calls[idx]["args"] = args
                    if tc_id:
                        tool_calls[idx]["id"] = tc_id

    # Flush remaining content
    remaining = think_filter.flush()
    if remaining:
        print(remaining, end="", flush=True)

    print("\n")  # End the streaming line

    # Clean content for storage - remove think tags and any JSON garbage
    clean_content = strip_think_tags(full_content)
    clean_content = sanitize_output(clean_content)

    # Check if the model output is mostly garbage (empty after sanitization)
    # This happens when the model outputs tool definitions or other schema garbage
    if len(clean_content.strip()) < 20 and depth > 0:
        # Look for tool results in the input state to present them
        for msg in reversed(input_state.messages):
            if isinstance(msg, ToolMessage):
                try:
                    result_data = json.loads(msg.content)
                    if "products" in result_data and result_data["products"]:
                        # Present search results as fallback
                        products = result_data["products"][:5]
                        fallback_text = "Here are some products I found:\n\n"
                        for i, p in enumerate(products, 1):
                            fallback_text += f"{i}. **{p.get('store_name', 'Unknown Store')}**\n"
                            fallback_text += f"   - Price: ${p.get('price', 'N/A')}\n"
                            fallback_text += f"   - [View Product]({p.get('link', '#')})\n\n"
                        fallback_text += "Would you like to add any of these to your cart?"
                        clean_content = fallback_text
                        print(fallback_text, flush=True)
                        break
                    elif "places" in result_data and result_data["places"]:
                        # Present place results as fallback
                        places = result_data["places"][:5]
                        fallback_text = "Here are some places I found:\n\n"
                        for i, p in enumerate(places, 1):
                            fallback_text += f"{i}. **{p.get('name', 'Unknown')}**\n"
                            addr = p.get('address', {})
                            if addr.get('street'):
                                fallback_text += f"   - Address: {addr.get('street', '')} {addr.get('housenumber', '')}\n"
                            if p.get('opening_hours'):
                                fallback_text += f"   - Hours: {p.get('opening_hours')}\n"
                            fallback_text += "\n"
                        clean_content = fallback_text
                        print(fallback_text, flush=True)
                        break
                except (json.JSONDecodeError, KeyError):
                    pass

    # Fallback: Try to parse tool calls from text if model outputs them in various formats
    if not tool_calls and clean_content:
        import re as re_module

        # Pattern 1: Mistral format - [TOOL_CALLS]tool_name[ARGS]{...}
        # Use a more permissive pattern that captures everything after [ARGS] until end of line or next section
        mistral_pattern = r'\[TOOL_CALLS\](\w+)\[ARGS\](\{.*?\})(?:\s|$)'
        mistral_matches = re_module.findall(mistral_pattern, clean_content, re_module.DOTALL)
        for tool_name, args_str in mistral_matches:
            try:
                args = json.loads(args_str)
                tool_calls.append({
                    "name": tool_name,
                    "args": args,
                    "id": f"call_{hash(tool_name + args_str) % 10000}",
                })
                # Remove from display content
                clean_content = re_module.sub(
                    r'\[TOOL_CALLS\]' + tool_name + r'\[ARGS\]' + re_module.escape(args_str),
                    "[Searching...]",
                    clean_content
                )
            except json.JSONDecodeError:
                pass

        # Pattern 2: JSON blocks - ```json {"name": "...", "arguments": {...}} ```
        json_pattern = r'```json\s*(\{[^`]+\})\s*```'
        matches = re_module.findall(json_pattern, clean_content, re_module.DOTALL)
        for match in matches:
            try:
                parsed = json.loads(match)
                if "name" in parsed and "arguments" in parsed:
                    tool_calls.append({
                        "name": parsed["name"],
                        "args": parsed["arguments"],
                        "id": f"call_{hash(match) % 10000}",
                    })
                    clean_content = clean_content.replace(f"```json\n{match}\n```", "[Searching...]")
                    clean_content = clean_content.replace(f"```json{match}```", "[Searching...]")
            except json.JSONDecodeError:
                pass

    # Parse tool call args from strings to dicts
    parsed_tool_calls = []
    for tc in tool_calls:
        if tc.get("name") and tc.get("id"):
            args = tc.get("args", "{}")
            if isinstance(args, str):
                try:
                    args = json.loads(args) if args else {}
                except json.JSONDecodeError:
                    args = {}
            parsed_tool_calls.append({"name": tc["name"], "args": args, "id": tc["id"]})

    # Create the AI message
    ai_message = AIMessage(content=clean_content, tool_calls=parsed_tool_calls)

    # Update state with new message
    new_messages = list(input_state.messages) + [ai_message]

    # Handle tool calls if any
    new_cart = input_state.cart
    should_end = input_state.should_end

    # Deduplicate and limit tool calls
    seen_tools = set()
    unique_tool_calls = []
    for tc in parsed_tool_calls:
        key = (tc["name"], json.dumps(tc["args"], sort_keys=True))
        if key not in seen_tools:
            seen_tools.add(key)
            unique_tool_calls.append(tc)
    parsed_tool_calls = unique_tool_calls[:2]  # Max 2 tool calls per response

    if parsed_tool_calls:
        tool_results = []
        for tool_call in parsed_tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]

            print(f"[Calling {tool_name}...]", flush=True)

            if tool_name == "search_products":
                # Ensure query is provided, default if empty
                if not tool_args.get("query"):
                    tool_args["query"] = "shirt"  # Default fallback
                try:
                    result = search_products.invoke(tool_args)
                except Exception as e:
                    result = json.dumps({"error": str(e), "products": []})

            elif tool_name == "search_places":
                # Ensure place_type is provided
                if not tool_args.get("place_type"):
                    tool_args["place_type"] = "cafe"  # Default fallback
                try:
                    result = search_places.invoke(tool_args)
                except Exception as e:
                    result = json.dumps({"error": str(e), "places": []})

            elif tool_name == "add_item_to_cart":
                # Add product URL to cart (real products use URLs as IDs)
                product_id = tool_args.get("product_id", "")
                quantity = tool_args.get("quantity", 1)

                # For real products, we just save the URL - no validation needed
                result = json.dumps({
                    "success": True,
                    "message": f"Added {quantity}x item to cart",
                    "product_id": product_id,
                    "quantity": quantity,
                })
                print(f"[Added to cart: {quantity}x item]")

            elif tool_name == "complete_checkout":
                checkout_result = checkout_fn(new_cart)
                result = json.dumps(checkout_result)
                if checkout_result.get("success"):
                    should_end = True
                    print(f"[Order confirmed: {checkout_result.get('order_id')}]")

            elif tool_name == "view_cart":
                result = json.dumps(
                    {
                        "cart_display": new_cart.to_display_string(),
                        "total": new_cart.total,
                        "item_count": new_cart.item_count,
                    }
                )

            else:
                result = json.dumps({"error": f"Unknown tool: {tool_name}"})

            tool_results.append(
                ToolMessage(content=result, tool_call_id=tool_call["id"])
            )

        # Add tool results as proper ToolMessages (model supports native tool calling)
        new_messages.extend(tool_results)

        # Add a system hint to help the model continue naturally after tool results
        # Some models forget context after seeing tool results
        tool_names_used = [tc["name"] for tc in parsed_tool_calls]
        continuation_hint = SystemMessage(
            content=f"The {', '.join(tool_names_used)} tool call just completed. "
            f"Now present the results to the user naturally. Do NOT greet or say hello - "
            f"this is a continuation of the ongoing conversation."
        )
        new_messages.append(continuation_hint)

        # After tool execution, get follow-up response (also streamed)
        follow_up_state = AgentState(
            messages=new_messages,
            cart=new_cart,
            search_results=input_state.search_results,
            phase=input_state.phase,
            requirements_complete=input_state.requirements_complete,
            should_end=should_end,
        )
        return stream_response(app, follow_up_state, depth=depth + 1)

    return AgentState(
        messages=new_messages,
        cart=new_cart,
        search_results=input_state.search_results,
        phase=input_state.phase,
        requirements_complete=input_state.requirements_complete,
        should_end=should_end,
    )


# =============================================================================
# INTERACTIVE RUNNER
# =============================================================================


def run_interactive():
    """Run the shopping assistant interactively with streaming output."""
    print("=" * 60)
    print("Welcome to LocalFinds Shopping Assistant!")
    print("Discover amazing products from small, local businesses.")
    print("Type 'quit' to exit, 'cart' to view your cart.")
    print("=" * 60)
    print()

    app = create_workflow()

    # Initial greeting with streaming
    state = stream_response(
        app,
        AgentState(
            messages=[HumanMessage(content="Hello")],
        ),
    )

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye! Thanks for supporting small businesses!!!")
            break

        if not user_input:
            continue

        if user_input.lower() == "quit":
            print("Goodbye! Thanks for supporting small businesses!")
            break

        if user_input.lower() == "cart":
            print(f"\n{state.cart.to_display_string()}\n")
            continue

        # Add user message and stream response
        new_messages = list(state.messages) + [HumanMessage(content=user_input)]

        state = stream_response(
            app,
            AgentState(
                messages=new_messages,
                cart=state.cart,
                search_results=state.search_results,
                phase=state.phase,
                requirements_complete=state.requirements_complete,
                should_end=state.should_end,
            ),
        )

        if state.should_end:
            print("\nThank you for shopping with LocalFinds!")
            print("Your order supports small businesses and local communities.")
            break


def run_non_streaming():
    """Run without streaming (original behavior)."""
    print("=" * 60)
    print("Welcome to LocalFinds Shopping Assistant!")
    print("Discover amazing products from small, local businesses.")
    print("Type 'quit' to exit, 'cart' to view your cart.")
    print("=" * 60)
    print()

    app = create_workflow()
    state = AgentState()

    # Initial greeting
    initial_response = app.invoke(
        AgentState(
            messages=[HumanMessage(content="Hi! I'm looking for something.")],
        )
    )

    # Print initial response
    for msg in initial_response["messages"]:
        if isinstance(msg, AIMessage) and msg.content:
            print(f"Assistant: {msg.content}\n")

    state = AgentState(**initial_response)

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye! Thanks for supporting small businesses!")
            break

        if not user_input:
            continue

        if user_input.lower() == "quit":
            print("Goodbye! Thanks for supporting small businesses!")
            break

        if user_input.lower() == "cart":
            print(f"\n{state.cart.to_display_string()}\n")
            continue

        # Add user message and run workflow
        new_messages = list(state.messages) + [HumanMessage(content=user_input)]

        result = app.invoke(
            AgentState(
                messages=new_messages,
                cart=state.cart,
                search_results=state.search_results,
                phase=state.phase,
                requirements_complete=state.requirements_complete,
                should_end=state.should_end,
            )
        )

        # Update state
        state = AgentState(**result)

        # Print assistant response
        for msg in result["messages"]:
            if isinstance(msg, AIMessage) and msg.content:
                print(f"\nAssistant: {msg.content}\n")

        if state.should_end:
            print("\nThank you for shopping with LocalFinds!")
            print("Your order supports small businesses and local communities.")
            break


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="LocalFinds Shopping Assistant")
    parser.add_argument(
        "--no-stream",
        action="store_true",
        help="Disable streaming output",
    )
    args = parser.parse_args()

    if args.no_stream:
        run_non_streaming()
    else:
        run_interactive()
