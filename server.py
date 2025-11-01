from typing import Any
import asyncio
from mcp.server.fastmcp import FastMCP
from google.oauth2 import service_account
from googleapiclient.discovery import build
import os

# ---------------- MCP SERVER INITIALIZATION ----------------
mcp = FastMCP("google-sheets")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SERVICE_ACCOUNT_FILE = os.path.join(SCRIPT_DIR, "credentials.json")
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

creds = service_account.Credentials.from_service_account_file(
    SERVICE_ACCOUNT_FILE, scopes=SCOPES
)
sheets_service = build("sheets", "v4", credentials=creds)

# ---------------- MCP TOOLS ----------------
@mcp.tool()
def read_sheet(spreadsheet_id: str, range_: str) -> Any:
    """
    Read values from a Google Sheet.
    Returns a list of rows, each row is a list of cell values.
    """
    result = (
        sheets_service.spreadsheets()
        .values()
        .get(spreadsheetId=spreadsheet_id, range=range_)
        .execute()
    )
    return result.get("values", [])

@mcp.tool()
def write_sheet(spreadsheet_id: str, range_: str, values: list[list[Any]]) -> Any:
    """
    Write values to a Google Sheet.
    'values' should be a list of rows, each row a list of cell values.
    """
    body = {"values": values}
    result = (
        sheets_service.spreadsheets()
        .values()
        .update(
            spreadsheetId=spreadsheet_id,
            range=range_,
            valueInputOption="RAW",
            body=body,
        )
        .execute()
    )
    return result

@mcp.tool()
def append_sheet(spreadsheet_id: str, range_: str, values: list[list[Any]]) -> Any:
    """
    Append rows to a Google Sheet.
    """
    body = {"values": values}
    result = (
        sheets_service.spreadsheets()
        .values()
        .append(
            spreadsheetId=spreadsheet_id,
            range=range_,
            valueInputOption="RAW",
            insertDataOption="INSERT_ROWS",
            body=body,
        )
        .execute()
    )
    return result

# ---------------- RUN THE MCP SERVER ----------------
if __name__ == "__main__":
    print("Starting Google Sheets MCP server...")
    asyncio.run(mcp.run_stdio_async())
