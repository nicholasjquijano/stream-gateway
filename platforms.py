from urllib.parse import urlparse
import ipaddress

SUPPORTED_DOMAINS = {
    "twitch.tv": "twitch",
    "youtube.com": "youtube",
    "youtu.be": "youtube",
    "kick.com": "kick",
}

def detect_platform(url):
    try:
        parsed = urlparse(url.strip())

        if parsed.scheme != "https":
            return None

        if parsed.username or parsed.password:
            return None

        hostname = (parsed.hostname or "").lower().rstrip(".")

        if not hostname:
            return None

        try:
            ipaddress.ip_address(hostname)
            return None
        except ValueError:
            pass

        for domain, platform in SUPPORTED_DOMAINS.items():
            if hostname == domain or hostname.endswith("." + domain):
                return platform

        return None

    except ValueError:
        return None
