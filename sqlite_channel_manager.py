import sqlite3
from threading import RLock
from channel import Channel
from database import get_connection, initialize_database


class ChannelManager:

    def __init__(self):
        self.lock = RLock()
        initialize_database()

    @staticmethod
    def _to_channel(row):
        data = dict(row)
        data["enabled"] = bool(data["enabled"])
        return Channel.from_dict(data)

    def _fetch_channels(self, query, parameters=()):
        with self.lock:
            connection = get_connection()

            try:
                rows = connection.execute(
                    query, parameters
                ).fetchall()

                return [
                    self._to_channel(row)
                    for row in rows
                ]

            finally:
                connection.close()

    @property
    def channels(self):
        return self._fetch_channels(
            "SELECT * FROM channels"
        )

    def get_channel(self, channel_id):
        channels = self._fetch_channels(
            "SELECT * FROM channels WHERE id = ?",
            (channel_id,)
        )

        return channels[0] if channels else None

    def get_enabled_channels(self):
        return self._fetch_channels(
            "SELECT * FROM channels WHERE enabled = 1"
        )

    def search_channels(self, query):
        return [
            channel
            for channel in self.channels
            if query.lower() in channel.name.lower()
        ]

    def get_categories(self):
        with self.lock:
            connection = get_connection()

            try:
                rows = connection.execute("""
                    SELECT DISTINCT category
                    FROM channels
                    ORDER BY category
                """).fetchall()

                return [row["category"] for row in rows]

            finally:
                connection.close()

    def get_sorted_channels(self):
        return sorted(
            self.channels,
            key=lambda c: c.name.lower()
        )

    def get_channel_names(self):
        return [
            channel.name
            for channel in self.channels
        ]

    def add_channel(self, channel):
        with self.lock:
            connection = get_connection()

            try:
                with connection:
                    connection.execute("""
                        INSERT INTO channels (
                            id, name, url, platform,
                            category, enabled
                        )
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        channel.channel_id,
                        channel.name,
                        channel.url,
                        channel.platform,
                        channel.category,
                        int(channel.enabled)
                    ))

            except sqlite3.IntegrityError as error:
                raise ValueError(
                    "Channel violates database constraints."
                ) from error

            finally:
                connection.close()

    def remove_channel(self, channel_id):
        with self.lock:
            connection = get_connection()

            try:
                with connection:
                    cursor = connection.execute(
                        "DELETE FROM channels WHERE id = ?",
                        (channel_id,)
                    )

                    if cursor.rowcount == 0:
                        raise ValueError("Channel not found.")

            finally:
                connection.close()

    def set_channel_enabled(self, channel_id, enabled):
        if not isinstance(enabled, bool):
            raise ValueError("Enabled must be a Boolean.")

        with self.lock:
            connection = get_connection()

            try:
                with connection:
                    cursor = connection.execute("""
                        UPDATE channels
                        SET enabled = ?
                        WHERE id = ?
                    """, (
                        int(enabled),
                        channel_id
                    ))

                    if cursor.rowcount == 0:
                        raise ValueError("Channel not found.")

                    row = connection.execute(
                        "SELECT * FROM channels WHERE id = ?",
                        (channel_id,)
                    ).fetchone()

                    return self._to_channel(row)

            finally:
                connection.close()
