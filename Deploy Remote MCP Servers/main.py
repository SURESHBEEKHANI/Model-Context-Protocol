from fastmcp import FastMCP  # Import the FastMCP library for creating an MCP (Modular Command Processor) app
import os  # Import os module to handle file paths
import aiosqlite  # Import aiosqlite for async SQLite database operations
import asyncio  # Import asyncio to run asynchronous functions

# Paths
DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")  
# Define the path to the SQLite database file "expenses.db" in the current script directory

CATEGORIES_PATH = os.path.join(os.path.dirname(__file__), "categories.json")  
# Define the path to the categories JSON file in the current script directory

# Initialize MCP
mcp = FastMCP("ExpenseTracker")  
# Create a new FastMCP instance named "ExpenseTracker"

# Initialize Database
async def init_db():  
    # Define an asynchronous function to initialize the database
    async with aiosqlite.connect(DB_PATH) as db:  
        # Connect to the SQLite database asynchronously
        await db.execute("""
            CREATE TABLE IF NOT EXISTS expenses(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                note TEXT DEFAULT ''
            )
        """)  
        # Create the 'expenses' table if it doesn't exist, with fields for date, amount, category, etc.
        await db.commit()  
        # Commit the changes to the database

# Run DB initialization
asyncio.run(init_db())  
# Run the init_db() function to ensure the database is initialized

# -------------------------
# MCP Tools
# -------------------------

@mcp.tool()
async def add_expense(date, amount, category, subcategory="", note=""):  
    """Add a new expense entry to the database."""  
    async with aiosqlite.connect(DB_PATH) as db:  
        # Connect to the database
        cur = await db.execute(
            "INSERT INTO expenses(date, amount, category, subcategory, note) VALUES (?,?,?,?,?)",
            (date, amount, category, subcategory, note)
        )  
        # Insert a new expense entry into the database
        await db.commit()  
        # Commit the transaction
        return {"status": "ok", "id": cur.lastrowid}  
        # Return a success status with the inserted record ID

@mcp.tool()
async def list_expenses(start_date, end_date):  
    """List expense entries within an inclusive date range."""  
    async with aiosqlite.connect(DB_PATH) as db:  
        cur = await db.execute(
            """
            SELECT id, date, amount, category, subcategory, note
            FROM expenses
            WHERE date BETWEEN ? AND ?
            ORDER BY id ASC
            """,
            (start_date, end_date)
        )  
        # Select all expenses between start_date and end_date
        rows = await cur.fetchall()  
        # Fetch all matching rows
        cols = [d[0] for d in cur.description]  
        # Get column names from cursor description
        return [dict(zip(cols, r)) for r in rows]  
        # Convert each row to a dictionary and return as a list

@mcp.tool()
async def summarize(start_date, end_date, category=None):  
    """Summarize expenses by category within an inclusive date range."""  
    async with aiosqlite.connect(DB_PATH) as db:  
        query = "SELECT category, SUM(amount) AS total_amount FROM expenses WHERE date BETWEEN ? AND ?"
        params = [start_date, end_date]  
        # Prepare SQL query and parameters

        if category:
            query += " AND category = ?"  
            params.append(category)  
            # Filter by category if provided

        query += " GROUP BY category ORDER BY category ASC"  
        # Group the results by category
        cur = await db.execute(query, params)  
        rows = await cur.fetchall()  
        cols = [d[0] for d in cur.description]  
        return [dict(zip(cols, r)) for r in rows]  
        # Return summary as a list of dictionaries

@mcp.tool()
async def delete_expense(expense_id):  
    """Delete an expense entry by ID."""  
    async with aiosqlite.connect(DB_PATH) as db:  
        cur = await db.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))  
        await db.commit()  
        # Delete the expense with the given ID and commit
        if cur.rowcount:  
            return {"status": "ok", "deleted_id": expense_id}  
            # Return success if a row was deleted
        else:
            return {"status": "error", "message": "Expense not found"}  
            # Return error if no matching expense was found

@mcp.tool()
async def update_expense(expense_id, date=None, amount=None, category=None, subcategory=None, note=None):  
    """Update fields of an existing expense entry."""  
    async with aiosqlite.connect(DB_PATH) as db:  
        fields = []  
        params = []  
        # Prepare list of fields to update and their new values
        if date is not None:
            fields.append("date = ?")
            params.append(date)
        if amount is not None:
            fields.append("amount = ?")
            params.append(amount)
        if category is not None:
            fields.append("category = ?")
            params.append(category)
        if subcategory is not None:
            fields.append("subcategory = ?")
            params.append(subcategory)
        if note is not None:
            fields.append("note = ?")
            params.append(note)

        if not fields:
            return {"status": "error", "message": "No fields provided to update"}  
            # Return error if nothing to update

        params.append(expense_id)  
        query = f"UPDATE expenses SET {', '.join(fields)} WHERE id = ?"  
        cur = await db.execute(query, params)  
        await db.commit()  
        # Execute the update query and commit
        if cur.rowcount:
            return {"status": "ok", "updated_id": expense_id}  
        else:
            return {"status": "error", "message": "Expense not found"}  

@mcp.tool()
async def total_expenses(start_date, end_date):  
    """Calculate total expenses within a date range."""  
    async with aiosqlite.connect(DB_PATH) as db:  
        cur = await db.execute(
            "SELECT SUM(amount) FROM expenses WHERE date BETWEEN ? AND ?",
            (start_date, end_date)
        )  
        row = await cur.fetchone()  
        total = row[0] or 0  
        # Calculate the total expenses, defaulting to 0 if none
        return {"total": total}  

# -------------------------
# MCP Resources
# -------------------------

@mcp.resource("expense://categories", mime_type="application/json")
async def categories():
    # Define a resource endpoint to provide category data
    # Read fresh each time so you can edit the file without restarting
    import aiofiles
    async with aiofiles.open(CATEGORIES_PATH, "r", encoding="utf-8") as f:  
        return await f.read()  
        # Return the contents of categories.json as a string

# -------------------------
# Run MCP Server
# -------------------------
if __name__ == "__main__":
    mcp.run(
        transport="http",  
        host="0.0.0.0",  
        port=8000  
    )  
    # Start the MCP server using HTTP on all interfaces at port 8000
