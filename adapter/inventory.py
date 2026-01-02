import json
import os
import pprint
import sqlite3
from pathlib import Path

import arrow
from decouple import config


class FakeNewsToArcInventory:
    def __init__(self, env: str, max_workers: int = 8):
        self.env = env
        self.max_workers = max_workers

        # Database setup
        if self.env == "sandbox":
            db_name = "example_etl_fakenews_inventory_sandbox.db"
        else:
            db_name = "example_etl_fakenews_inventory.db"

        # Get the database path
        self.db_path = self.get_db_path(db_name)
        # Connect to an SQLite database (or create it if it doesn't exist)
        self.conn = sqlite3.connect(self.db_path)

    def ensure_databases_dir(self):
        """Ensure the databases directory exists"""
        # Get the directory where this script is located
        script_dir = os.path.dirname(os.path.abspath(__file__))
        databases_dir = os.path.join(script_dir, "databases")
        os.makedirs(databases_dir, exist_ok=True)
        return databases_dir

    def get_db_path(self, db_name: str) -> str:
        """Get the full path for a database file in the databases directory"""
        databases_dir = self.ensure_databases_dir()
        return os.path.join(databases_dir, db_name)

    def inventory_db(self) -> None:
        """Create database tables if they don't exist"""
        inventory_table_sql = """CREATE TABLE IF NOT EXISTS inventory (
            arc_id  STRING              CONSTRAINT arc_id_constraint UNIQUE ON CONFLICT REPLACE
                                        NOT NULL,
            env                         STRING NOT NULL,
            content_type                STRING NOT NULL,
            fake_news_identifier        STRING,
            converter_function          STRING,
            status_note                 STRING,
            updated_date                DATETIME NOT NULL
        ); """

        try:
            c = self.conn.cursor()
            c.execute(inventory_table_sql)
            self.conn.commit()
            print(f"Database created/opened at: {os.path.abspath(self.db_path)}")
        except sqlite3.Error as e:
            print(f"Error creating inventory table: {e}")

    def add_inventory(self, inventory: tuple) -> int:
        """Add inventory to database"""
        sql = """ INSERT INTO inventory(arc_id, env, content_type, fake_news_identifier, converter_function, status_note, updated_date) 
                  VALUES (?, ?, ?, ?, ?, ?, ?) """
        # Create a cursor object using the cursor() method
        cursor = self.conn.cursor()
        try:
            cursor.execute(sql, inventory)
        except Exception as e:
            sql = """ UPDATE inventory SET fake_news_identifier = ?, converter_function = ?, status_note = ?, updated_date = ? WHERE arc_id = ? AND env = ? AND content_type = ?"""
            cursor.execute(
                sql,
                (
                    inventory[3],
                    inventory[4],
                    inventory[5],
                    inventory[6],
                    inventory[0],
                    inventory[1],
                    inventory[2],
                ),
            )
        self.conn.commit()
        return cursor.lastrowid

    def load_inventory(
        self,
        arc_id: str,
        env: str,
        content_type: str,
        identifier: str,
        converter: str,
        status_note: str,
    ) -> None:
        """Add inventory to database"""
        self.add_inventory(
            (
                arc_id,
                self.env,
                content_type,
                identifier,
                converter,
                status_note,
                arrow.utcnow().format("YYYY-MM-DD HH:mm:SS.SSS"),
            )
        )
        return


if __name__ == "__main__":
    """
    Test examples for the inventory database.

    Uncomment the examples you want to run. Each example demonstrates different
    aspects of inventory management:
    - Database initialization
    - Adding items with different statuses
    - Updating item status (upsert behavior)
    """
    current_dir = Path(__file__).parent
    fixtures_dir = current_dir.parent / "fixtures"
    env = config("ENV", "sandbox")

    # ============================================================================
    # EXAMPLE 1: Initialize database and add a single item
    # ============================================================================
    print("\n=== Example 1: Initialize database and add a single item ===")
    inventory_db = FakeNewsToArcInventory(env)
    inventory_db.inventory_db()

    fixture_path = fixtures_dir / "fake_news_with_content_image_identified.json"
    with open(fixture_path, "r") as f:
        fixture_data = json.load(f)

    inventory_db.load_inventory(
        fixture_data["ans_id"],
        env,
        fixture_data.get("arc_xp_type"),
        fixture_data.get("content", {})
        .get("extra_properties", {})
        .get("identifier", ""),
        fixture_data.get("converter_name", ""),
        "inventoried",
    )
    print(f"Added item: {fixture_data['ans_id']} with status 'inventoried'")

    # ============================================================================
    # EXAMPLE 2: Update item status through the pipeline
    # ============================================================================
    # print("\n=== Example 2: Update item status through the pipeline ===")
    # # The same item progresses through different statuses
    # arc_id = fixture_data["ans_id"]
    # content_type = fixture_data.get("arc_xp_type")
    # identifier = fixture_data.get("content", {}).get("extra_properties", {}).get("identifier", "")
    # converter = fixture_data.get("converter_name", "")
    #
    # # Status 1: Inventoried (after identification)
    # inventory_db.load_inventory(arc_id, env, content_type, identifier, converter, "inventoried")
    # print(f"Status updated: inventoried")
    #
    # # Status 2: Transformed (after conversion)
    # inventory_db.load_inventory(arc_id, env, content_type, identifier, converter, "transformed")
    # print(f"Status updated: transformed")
    #
    # # Status 3: Submitted (after loading to Arc XP)
    # inventory_db.load_inventory(arc_id, env, content_type, identifier, converter, "transformed_and_submitted_to_migration_center")
    # print(f"Status updated: transformed_and_submitted_to_migration_center")

    # Close the connection to ensure the database file is written to disk
    inventory_db.conn.close()
    print("\nDatabase connection closed.")
