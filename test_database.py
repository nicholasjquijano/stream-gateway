import tempfile
from pathlib import Path
import database
from channel import Channel
from sqlite_channel_manager import ChannelManager


with tempfile.TemporaryDirectory() as directory:
    database.DATABASE_FILE = Path(directory) / "test.db"

    manager = ChannelManager()

    # Test CREATE
    channel = Channel(
        channel_id=1,
        name="Test Channel",
        url="https://www.twitch.tv/testchannel",
        platform="twitch",
        category="Gaming"
    )

    manager.add_channel(channel)
    assert len(manager.channels) == 1
    print("CREATE: Passed")

    # Test READ
    result = manager.get_channel(1)
    assert result.name == "Test Channel"
    assert result.enabled is True
    print("READ: Passed")

    # Test UPDATE
    manager.set_channel_enabled(1, False)
    assert manager.get_channel(1).enabled is False
    assert len(manager.get_enabled_channels()) == 0

    manager.set_channel_enabled(1, True)
    assert manager.get_channel(1).enabled is True
    print("UPDATE: Passed")

    # Test duplicate ID
    try:
        manager.add_channel(channel)
    except ValueError:
        print("Duplicate protection: Passed")
    else:
        raise AssertionError("Duplicate ID accepted")

    # Test persistence
    manager = ChannelManager()
    assert manager.get_channel(1) is not None
    print("Persistence: Passed")

    # Test DELETE
    manager.remove_channel(1)
    assert manager.get_channel(1) is None
    assert len(manager.channels) == 0
    print("DELETE: Passed")

print("All database tests passed.")
