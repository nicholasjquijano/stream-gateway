from flask import Flask, Response, render_template, request, jsonify
import subprocess
import json
from pathlib import Path
from platforms import detect_platform
from channel import Channel
from sqlite_channel_manager import ChannelManager
from playlist import generate_playlist
from auth import require_token
from channel_api import create_channel_api
import logging
from monitor import LiveMonitor

app = Flask(__name__)

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(name)s | %(message)s"
)

CONFIG_FILE = Path("/opt/stream-gateway/config.json")
DEFAULT_STREAM_URL = "https://www.twitch.tv/khanada_"

def load_stream_url():
    try:
        with CONFIG_FILE.open("r") as file:
            return json.load(file)["stream_url"]
    except (FileNotFoundError, KeyError, ValueError, OSError):
        return DEFAULT_STREAM_URL

STREAM_URL = load_stream_url()
STREAMLINK = "/opt/stream-gateway/venv/bin/streamlink"
BASE_URL = "http://10.0.0.237:8080"

manager = ChannelManager()
monitor = LiveMonitor(cache_duration=60)

app.register_blueprint(create_channel_api(manager))

@app.route("/")
def home():
    return render_template("dashboard.html")

@app.route("/channels.m3u")
def channels():
    return Response(
        open("/opt/stream-gateway/channels.m3u").read(),
        content_type="audio/x-mpegurl"
    )

@app.route("/dynamic.m3u")
def dynamic_channels():
    with manager.lock:
        playlist = generate_playlist(manager, BASE_URL)

    return Response(
        playlist,
        content_type="audio/x-mpegurl"
    )

@app.route("/api/stream", methods=["POST"])
@require_token
def change_stream():
    global STREAM_URL

    data = request.get_json(silent=True) or {}
    new_url = data.get("url", "").strip()

    platform = detect_platform(new_url)

    if platform is None:
        return jsonify({
            "success": False,
            "error": "Unsupported URL. Use Twitch, YouTube, or Kick."
        }), 400

    if platform != "twitch":
        return jsonify({
            "success": False,
            "error": f"{platform.title()} detected. Playback support is not enabled yet."
        }), 400

    STREAM_URL = new_url

    try:
        with CONFIG_FILE.open("w") as file:
            json.dump({"stream_url": STREAM_URL}, file)
    except OSError:
        return jsonify({
            "success": False,
            "error": "Could not save the stream configuration."
        }), 500

    return jsonify({
        "success": True,
        "url": STREAM_URL
    })

def stream_channel(stream_url):
    streamlink = subprocess.Popen(
        [STREAMLINK, "--stdout", stream_url, "best"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL
    )

    ffmpeg = subprocess.Popen(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel", "error",
            "-i", "pipe:0",
            "-map", "0:v:0",
            "-map", "0:a:0?",
            "-c", "copy",
            "-f", "mpegts",
            "pipe:1"
        ],
        stdin=streamlink.stdout,
        stdout=subprocess.PIPE,
        stderr=None
    )

    streamlink.stdout.close()

    def generate():
        try:
            while True:
                data = ffmpeg.stdout.read(64 * 1024)
                if not data:
                    break
                yield data
        finally:
            ffmpeg.terminate()
            streamlink.terminate()
            ffmpeg.stdout.close()
            ffmpeg.wait()
            streamlink.wait()

    return Response(generate(), content_type="video/mp2t")

@app.route("/live")
def live():
    return stream_channel(STREAM_URL)


@app.route("/live/<int:channel_id>")
def live_channel(channel_id):
    with manager.lock:
        channel = manager.get_channel(channel_id)

        if channel is None:
            return jsonify({
                "error": "Channel not found."
            }), 404

        if not channel.enabled:
            return jsonify({
                "error": "Channel is disabled."
            }), 403

        stream_url = channel.url

    return stream_channel(stream_url)

@app.route("/api/status")
def channel_status():
    with manager.lock:
        channels = list(manager.channels)

    return jsonify(
        monitor.get_all_statuses(channels)
    )

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, threaded=True)
