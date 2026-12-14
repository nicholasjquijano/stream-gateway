from flask import Blueprint, jsonify, request
from channel import Channel
from urllib.parse import urlparse
from uuid import uuid4
from auth import require_token
import re
import sqlite3
from jellyfin_api import refresh_guide

def create_channel_api(manager):

    api = Blueprint("channel_api", __name__)

    @api.route("/api/channels", methods=["GET"])
    def get_channels():
        query = request.args.get("q", "").strip()

        with manager.lock:
            if query:
                channels = manager.search_channels(query)
            else:
                channels = manager.get_sorted_channels()

            result = [
                channel.to_dict()
                for channel in channels
            ]

        return jsonify(result)

    @api.route("/api/categories", methods=["GET"])
    def get_categories():
        return jsonify(manager.get_categories())

    @api.route("/api/channels", methods=["POST"])
    @require_token
    def add_channel():
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "error": "Invalid JSON data."
            }), 400

        name = data.get("name", "")
        url = data.get("url", "")
        category = data.get("category", "Other")

        if not all(isinstance(value, str)
                   for value in (name, url, category)):
            return jsonify({
                "error": "Fields must be strings."
            }), 400

        name = name.strip()
        url = url.strip()
        category = category.strip() or "Other"

        if not name or not url:
            return jsonify({
                "error": "Name and URL are required."
            }), 400

        if any(char in name + category
               for char in ('"', '\n', '\r')):
            return jsonify({
                "error": "Invalid name or category."
            }), 400

        try:
            parsed = urlparse(url)
        except ValueError:
            return jsonify({
                "error": "Invalid URL."
            }), 400

        if (
            parsed.scheme != "https"
            or parsed.netloc.lower() not in
                ("www.twitch.tv", "twitch.tv")
            or not re.fullmatch(
                r"/[A-Za-z0-9_]{1,25}", parsed.path
            )
            or parsed.query
            or parsed.fragment
        ):
            return jsonify({
                "error": "A valid Twitch channel URL is required."
            }), 400

        try:
            with manager.lock:
                channel_id = uuid4().int % (10**12)

                while manager.get_channel(channel_id) is not None:
                    channel_id = uuid4().int % (10**12)

                channel = Channel(
                    channel_id=channel_id,
                    name=name,
                    url=url,
                    platform="twitch",
                    category=category
                )

                manager.add_channel(channel)
                result = channel.to_dict()

        except ValueError as error:
            return jsonify({"error": str(error)}), 400

        except (OSError, sqlite3.Error):
            return jsonify({
                "error": "Could not save channel."
            }), 500

        refresh_guide()
        return jsonify(result), 201


    @api.route("/api/channels/<int:channel_id>",
               methods=["DELETE"])
    @require_token
    def delete_channel(channel_id):
        try:
            manager.remove_channel(channel_id)

        except ValueError:
            return jsonify({
                "error": "Channel not found."
            }), 404

        except (OSError, sqlite3.Error):
            return jsonify({
                "error": "Could not save channel changes."
            }), 500

        refresh_guide()
        return jsonify({
            "success": True,
            "deleted_id": channel_id
        }), 200

    @api.route("/api/channels/<int:channel_id>",
               methods=["PATCH"])
    def update_channel(channel_id):
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "error": "Invalid JSON data."
            }), 400

        if "enabled" not in data:
            return jsonify({
                "error": "Enabled status is required."
            }), 400

        if not isinstance(data["enabled"], bool):
            return jsonify({
                "error": "Enabled must be a Boolean."
            }), 400

        try:
            with manager.lock:
                channel = manager.set_channel_enabled(
                    channel_id,
                    data["enabled"]
                )
                result = channel.to_dict()

        except ValueError:
            return jsonify({
                "error": "Channel not found."
            }), 404

        except (OSError, sqlite3.Error):
            return jsonify({
                "error": "Could not save channel changes."
            }), 500

        refresh_guide()
        return jsonify(result), 200 

    return api
