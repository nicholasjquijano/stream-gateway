def format_channel(channel, base_url):
    return (
        f'#EXTINF:-1 tvg-id="{channel.channel_id}" '
        f'tvg-name="{channel.name}" '
        f'group-title="{channel.category}",'
        f'{channel.name}\n'
        f'{base_url}/live/{channel.channel_id}'
    )


def generate_playlist(manager, base_url):
    enabled_channels = manager.get_enabled_channels()

    entries = [
        format_channel(channel, base_url)
        for channel in enabled_channels
    ]

    return "\n".join(["#EXTM3U"] + entries) + "\n"
