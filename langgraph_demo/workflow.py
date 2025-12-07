"""
LangGraph demo workflow using local LM Studio as the inference engine.

This demonstrates a simple multi-step workflow:
1. Analyze the user's question
2. Generate a response
3. Format the final output
"""

from typing import TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph


# Define the state that flows through the graph
class WorkflowState(TypedDict):
    user_input: str
    analysis: str
    response: str
    final_output: str


# Initialize the LLM pointing to local LM Studio
llm = ChatOpenAI(
    base_url="http://localhost:1234/v1",
    api_key="not-needed",  # LM Studio doesn't require an API key
    model="deepseek/deepseek-r1-0528-qwen3-8b",
    temperature=0.7,
)


def analyze_input(state: WorkflowState) -> WorkflowState:
    """Analyze the user's input to understand intent."""
    messages = [
        SystemMessage(content="You are an analyzer. Briefly describe what the user is asking for in one sentence."),
        HumanMessage(content=state["user_input"]),
    ]
    result = llm.invoke(messages)
    return {"analysis": result.content}


def generate_response(state: WorkflowState) -> WorkflowState:
    """Generate a response based on the analysis."""
    messages = [
        SystemMessage(content="You are a helpful assistant. Answer the user's question based on this analysis."),
        HumanMessage(content=f"Analysis: {state['analysis']}\n\nOriginal question: {state['user_input']}"),
    ]
    result = llm.invoke(messages)
    return {"response": result.content}


def format_output(state: WorkflowState) -> WorkflowState:
    """Format the final output nicely."""
    final = f"📝 Analysis: {state['analysis']}\n\n💬 Response: {state['response']}"
    return {"final_output": final}


# Build the graph
def create_workflow():
    workflow = StateGraph(WorkflowState)

    # Add nodes
    workflow.add_node("analyze", analyze_input)
    workflow.add_node("generate", generate_response)
    workflow.add_node("format", format_output)

    # Define edges (the flow)
    workflow.set_entry_point("analyze")
    workflow.add_edge("analyze", "generate")
    workflow.add_edge("generate", "format")
    workflow.add_edge("format", END)

    return workflow.compile()


if __name__ == "__main__":
    # Create and run the workflow
    app = create_workflow()

    # Example input
    initial_state = {
        "user_input": "What are the benefits of using Python for machine learning?",
        "analysis": "",
        "response": "",
        "final_output": "",
    }

    print("🚀 Starting LangGraph workflow...\n")
    print(f"Question: {initial_state['user_input']}\n")
    print("-" * 50)

    # Run the workflow
    result = app.invoke(initial_state)

    print(result["final_output"])
