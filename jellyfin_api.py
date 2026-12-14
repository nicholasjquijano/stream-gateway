import os
import logging
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
import threading
import time
import json

logger = logging.getLogger(__name__)
refresh_event = threading.Event()
worker_lock = threading.Lock()
worker_thread = None
cached_task_id = None

def _get_task_id():
    global cached_task_id

    if cached_task_id is not None:
        return cached_task_id

    base_url = os.getenv("JELLYFIN_BASE_URL")
    api_key = os.getenv("JELLYFIN_API_KEY")

    if not base_url or not api_key:
        return None

    request = Request(
        f"{base_url}/ScheduledTasks",
        headers={
            "Authorization": f'MediaBrowser Token="{api_key}"'
        },
        method="GET"
    )

    try:
        with urlopen(request, timeout=5) as response:
            tasks = json.load(response)

        for task in tasks:
            if task.get("Key") == "RefreshGuide":
                cached_task_id = task["Id"]
                logger.info("Jellyfin task ID discovered.")
                return cached_task_id

        logger.warning("Refresh Guide task not found.")
        return None

    except (URLError, TimeoutError, ValueError, KeyError) as error:
        logger.warning("Task discovery failed: %s", error)
        return None

def _invalidate_task_id():
    global cached_task_id
    cached_task_id = None
    logger.warning("Jellyfin task ID cache cleared.")

def _send_refresh_request():
    base_url = os.getenv("JELLYFIN_BASE_URL")
    api_key = os.getenv("JELLYFIN_API_KEY")
    task_id = _get_task_id()

    if not base_url or not api_key or not task_id:
        logger.warning("Jellyfin credentials or task ID missing.")
        return False

    url = f"{base_url}/ScheduledTasks/Running/{task_id}"

    request = Request(
        url,
        headers={
            "Authorization": f'MediaBrowser Token="{api_key}"'
        },
        method="POST"
    )

    try:
        with urlopen(request, timeout=5) as response:
            logger.info("Jellyfin refresh requested.")
            return response.status == 204

    except HTTPError as error:
        if error.code == 404:
            _invalidate_task_id()
        logger.warning("Jellyfin HTTP error: %s", error.code)
        return False

    except (URLError, TimeoutError) as error:
        logger.warning("Jellyfin refresh failed: %s", error)
        return False

def _get_task_state():
    base_url = os.getenv("JELLYFIN_BASE_URL")
    api_key = os.getenv("JELLYFIN_API_KEY")
    task_id = _get_task_id()

    if not base_url or not api_key or not task_id:
        return None

    url = f"{base_url}/ScheduledTasks/{task_id}"

    request = Request(
        url,
        headers={
            "Authorization": f'MediaBrowser Token="{api_key}"'
        },
        method="GET"
    )

    try:
        with urlopen(request, timeout=5) as response:
            task = json.load(response)
            return task["State"]

    except HTTPError as error:
        if error.code == 404:
            _invalidate_task_id()
        logger.warning("Jellyfin HTTP error: %s", error.code)
        return None

    except (URLError, TimeoutError, ValueError, KeyError) as error:
        logger.warning("Jellyfin task check failed: %s", error)
        return None

def _refresh_worker():
    logger.info("Jellyfin background worker started.")

    while True:
        refresh_event.wait()

        logger.info("Processing pending refresh.")
        time.sleep(2)

        state = _get_task_state()

        if state != "Idle":
            logger.info(
                "Jellyfin task state: %s. Retrying in 5 seconds.",
                state
            )
            time.sleep(5)
            continue

        refresh_event.clear()

        if not _send_refresh_request():
            refresh_event.set()
            logger.warning("Refresh failed. Retrying in 30 seconds.")
            time.sleep(30)
        else:
            time.sleep(2)

def refresh_guide():
    global worker_thread

    with worker_lock:
        if worker_thread is None or not worker_thread.is_alive():
            worker_thread = threading.Thread(
                target=_refresh_worker,
                name="jellyfin-refresh",
                daemon=True
            )

            worker_thread.start()

    refresh_event.set()
    logger.info("Jellyfin refresh queued.")
