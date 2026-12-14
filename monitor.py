import subprocess
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from time import monotonic

STREAMLINK = "/opt/stream-gateway/venv/bin/streamlink"


def check_live_status(channel):
    try:
        result = subprocess.run(
            [
                STREAMLINK,
                "--stream-url",
                channel.url,
                "best"
            ],
            capture_output=True,
            text=True,
            timeout=15
        )

        if result.returncode == 0 and result.stdout.strip():
            return "live"

        output = (
            result.stdout + result.stderr
        ).lower()

        if "no playable streams found" in output:
            return "offline"

        return "unknown"

    except (subprocess.TimeoutExpired, OSError):
        return "unknown"

class LiveMonitor:
    def __init__(self, cache_duration=60):
        self.cache_duration = cache_duration
        self.cache = {}
        self.lock = Lock()

    def get_status(self, channel):
        key = (channel.channel_id, channel.url)

        with self.lock:
            cached = self.cache.get(key)

            if cached is not None:
                status, timestamp = cached

                if monotonic() - timestamp < self.cache_duration:
                    return status

        status = check_live_status(channel)

        with self.lock:
            self.cache[key] = (status, monotonic())

        return status

    def get_all_statuses(self, channels):
        with ThreadPoolExecutor(max_workers=4) as executor:
            statuses = list(
                executor.map(self.get_status, channels)
            )

        return {
            channel.channel_id: status
            for channel, status in zip(channels, statuses)
        }
