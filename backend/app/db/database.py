"""SQLite connection handling, schema creation and seed data."""
import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.config import settings

logger = logging.getLogger(__name__)

# (product_name, category, alloy_grade, price_per_mt, availability)
PRODUCT_CATALOG_SEED = [
    ("Primary Aluminium Ingot", "Ingot", "P1020A (99.7%)", 235000, "available"),
    ("Extrusion Billet 6063", "Billet", "6063", 255000, "available"),
    ("Extrusion Billet 6061", "Billet", "6061", 260000, "available"),
    ("EC Grade Wire Rod", "Wire Rod", "1350 (EC)", 265000, "available"),
    ("Rolling Slab", "Slab", "1100", 250000, "available"),
    ("Foundry Alloy Ingot", "Ingot", "A356", 245000, "available"),
    ("Flat Rolled Coil", "Rolled Product", "3003", 280000, "not available"),
]

# (product_name, plant, available_qty_mt)
INVENTORY_SEED = [
    ("Primary Aluminium Ingot", "Jharsuguda", 1200),
    ("Extrusion Billet 6063", "Jharsuguda", 800),
    ("Extrusion Billet 6061", "BALCO Korba", 450),
    ("EC Grade Wire Rod", "BALCO Korba", 300),
    ("Rolling Slab", "Jharsuguda", 600),
    ("Foundry Alloy Ingot", "BALCO Korba", 150),
    ("Flat Rolled Coil", "BALCO Korba", 0),
]

SCHEMA = [
    """
    CREATE TABLE IF NOT EXISTS product_catalog (
        product_name TEXT UNIQUE PRIMARY KEY,
        category TEXT,
        alloy_grade TEXT,
        price_per_mt REAL NOT NULL,
        availability TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS inventory (
        product_name TEXT UNIQUE PRIMARY KEY,
        plant TEXT,
        available_qty_mt REAL NOT NULL,
        FOREIGN KEY(product_name) REFERENCES product_catalog(product_name)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS production_allocations (
        allocation_id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_name TEXT NOT NULL,
        customer_name TEXT NOT NULL,
        allocated_qty_mt REAL NOT NULL,
        FOREIGN KEY(product_name) REFERENCES product_catalog(product_name)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sales_orders (
        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_name TEXT NOT NULL,
        product_name TEXT NOT NULL,
        quantity_mt REAL NOT NULL,
        order_value REAL NOT NULL,
        status TEXT,
        FOREIGN KEY(product_name) REFERENCES product_catalog(product_name)
    )
    """,
]

# Child tables first so foreign keys don't block the drop
TABLES_DROP_ORDER = ["sales_orders", "production_allocations", "inventory", "product_catalog"]


def get_connection() -> sqlite3.Connection:
    Path(settings.DB_FILE).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.DB_FILE, check_same_thread=False, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_cursor(commit: bool = False) -> Iterator[sqlite3.Cursor]:
    """Yield a cursor; commit on success (if requested), roll back on error, always close."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(reset: bool = False) -> None:
    """Create tables and seed them if empty. reset=True drops everything first."""
    with db_cursor(commit=True) as cur:
        if reset:
            for table in TABLES_DROP_ORDER:
                cur.execute(f"DROP TABLE IF EXISTS {table}")
            # Restart AUTOINCREMENT counters so IDs begin at 1 again
            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='sqlite_sequence'"
            )
            if cur.fetchone():
                cur.execute("DELETE FROM sqlite_sequence")

        for statement in SCHEMA:
            cur.execute(statement)

        cur.execute("SELECT COUNT(*) FROM product_catalog")
        if cur.fetchone()[0] == 0:
            cur.executemany(
                "INSERT INTO product_catalog (product_name, category, alloy_grade, price_per_mt, availability) "
                "VALUES (?, ?, ?, ?, ?)",
                PRODUCT_CATALOG_SEED,
            )
            cur.executemany(
                "INSERT INTO inventory (product_name, plant, available_qty_mt) VALUES (?, ?, ?)",
                INVENTORY_SEED,
            )
            logger.info("Database seeded with sample data.")

    logger.info("Aluminium DB ready at %s", settings.DB_FILE)
