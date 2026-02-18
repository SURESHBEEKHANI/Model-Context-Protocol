## Model Context Protocol (MCP) Playground

This repository is a small playground for experimenting with the **Model Context Protocol (MCP)** using Python, `fastmcp`, and `fastapi`.  
It contains several example MCP servers and a basic MCP client so you can test, debug, and iterate on MCP integrations locally.

### Project layout

- **`Local MCP Servers/`**: Local MCP servers (including an expense tracker example) that you can run directly on your machine.
- **`Deploy Remote MCP Servers/`**: A version of the expense-tracker-style server intended to be deployed remotely (e.g. on a VM or container).
- **`FastAPI-to-MCP Server/`**: Example of wrapping or exposing a FastAPI application as an MCP server.
- **`mcp-client/`**: Simple Python client examples that speak MCP for testing your servers.
- **`Quick Revision  Notes/`**: Personal notes and scratch space used while iterating on the project.

## Requirements

- **Python**: >= 3.13 (see `pyproject.toml`)
- **uv**: Recommended for managing the virtual environment and dependencies
- **MCP tooling**:
  - `fastmcp` (installed via `uv` from `pyproject.toml`)
  - Optional: Claude Desktop, MCP Inspector, or any other MCP-compatible client

## Install dependencies (root project)

From the repository root:

```bash
cd "D:\Model-Context-Protocol"
uv sync
```

This will create/refresh the virtual environment (if needed) and install the dependencies declared in `pyproject.toml` and `uv.lock`.

## Running a local MCP server (Expense Tracker example)

Most of the root-level examples are structured around a `main.py` entrypoint.  
To run the local expense-tracker-style server with `fastmcp`:

```bash
cd "D:\Model-Context-Protocol\Local MCP Servers"
uv run fastmcp dev main.py
```

This will start the MCP server in development mode so that tools like MCP Inspector or MCP-aware IDEs can connect.

### Installing the server into Claude Desktop

From the same `Local MCP Servers` directory:

```bash
cd "D:\Model-Context-Protocol\Local MCP Servers"
uv run fastmcp install claude-desktop main.py
```

This registers the server with Claude Desktop so it can be used as a tool provider.

## Other examples

- **FastAPI-to-MCP**: Explore `FastAPI-to-MCP Server/main.py` to see how a FastAPI service can be wired into MCP.
- **Remote deployment**: The `Deploy Remote MCP Servers` folder contains a variation of the expense tracker server suitable for remote hosting.
- **MCP client**: The `mcp-client` folder has simple Python clients (`client1.py`, `client2.py`) you can run to exercise and debug MCP servers.

Each example is deliberately small and self-contained so you can open the folder, inspect `main.py`, and adapt it to your own use cases.
