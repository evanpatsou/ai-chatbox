"""
Tool definitions + dispatcher.

`TOOLS` is the JSON schema list handed to OpenAI. `dispatch()` runs whichever
tool the model picked and returns a JSON-serialisable result.

To expose more of your data, add an entry to TOOLS and a branch in dispatch()
that calls the matching function in database.py. The descriptions matter — the
model relies on them to choose correctly, so write them like you'd write docs
for a junior dev.
"""
from __future__ import annotations

import json
from typing import Any

import database as db

TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_items",
            "description": (
                "Search the catalog for items matching a free-text query and/or "
                "filters. Use this for any 'find / show me / do you have' request. "
                "Returns a small page of the best matches, not the whole catalog."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Keywords to match in item name/description.",
                    },
                    "category": {
                        "type": "string",
                        "description": "Restrict to one category. Call list_categories if unsure.",
                    },
                    "max_price": {
                        "type": "number",
                        "description": "Only return items at or below this price.",
                    },
                    "in_stock_only": {
                        "type": "boolean",
                        "description": "If true, exclude out-of-stock items.",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_item",
            "description": "Get full details for one item by its numeric id.",
            "parameters": {
                "type": "object",
                "properties": {
                    "item_id": {"type": "integer", "description": "The item's id."}
                },
                "required": ["item_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_categories",
            "description": "List all available categories. Use to orient the user or validate a category filter.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]


def dispatch(name: str, args: dict[str, Any]) -> str:
    """Run a tool by name and return its result as a JSON string."""
    if name == "search_items":
        result: Any = db.search_items(
            query=args.get("query"),
            category=args.get("category"),
            max_price=args.get("max_price"),
            in_stock_only=args.get("in_stock_only", False),
        )
    elif name == "get_item":
        result = db.get_item(int(args["item_id"]))
    elif name == "list_categories":
        result = db.list_categories()
    else:
        result = {"error": f"Unknown tool: {name}"}

    return json.dumps(result, ensure_ascii=False)


# Human-readable labels surfaced to the UI as a "searching…" status line.
TOOL_LABELS = {
    "search_items": "Searching the catalog",
    "get_item": "Looking up item details",
    "list_categories": "Checking categories",
}
