"""
Data access layer  —  THIS IS THE FILE YOU REPLACE.
=====================================================

Everything the chatbot can "see" goes through the functions at the bottom of
this file (`search_items`, `get_item`, `list_categories`). They are the only
thing the LLM can call.

Right now they run against a seeded in-memory SQLite database so the project
runs out of the box. To connect YOUR data, you have two options:

  1. Point these functions at your real database
     (Postgres/MySQL/Mongo/etc.) — just change the bodies.
  2. Make them call your existing REST API with `httpx`/`requests`.

The function *signatures* and *return shapes* are the contract the LLM relies
on, so keep those stable and you can swap the internals freely.

Why this design scales to 10k+ items: the model never receives the whole
table. It calls `search_items(...)`, the database does the filtering, and only
a small page of matching rows (capped by MAX_RESULTS_PER_QUERY) is returned.
"""
from __future__ import annotations

import sqlite3
from typing import Any

from config import settings

# --------------------------------------------------------------------------
# Demo dataset.  Replace this whole block with your real connection.
# --------------------------------------------------------------------------

_DEMO_ROWS = [
    # (id, name, category, price, in_stock, description)
    (1, "Aurora Wireless Headphones", "Audio", 199.0, 1,
     "Over-ear headphones with active noise cancellation and 30h battery."),
    (2, "Pulse Bluetooth Earbuds", "Audio", 89.0, 1,
     "Compact earbuds with wireless charging case and IPX5 water resistance."),
    (3, "Studio Desk Microphone", "Audio", 129.0, 0,
     "Cardioid USB condenser mic for podcasting and streaming."),
    (4, "Nimbus 14 Laptop", "Computers", 1299.0, 1,
     "14-inch ultrabook, 16GB RAM, 512GB SSD, 18h battery life."),
    (5, "Nimbus 16 Pro Laptop", "Computers", 1899.0, 1,
     "16-inch workstation laptop with discrete GPU and 32GB RAM."),
    (6, "Mech Keyboard K2", "Accessories", 119.0, 1,
     "Hot-swappable mechanical keyboard with tactile brown switches."),
    (7, "Glide Ergonomic Mouse", "Accessories", 59.0, 1,
     "Vertical ergonomic mouse with adjustable DPI and silent clicks."),
    (8, "4K Vision Monitor 27\"", "Displays", 449.0, 1,
     "27-inch 4K IPS monitor, 99% sRGB, USB-C 90W power delivery."),
    (9, "Curve Ultrawide 34\"", "Displays", 699.0, 0,
     "34-inch curved ultrawide, 144Hz, ideal for productivity and gaming."),
    (10, "TravelHub USB-C Dock", "Accessories", 79.0, 1,
     "7-in-1 USB-C hub with HDMI, ethernet, SD and 100W passthrough."),
    (11, "PowerCore 20k Battery", "Accessories", 49.0, 1,
     "20,000mAh power bank with 30W fast charging and dual USB-C."),
    (12, "Sonic Smart Speaker", "Audio", 99.0, 1,
     "Voice-controlled smart speaker with room-filling 360° sound."),
]


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE items(
            id INTEGER PRIMARY KEY, name TEXT, category TEXT,
            price REAL, in_stock INTEGER, description TEXT)"""
    )
    conn.executemany(
        "INSERT INTO items VALUES (?,?,?,?,?,?)", _DEMO_ROWS
    )
    return conn


# A single shared connection is fine for the demo. For production use your
# pooled DB client / ORM session instead.
_DB = _connect()


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "category": row["category"],
        "price": row["price"],
        "in_stock": bool(row["in_stock"]),
        "description": row["description"],
    }


# --------------------------------------------------------------------------
# Public functions the LLM is allowed to call (via tools.py).
# Keep names, args and return shapes stable.
# --------------------------------------------------------------------------

def search_items(
    query: str | None = None,
    category: str | None = None,
    max_price: float | None = None,
    in_stock_only: bool = False,
) -> list[dict[str, Any]]:
    """Filtered, paginated search. Returns at most MAX_RESULTS_PER_QUERY rows."""
    sql = "SELECT * FROM items WHERE 1=1"
    params: list[Any] = []
    if query:
        sql += " AND (name LIKE ? OR description LIKE ?)"
        like = f"%{query}%"
        params += [like, like]
    if category:
        sql += " AND category = ? COLLATE NOCASE"
        params.append(category)
    if max_price is not None:
        sql += " AND price <= ?"
        params.append(max_price)
    if in_stock_only:
        sql += " AND in_stock = 1"
    sql += " ORDER BY price ASC LIMIT ?"
    params.append(settings.MAX_RESULTS_PER_QUERY)

    rows = _DB.execute(sql, params).fetchall()
    return [_row_to_dict(r) for r in rows]


def get_item(item_id: int) -> dict[str, Any] | None:
    """Fetch a single item's full detail by id."""
    row = _DB.execute("SELECT * FROM items WHERE id = ?", [item_id]).fetchone()
    return _row_to_dict(row) if row else None


def list_categories() -> list[str]:
    """Return the distinct categories available, so the bot can guide users."""
    rows = _DB.execute(
        "SELECT DISTINCT category FROM items ORDER BY category"
    ).fetchall()
    return [r["category"] for r in rows]
