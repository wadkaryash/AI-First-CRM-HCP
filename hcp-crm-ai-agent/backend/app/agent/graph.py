"""
LangGraph agent that powers the conversational "Log Interaction" chat.

Graph shape:

    START -> agent (LLM decides: respond, or call a tool)
               |         \\
               |          -> tools (ToolNode executes log_interaction / edit_interaction / ...)
               |                 |
               v                 v
              END  <----------- agent (loop back with tool result, LLM formulates reply)

The agent node is a Groq-hosted LLM (gemma2-9b-it) bound with the 5 tools
defined in tools.py. LangGraph's prebuilt ToolNode + conditional edge
(`tools_condition`) handles the routing between "call a tool" and "final
answer", which is the standard ReAct-style loop.
"""
import os
from typing import Annotated, TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.messages import SystemMessage

from app.agent.llm import get_llm
from app.agent.tools import ALL_TOOLS, set_db_session

SYSTEM_PROMPT = """You are an AI assistant embedded in a pharma CRM, helping a
field representative log and manage interactions with Healthcare Professionals
(HCPs) through natural conversation.

Your job:
1. When the rep describes what happened during a visit/call, use the
   `log_interaction` tool to save it (pass their raw description as-is;
   the tool itself extracts structured fields).
2. When the rep wants to change something about a previously logged
   interaction, use `edit_interaction`.
3. Use `get_hcp_history` if the rep asks about past interactions or if you
   need context before logging.
4. Use `schedule_follow_up` when the rep mentions a next step or follow-up.
5. Use `get_product_info` if the rep asks about product talking points.

Always confirm back to the rep in plain, concise language what was logged or
changed. Be efficient - don't ask unnecessary clarifying questions if the
notes are reasonably clear; make sensible defaults and let the rep correct
you afterward via `edit_interaction`.
"""


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


def build_graph():
    llm = get_llm(temperature=0.2)
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    def agent_node(state: AgentState):
        messages = state["messages"]
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    tool_node = ToolNode(ALL_TOOLS)

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)

    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile()


_compiled_graph = None


def get_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()
    return _compiled_graph


def run_agent_turn(db_session, messages: list) -> dict:
    """
    Run one turn of the agent given the full LangChain message history.
    `db_session` is bound onto the tools module so tool functions can
    read/write the database without needing DB args in their LLM-visible
    signature.
    """
    set_db_session(db_session)
    graph = get_graph()
    result = graph.invoke({"messages": messages})
    return result
