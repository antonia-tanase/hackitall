"""
LangGraph demo with conditional routing.

This workflow:
1. Classifies the user's question (technical vs general)
2. Routes to specialized handlers based on classification
3. Produces a tailored response
"""

import re
from typing import Literal, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph


class WorkflowState(TypedDict):
    user_input: str
    category: str
    response: str


# Initialize the LLM pointing to local LM Studio
llm = ChatOpenAI(
    base_url="http://localhost:1234/v1",
    api_key="not-needed",
    model="mistralai/ministral-3-14b-reasoning",
    temperature=0.7,
)


def strip_think_tags(text: str) -> str:
    """Remove <think>...</think> tags from model output."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def classify_question(state: WorkflowState) -> WorkflowState:
    """Classify the question as technical or general."""
    messages = [
        SystemMessage(
            content="Classify the following question as either 'technical' or 'general'. "
            "Respond with ONLY one word: 'technical' or 'general'."
        ),
        HumanMessage(content=state["user_input"]),
    ]
    result = llm.invoke(messages)
    # Strip thinking tags that DeepSeek R1 models produce
    content = result.content if isinstance(result.content, str) else str(result.content)
    category = strip_think_tags(content).lower()
    # Normalize to expected values
    if "general" in category:
        category = "general"
    elif "technical" in category:
        category = "technical"
    else:
        category = "general"  # Default fallback
    return {"category": category}


def handle_technical(state: WorkflowState) -> WorkflowState:
    """Handle technical questions with detailed explanations."""
    messages = [
        SystemMessage(
            content="You are a technical expert. Provide a detailed, precise answer "
            "with examples where appropriate. Be thorough but clear."
        ),
        HumanMessage(content=state["user_input"]),
    ]
    result = llm.invoke(messages)
    return {"response": f"🔧 [Technical Response]\n\n{result.content}"}


def handle_general(state: WorkflowState) -> WorkflowState:
    """Handle general questions with friendly, accessible responses."""
    messages = [
        SystemMessage(
            content="You are a friendly assistant. Provide a helpful, easy-to-understand answer. "
            "Keep it conversational and approachable."
        ),
        HumanMessage(content=state["user_input"]),
    ]
    result = llm.invoke(messages)
    return {"response": f"💬 [General Response]\n\n{result.content}"}


def route_question(state: WorkflowState) -> Literal["technical", "general"]:
    """Route to the appropriate handler based on classification."""
    return state["category"]


def create_workflow():
    workflow = StateGraph(WorkflowState)

    # Add nodes
    workflow.add_node("classify", classify_question)
    workflow.add_node("technical", handle_technical)
    workflow.add_node("general", handle_general)

    # Set entry point
    workflow.set_entry_point("classify")

    # Add conditional routing
    workflow.add_conditional_edges(
        "classify",
        route_question,
        {
            "technical": "technical",
            "general": "general",
        },
    )

    # Both handlers lead to END
    workflow.add_edge("technical", END)
    workflow.add_edge("general", END)

    return workflow.compile()


if __name__ == "__main__":
    app = create_workflow()

    # Test with different types of questions
    questions = [
        "How do neural networks learn?",
        "What's a good recipe for chocolate cake?",
    ]

    for question in questions:
        print("=" * 60)
        print(f"❓ Question: {question}\n")

        result = app.invoke(
            {
                "user_input": question,
                "category": "",
                "response": "",
            }
        )

        print(f"📂 Category: {result['category']}")
        print(f"\n{result['response']}")
        print()
