# mcp_server.py

# Import FastMCP class from fastmcp package
# FastMCP helps convert FastAPI apps into MCP-compatible servers
from fastmcp import FastMCP

# Import the existing FastAPI app from main.py
# Make sure your main.py file contains: app = FastAPI()
from main import app


# Convert the FastAPI application into an MCP server
# This allows AI tools (like Claude Desktop, etc.) to interact with your API
mcp = FastMCP.from_fastapi(
    app=app,  # Pass your FastAPI instance here
    name="Expense Tracker server",  # Name shown to MCP clients
)


# Run the MCP server only if this file is executed directly
# (Not when imported as a module)
if __name__ == "__main__":
    mcp.run()  # Start the MCP server
