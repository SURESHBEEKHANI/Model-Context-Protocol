# app.py — Minimal MCP + Streamlit chat
# Correct tool message ordering, no filler rendered in the chat

import os
import json
import asyncio
import streamlit as st
from dotenv import load_dotenv

# ─────────────────────────────
# LangChain imports
# ─────────────────────────────
from langchain_groq import ChatGroq          # LLM interface for Groq models
from langchain_openai import ChatOpenAI      # Optional: OpenAI LLM interface
from langchain_mcp_adapters.client import MultiServerMCPClient  # Connects to multiple MCP servers
from langchain_core.messages import (
    HumanMessage, AIMessage, ToolMessage, SystemMessage
)  # Chat message types for conversation

# ─────────────────────────────
# Load environment variables
# ─────────────────────────────
load_dotenv()  # Load .env variables for API keys etc.

# Retrieve Groq API key from environment variables
Groq_API_KEY = os.getenv("Groq_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
os.environ["Groq_API_KEY"] = Groq_API_KEY  # Ensure libraries can access it
os.environ["TAVILY_API_KEY"] = TAVILY_API_KEY
# Load MCP server configuration
server_config_path = os.path.join(os.path.dirname(__file__), "browser_mcp.json")
with open(server_config_path) as f:
    config = json.load(f)

# Extract MCP servers; supports both nested or flat config
servers = config.get("mcpServers", config)

# Inject Tavily API key for streamable_http servers that need it
_tavily_key = os.getenv("TAVILY_API_KEY")
if _tavily_key:
    for name, srv in list(servers.items()):
        if isinstance(srv, dict) and srv.get("transport") == "streamable_http":
            url = srv.get("url", "")
            if "mcp.tavily.com" in url:
                srv_copy = dict(srv)
                srv_copy["url"] = f"{url.rstrip('/')}/?tavilyApiKey={_tavily_key}"
                servers[name] = srv_copy

# ─────────────────────────────
# System prompt for assistant behavior
# ─────────────────────────────
SYSTEM_PROMPT = (
    "You have access to tools. When you choose to call a tool, do not narrate status updates. "
    "After tools run, return only a concise final answer."
)

# ─────────────────────────────
# Streamlit page setup
# ─────────────────────────────
st.set_page_config(page_title="MCP Chat", page_icon="🧰", layout="centered")
st.title("🧰 MCP Chat")

# ─────────────────────────────
# One-time initialization
# ─────────────────────────────
if "initialized" not in st.session_state:
    # 1) Initialize LLM
    st.session_state.llm = ChatGroq(
        model="qwen/qwen3-32b",      # Model name
        temperature=0,                # Deterministic output
        max_tokens=None,              # No limit on output length
        reasoning_format="parsed",    # Structured reasoning output
        timeout=None,                 # No timeout
        max_retries=2                 # Retry twice on failures
    )

    # 2) Connect to MCP servers and fetch tools
    st.session_state.client = MultiServerMCPClient(servers)
    tools = asyncio.run(st.session_state.client.get_tools())  # Sync call for Streamlit
    st.session_state.tools = tools
    st.session_state.tool_by_name = {t.name: t for t in tools}  # Map for easy lookup

    # 3) Bind tools to the LLM
    st.session_state.llm_with_tools = st.session_state.llm.bind_tools(tools)

    # 4) Initialize conversation history with system prompt
    st.session_state.history = [SystemMessage(content=SYSTEM_PROMPT)]
    st.session_state.initialized = True

# ─────────────────────────────
# Render chat history
# ─────────────────────────────
# Skip system messages and intermediate tool-calling assistant messages
for msg in st.session_state.history:
    if isinstance(msg, HumanMessage):
        with st.chat_message("user"):
            st.markdown(msg.content)
    elif isinstance(msg, AIMessage):
        # Skip assistant messages containing tool_calls (intermediate “fetching…”)
        if getattr(msg, "tool_calls", None):
            continue
        with st.chat_message("assistant"):
            st.markdown(msg.content)
    # ToolMessage and SystemMessage are not rendered as chat bubbles

# ─────────────────────────────
# User input
# ─────────────────────────────
user_text = st.chat_input("Type a message…")
if user_text:
    # Add user message to chat and session state
    with st.chat_message("user"):
        st.markdown(user_text)
    st.session_state.history.append(HumanMessage(content=user_text))

    # First pass: LLM decides whether to call any tools
    first = asyncio.run(st.session_state.llm_with_tools.ainvoke(st.session_state.history))
    tool_calls = getattr(first, "tool_calls", None)

    if not tool_calls:
        # No tool calls → show assistant reply directly
        with st.chat_message("assistant"):
            st.markdown(first.content or "")
        st.session_state.history.append(first)
    else:
        # ── TOOL EXECUTION ORDER ──
        # 1) Append assistant message WITH tool_calls (do NOT render)
        st.session_state.history.append(first)

        # 2) Execute requested tools and append ToolMessages (do NOT render)
        tool_msgs = []
        for tc in tool_calls:
            name = tc["name"]
            args = tc.get("args") or {}

            # If args is a string, try to parse JSON
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except Exception:
                    pass

            # Find the corresponding tool and invoke it
            tool = st.session_state.tool_by_name[name]
            res = asyncio.run(tool.ainvoke(args))
            # Wrap tool result in ToolMessage and append to history
            tool_msgs.append(ToolMessage(tool_call_id=tc["id"], content=json.dumps(res)))

        st.session_state.history.extend(tool_msgs)

        # 3) Final assistant reply using tool outputs → render & store
        final = asyncio.run(st.session_state.llm.ainvoke(st.session_state.history))
        with st.chat_message("assistant"):
            st.markdown(final.content or "")
        st.session_state.history.append(AIMessage(content=final.content or ""))
