let channels = [];
let liveStatuses = {};
let statusLoading = false;
let adminToken = "";
let notificationTimer;

async function apiRequest(url, method = "GET", data = null) {
    const headers = {
        "Accept": "application/json"
    };

    if (adminToken) {
        headers["X-Admin-Token"] = adminToken;
    }

    const options = {
        method: method,
        headers: headers
    };

    if (data !== null) {
        headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(data);
    }

    const response = await fetch(url, options);
    const result = await response.json();

    if (!response.ok) {
        throw new Error(
            result.error || `HTTP Error ${response.status}`
        );
    }

    return result;
}

function showNotification(message, type = "success") {
    const notification =
        document.getElementById("notification");

    notification.textContent = message;
    notification.className = type;
    notification.hidden = false;

    clearTimeout(notificationTimer);

    notificationTimer = setTimeout(() => {
        notification.hidden = true;
    }, 4000);
}

function toggleAdmin() {
    const button =
        document.getElementById("auth-button");

    if (adminToken) {
        adminToken = "";
        button.textContent = "Unlock Admin";

        showNotification("Administrator locked.");
        return;
    }

    const token = prompt("Enter your administrator token:");

    if (!token || !token.trim()) {
        return;
    }

    adminToken = token.trim();
    button.textContent = "Lock Admin";

    showNotification(
        "Token entered. Verified on modification requests."
    );
}

document.getElementById("auth-button")
    .addEventListener("click", toggleAdmin);


function updateStatistics() {
    const total = channels.length;

    const enabled = channels.filter(
        channel => channel.enabled
    ).length;

    const disabled = total - enabled;

    document.getElementById("total-count")
        .textContent = total;

    document.getElementById("enabled-count")
        .textContent = enabled;

    document.getElementById("disabled-count")
        .textContent = disabled;
}

function updateCategories() {
    const select =
        document.getElementById("category-filter");

    const previousCategory = select.value;

    const categories = [...new Set(
        channels.map(channel => channel.category)
    )].sort();

    select.replaceChildren();

    const defaultOption =
        document.createElement("option");

    defaultOption.value = "";
    defaultOption.textContent = "All Categories";

    select.appendChild(defaultOption);

    for (const category of categories) {
        const option =
            document.createElement("option");

        option.value = category;
        option.textContent = category;

        select.appendChild(option);
    }

    if (categories.includes(previousCategory)) {
        select.value = previousCategory;
    }
}

function createCell(value, className = "") {
    const cell = document.createElement("td");

    cell.textContent = value;
    cell.className = className;

    return cell;
}

function renderChannels() {
    const table =
        document.getElementById("channel-list");

    const query =
        document.getElementById("search-input")
            .value.toLowerCase().trim();

    const category =
        document.getElementById("category-filter").value;

    const filteredChannels = channels.filter(channel =>
        channel.name.toLowerCase().includes(query) &&
        (!category || channel.category === category)
    );

    table.replaceChildren();

    if (filteredChannels.length === 0) {
        const row = document.createElement("tr");
        const cell = createCell("No channels found.");

        cell.colSpan = 6;

        row.appendChild(cell);
        table.appendChild(row);

        return;
    }

    for (const channel of filteredChannels) {
        const row = document.createElement("tr");

        row.appendChild(
            createCell(channel.name, "channel-name")
        );

        row.appendChild(
            createCell(channel.platform)
        );

        row.appendChild(
            createCell(channel.category)
        );

        row.appendChild(
            createCell(
                channel.enabled ? "Enabled" : "Disabled",
                channel.enabled
                    ? "status-enabled"
                    : "status-disabled"
            )
        );

        row.appendChild(
            createStatusCell(channel)
        );

        row.appendChild(
            createActions(channel)
        );

        table.appendChild(row);
    }
}

document.getElementById("search-input")
    .addEventListener("input", renderChannels);

document.getElementById("category-filter")
    .addEventListener("change", renderChannels);

document.getElementById("refresh-button")
    .addEventListener("click", loadChannels);

async function loadChannels() {
    try {
        channels = await apiRequest("/api/channels");

        updateStatistics();
        updateCategories();
        renderChannels();

        loadStatuses();

    } catch (error) {
        showNotification(error.message, "error");
    }
}

function requireAdmin() {
    return true;
}

async function addChannel(event) {
    event.preventDefault();

    if (!requireAdmin()) {
        return;
    }

    const form = event.currentTarget;
    const button = form.querySelector("button");

    const data = {
        name: document.getElementById("channel-name")
            .value.trim(),

        url: document.getElementById("channel-url")
            .value.trim(),

        category: document.getElementById("channel-category")
            .value.trim() || "Other"
    };

    button.disabled = true;

    try {
        const channel = await apiRequest(
            "/api/channels",
            "POST",
            data
        );

        form.reset();

        showNotification(
            `${channel.name} added successfully.`
        );

        await loadChannels();

    } catch (error) {
        showNotification(error.message, "error");

    } finally {
        button.disabled = false;
    }
}

async function toggleChannel(channel, button) {
    if (!requireAdmin()) {
        return;
    }

    button.disabled = true;

    try {
        const updated = await apiRequest(
            `/api/channels/${channel.id}`,
            "PATCH",
            {
                enabled: !channel.enabled
            }
        );

        const status = updated.enabled
            ? "enabled"
            : "disabled";

        showNotification(
            `${updated.name} ${status}.`
        );

        await loadChannels();

    } catch (error) {
        showNotification(error.message, "error");

    } finally {
        button.disabled = false;
    }
}

async function deleteChannel(channel, button) {
    if (!requireAdmin()) {
        return;
    }

    const confirmed = confirm(
        `Permanently delete ${channel.name}?`
    );

    if (!confirmed) {
        return;
    }

    button.disabled = true;

    try {
        await apiRequest(
            `/api/channels/${channel.id}`,
            "DELETE"
        );

        showNotification(
            `${channel.name} deleted successfully.`
        );

        await loadChannels();

    } catch (error) {
        showNotification(error.message, "error");

    } finally {
        button.disabled = false;
    }
}

function createButton(label, className, handler) {
    const button = document.createElement("button");

    button.type = "button";
    button.textContent = label;
    button.className = className;

    button.addEventListener("click", handler);

    return button;
}

function createActions(channel) {
    const cell = document.createElement("td");

    const actions = document.createElement("div");
    actions.className = "actions";

    const watch = document.createElement("a");

    watch.textContent = "Twitch";
    watch.className = "watch-button";
    watch.href = channel.url;
    watch.target = "_blank";
    watch.rel = "noopener noreferrer";

    const toggle = createButton(
        channel.enabled ? "Disable" : "Enable",
        "toggle-button",
        () => toggleChannel(channel, toggle)
    );

    const remove = createButton(
        "Delete",
        "delete-button",
        () => deleteChannel(channel, remove)
    );

    actions.appendChild(watch);
    actions.appendChild(toggle);
    actions.appendChild(remove);

    cell.appendChild(actions);

    return cell;
}


document.getElementById("add-channel-form")
    .addEventListener("submit", addChannel);

async function copyPlaylist() {
    const input =
        document.getElementById("playlist-url");

    try {
        await navigator.clipboard.writeText(input.value);

        showNotification("Playlist URL copied.");

    } catch (error) {
        input.focus();
        input.select();
        input.setSelectionRange(0, input.value.length);

        const copied = document.execCommand("copy");

        if (copied) {
            showNotification("Playlist URL copied.");
        } else {
            showNotification(
                "Press Ctrl+C to copy the selected URL."
            );
        }
    }
}

document.getElementById("copy-playlist")
    .addEventListener("click", copyPlaylist);


async function loadStatuses() {
    if (statusLoading) {
        return;
    }

    statusLoading = true;

    try {
        liveStatuses = await apiRequest("/api/status");
        renderChannels();

    } catch (error) {
        liveStatuses = {};
        renderChannels();

        console.error("Status check failed:", error);

    } finally {
        statusLoading = false;
    }
}

function createStatusCell(channel) {
    const status = liveStatuses[channel.id] || "unknown";

    const labels = {
        live: "● Live",
        offline: "● Offline",
        unknown: "● Unknown"
    };

    return createCell(
        labels[status] || labels.unknown,
        `status-${status}`
    );
}


loadChannels();

setInterval(loadStatuses, 60000);
