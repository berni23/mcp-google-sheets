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

@mcp.tool()
def create_chart(
    spreadsheet_id: str,
    sheet_id: int,
    chart_type: str,
    title: str,
    data_range: str,
    x_axis_title: str = "",
    y_axis_title: str = "",
    legend_position: str = "BOTTOM_LEGEND",
    position_sheet_id: int = None,
    position_row_index: int = 0,
    position_column_index: int = 0
) -> Any:
    """
    Create a chart in a Google Sheet.

    Args:
        spreadsheet_id: The ID of the spreadsheet
        sheet_id: The ID of the sheet containing the data (0 for first sheet)
        chart_type: Type of chart (LINE, COLUMN, BAR, PIE, SCATTER, etc.)
        title: Title of the chart
        data_range: Data range in A1 notation (e.g., "A1:B10")
        x_axis_title: Title for X-axis (optional)
        y_axis_title: Title for Y-axis (optional)
        legend_position: Position of legend (BOTTOM_LEGEND, RIGHT_LEGEND, TOP_LEGEND, LEFT_LEGEND, NO_LEGEND)
        position_sheet_id: Sheet ID where to place chart (None for new sheet, same as sheet_id for same sheet)
        position_row_index: Row position for chart placement (0-based)
        position_column_index: Column position for chart placement (0-based)

    Returns:
        The response from the batchUpdate API call
    """

    # Parse the data range to get start/end indices
    import re
    match = re.match(r'([A-Z]+)(\d+):([A-Z]+)(\d+)', data_range)
    if not match:
        raise ValueError(f"Invalid data range format: {data_range}. Use format like 'A1:B10'")

    def column_letter_to_index(letter):
        """Convert column letter to 0-based index (A=0, B=1, etc.)"""
        result = 0
        for char in letter:
            result = result * 26 + (ord(char) - ord('A') + 1)
        return result - 1

    start_col = column_letter_to_index(match.group(1))
    start_row = int(match.group(2)) - 1  # Convert to 0-based
    end_col = column_letter_to_index(match.group(3)) + 1  # End is exclusive
    end_row = int(match.group(4))  # End is exclusive

    # Determine chart position
    if position_sheet_id is None:
        chart_position = {"newSheet": True}
    else:
        chart_position = {
            "overlayPosition": {
                "anchorCell": {
                    "sheetId": position_sheet_id,
                    "rowIndex": position_row_index,
                    "columnIndex": position_column_index
                }
            }
        }

    # Build axis configuration
    axis_config = []
    if chart_type in ["LINE", "COLUMN", "BAR", "SCATTER"]:
        axis_config.append({
            "position": "BOTTOM_AXIS",
            "title": x_axis_title
        })
        axis_config.append({
            "position": "LEFT_AXIS",
            "title": y_axis_title
        })

    # Create the chart request
    chart_request = {
        "addChart": {
            "chart": {
                "spec": {
                    "title": title,
                    "basicChart": {
                        "chartType": chart_type,
                        "legendPosition": legend_position,
                        "axis": axis_config,
                        "domains": [{
                            "domain": {
                                "sourceRange": {
                                    "sources": [{
                                        "sheetId": sheet_id,
                                        "startRowIndex": start_row,
                                        "endRowIndex": end_row,
                                        "startColumnIndex": start_col,
                                        "endColumnIndex": start_col + 1  # First column for domain
                                    }]
                                }
                            }
                        }],
                        "series": [{
                            "series": {
                                "sourceRange": {
                                    "sources": [{
                                        "sheetId": sheet_id,
                                        "startRowIndex": start_row,
                                        "endRowIndex": end_row,
                                        "startColumnIndex": start_col + 1,  # Second column for series
                                        "endColumnIndex": end_col
                                    }]
                                }
                            }
                        }],
                        "headerCount": 1
                    }
                },
                "position": chart_position
            }
        }
    }

    # For pie charts, use different configuration
    if chart_type == "PIE":
        chart_request["addChart"]["chart"]["spec"]["pieChart"] = {
            "legendPosition": legend_position,
            "domain": {
                "sourceRange": {
                    "sources": [{
                        "sheetId": sheet_id,
                        "startRowIndex": start_row,
                        "endRowIndex": end_row,
                        "startColumnIndex": start_col,
                        "endColumnIndex": start_col + 1
                    }]
                }
            },
            "series": {
                "sourceRange": {
                    "sources": [{
                        "sheetId": sheet_id,
                        "startRowIndex": start_row,
                        "endRowIndex": end_row,
                        "startColumnIndex": start_col + 1,
                        "endColumnIndex": end_col
                    }]
                }
            }
        }
        # Remove basicChart for pie charts
        del chart_request["addChart"]["chart"]["spec"]["basicChart"]

    # Execute the batch update
    body = {"requests": [chart_request]}
    result = (
        sheets_service.spreadsheets()
        .batchUpdate(spreadsheetId=spreadsheet_id, body=body)
        .execute()
    )

    return result

# ---------------- RUN THE MCP SERVER ----------------
if __name__ == "__main__":
    print("Starting Google Sheets MCP server...")
    asyncio.run(mcp.run_stdio_async())

