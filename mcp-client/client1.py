# Import standard libraries
import asyncio  # For running asynchronous code
import json     # For loading and parsing JSON files
import os       # For interacting with the operating system

# Import dotenv to securely load environment variables from a .env file
from dotenv import load_dotenv

# Import LangChain MCP client for connecting to multiple MCP servers
from langchain_mcp_adapters.client import MultiServerMCPClient

# Import Groq LLM interface from LangChain
from langchain_groq import ChatGroq

# Import ToolMessage class to send tool call results back to LLM
from langchain_core.messages import ToolMessage

# Load environment variables from .env file
load_dotenv()

# Retrieve API key for Groq from environment variables
Groq_API_KEY = os.getenv("Groq_API_KEY")

# Set the API key in the environment to make it available to other libraries
os.environ["Groq_API_KEY"] = Groq_API_KEY

# Load MCP server configuration from JSON file
server_config_path = os.path.join(os.path.dirname(__file__), "browser_mcp.json")
with open(server_config_path) as f:
    config = json.load(f)

# Extract server information; supports either a nested dict or flat config
servers = config.get("mcpServers", config)

# Define the main asynchronous function
async def main():
    # Create an MCP client that connects to multiple servers
    client = MultiServerMCPClient(servers)

    # Fetch the list of available tools from all connected servers
    tools = await client.get_tools()

    # Create a dictionary of tools by their name for easy lookup
    named_tools = {}
    for tool in tools:
        named_tools[tool.name] = tool

    # Print the list of available tools
    print("Available tools:", named_tools.keys())

    # Initialize the ChatGroq LLM with specific parameters
    llm = ChatGroq(
        model="qwen/qwen3-32b",      # Model name
        temperature=0,                # Deterministic output
        max_tokens=None,              # No limit on output length
        reasoning_format="parsed",    # Output format for reasoning
        timeout=None,                 # No timeout for API calls
        max_retries=2,                # Retry twice if request fails
        # other optional parameters can be added here
    )

    # Bind the retrieved tools to the LLM so it can invoke them
    llm_with_tools = llm.bind_tools(tools)

    # Prompt for the LLM
    prompt = "ad today 2000 for moroing food ."

    # Send the prompt to the LLM and get its response asynchronously
    response = await llm_with_tools.ainvoke(prompt)

    # If the LLM did not suggest any tool calls, just print its reply
    if not getattr(response, "tool_calls", None):
        print("\nLLM Reply:", response.content)
        return

    # If LLM suggested tool calls, process each tool call
    tool_messages = []
    for tc in response.tool_calls:
        selected_tool = tc["name"]              # Name of the tool to invoke
        selected_tool_args = tc.get("args") or {}  # Arguments for the tool
        selected_tool_id = tc["id"]             # Unique ID for tracking

        # Call the selected tool asynchronously with the given arguments
        result = await named_tools[selected_tool].ainvoke(selected_tool_args)

        # Wrap the tool result in a ToolMessage for LLM feedback
        tool_messages.append(ToolMessage(tool_call_id=selected_tool_id, content=json.dumps(result)))

    # Send the original prompt, LLM response, and tool results back to the LLM for final output
    final_response = await llm_with_tools.ainvoke([prompt, response, *tool_messages])

    # Print the final response after tool execution
    print(f"Final response: {final_response.content}")

# Entry point of the script
if __name__ == '__main__':
    # Run the main async function using asyncio
    asyncio.run(main())
