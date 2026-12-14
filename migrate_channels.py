import json
from pathlib import Path
from database import get_connection, initialize_database

JSON_FILE = Path("/opt/stream-gateway/channels.json")


def migrate_channels():
    initialize_database()

    with JSON_FILE.open("r") as file:
        channels = json.load(file)["channels"]

    connection = get_connection()

    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")

            count = connection.execute(
                "SELECT COUNT(*) FROM channels"
            ).fetchone()[0]

            if count != 0:
                raise RuntimeError("Database is not empty.")

            for channel in channels:
                connection.execute("""
                    INSERT INTO channels (
                        id, name, url, platform,
                        category, enabled
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    channel["id"],
                    channel["name"],
                    channel["url"],
                    channel["platform"],
                    channel["category"],
                    int(channel["enabled"])
                ))

        print(f"Successfully migrated {len(channels)} channels.")

    finally:
        connection.close()


if __name__ == "__main__":
    migrate_channels()
