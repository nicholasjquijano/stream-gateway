class Channel:
    def __init__(self, channel_id, name, url,
                 platform, category="Other", enabled=True):

        self.channel_id = channel_id
        self.name = name
        self.url = url
        self.platform = platform
        self.category = category
        self.enabled = enabled

    def enable(self):
        self.enabled = True

    def disable(self):
        self.enabled = False

    def to_dict(self):
        return {
            "id": self.channel_id,
            "name": self.name,
            "url": self.url,
            "platform": self.platform,
            "category": self.category,
            "enabled": self.enabled
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            channel_id=data["id"],
            name=data["name"],
            url=data["url"],
            platform=data["platform"],
            category=data.get("category", "Other"),
            enabled=data.get("enabled", True)
        )

    def __repr__(self):
        return f"Channel({self.channel_id}, {self.name})"
