const runButton = document.getElementById("runCheckButton");
const loadingText = document.getElementById("loadingText");
const emptyState = document.getElementById("emptyState");
const statusPanel = document.getElementById("statusPanel");
const statusDot = document.getElementById("statusDot");
const overallStatus = document.getElementById("overallStatus");
const lastUpdated = document.getElementById("lastUpdated");
const likelyCause = document.getElementById("likelyCause");
const cards = document.getElementById("cards");
const actionsList = document.getElementById("actionsList");
const detailsList = document.getElementById("detailsList");
const fixStatusText = document.getElementById("fixStatusText");
const fixHistoryList = document.getElementById("fixHistoryList");
const fixButtons = document.querySelectorAll("[data-fix]");

const checkLabels = {
    internet_connection: "Internet Connection",
    router_ping: "Router Ping",
    ping_latency: "Internet Ping",
    packet_loss: "Packet Loss",
    dns_health: "DNS Health",
    internet_speed: "Internet Speed",
};

const importantOrder = [
    "internet_connection",
    "internet_speed",
    "ping_latency",
    "packet_loss",
    "dns_health",
    "router_ping",
];

function titleFor(name) {
    return checkLabels[name] || name.replaceAll("_", " ");
}

function formatValue(check) {
    if (check.value === null || check.value === undefined) {
        return "n/a";
    }
    if (check.name === "internet_connection") {
        return check.value === 1 ? "Online" : "Offline";
    }
    if (check.name === "internet_speed" && check.details) {
        return `${check.details.download_mbps} down / ${check.details.upload_mbps} up`;
    }
    return `${check.value} ${check.unit || ""}`.trim();
}

function setStatusClass(element, status) {
    element.className = "";
    element.classList.add(status || "warning");
}

function renderDashboard(data) {
    if (!data.has_data) {
        emptyState.classList.remove("hidden");
        statusPanel.classList.add("hidden");
        cards.innerHTML = "";
        actionsList.innerHTML = "";
        detailsList.innerHTML = "";
        return;
    }

    emptyState.classList.add("hidden");
    statusPanel.classList.remove("hidden");

    const diagnosis = data.diagnosis || {};
    const status = diagnosis.overall_status || "unknown";
    overallStatus.textContent = status;
    statusDot.className = `status-dot ${status}`;
    likelyCause.textContent = diagnosis.likely_cause || "No diagnosis available yet.";
    lastUpdated.textContent = diagnosis.timestamp ? `Last updated: ${diagnosis.timestamp}` : "";

    actionsList.innerHTML = "";
    const actions = diagnosis.recommended_actions || [];
    if (actions.length === 0) {
        const li = document.createElement("li");
        li.textContent = "Run a health check to get recommended actions.";
        actionsList.appendChild(li);
    } else {
        actions.forEach((action) => {
            const li = document.createElement("li");
            li.textContent = action;
            actionsList.appendChild(li);
        });
    }

    const sortedChecks = [...data.checks].sort((a, b) => {
        return importantOrder.indexOf(a.name) - importantOrder.indexOf(b.name);
    });

    cards.innerHTML = "";
    sortedChecks.forEach((check) => {
        const card = document.createElement("article");
        card.className = "card";
        const extra = speedExtra(check);
        card.innerHTML = `
            <div class="card-header">
                <div>
                    <p class="card-title">${titleFor(check.name)}</p>
                    <p class="card-value">${formatValue(check)}</p>
                </div>
                <span class="status-pill ${check.status}">${check.status}</span>
            </div>
            <p class="muted">${check.message}</p>
            ${extra}
        `;
        cards.appendChild(card);
    });

    detailsList.innerHTML = "";
    sortedChecks.forEach((check) => {
        const row = document.createElement("div");
        row.className = "detail-row";
        row.innerHTML = `
            <strong>${titleFor(check.name)}</strong>
            <span class="muted"> ${check.timestamp || ""}</span>
            <pre>${JSON.stringify(check.details || {}, null, 2)}</pre>
        `;
        detailsList.appendChild(row);
    });

    renderFixHistory(data.fixes || []);
}

function speedExtra(check) {
    if (check.name !== "internet_speed" || !check.details) {
        return "";
    }
    const bottleneck = check.details.bottleneck || "unknown";
    const expectedDown = check.details.expected_download_mbps;
    const expectedUp = check.details.expected_upload_mbps;
    return `
        <p class="metric-note">
            Expected: ${expectedDown} down / ${expectedUp} up. Main bottleneck: ${bottleneck}.
        </p>
    `;
}

async function loadStatus() {
    const response = await fetch("/api/status");
    if (!response.ok) {
        throw new Error("Could not load dashboard status.");
    }
    renderDashboard(await response.json());
}

async function runCheck() {
    runButton.disabled = true;
    loadingText.textContent = "Running checks. Speed test may take a minute...";
    try {
        const response = await fetch("/api/run-check", { method: "POST" });
        if (!response.ok) {
            throw new Error("Health check failed.");
        }
        renderDashboard(await response.json());
    } catch (error) {
        loadingText.textContent = error.message;
    } finally {
        runButton.disabled = false;
        if (loadingText.textContent !== "Health check failed.") {
            loadingText.textContent = "";
        }
    }
}

async function runFix(fixName) {
    setFixButtonsDisabled(true);
    fixStatusText.textContent = "Running fix tool...";
    try {
        const response = await fetch(`/api/fix/${fixName}`, { method: "POST" });
        if (!response.ok) {
            throw new Error("Fix tool failed.");
        }
        const payload = await response.json();
        renderDashboard(payload.dashboard);
        fixStatusText.textContent = payload.attempt.message;
    } catch (error) {
        fixStatusText.textContent = error.message;
    } finally {
        setFixButtonsDisabled(false);
    }
}

function setFixButtonsDisabled(disabled) {
    fixButtons.forEach((button) => {
        button.disabled = disabled;
    });
}

function renderFixHistory(fixes) {
    fixHistoryList.innerHTML = "";
    if (fixes.length === 0) {
        const empty = document.createElement("p");
        empty.className = "muted";
        empty.textContent = "No fix tools have been run yet.";
        fixHistoryList.appendChild(empty);
        return;
    }

    fixes.forEach((fix) => {
        const row = document.createElement("div");
        row.className = "fix-row";
        row.innerHTML = `
            <div>
                <strong>${titleFor(fix.name)}</strong>
                <p class="muted">${fix.message}</p>
                ${formatFixDetails(fix)}
            </div>
            <span class="status-pill ${fix.status === "success" ? "healthy" : "bad"}">${fix.status}</span>
        `;
        fixHistoryList.appendChild(row);
    });
}

function formatFixDetails(fix) {
    if (fix.name === "detect_gateway") {
        const details = fix.details || {};
        return `<p class="metric-note">Detected: ${details.detected_gateway || "n/a"}. Configured: ${details.configured_router_ip || "n/a"}.</p>`;
    }
    if (fix.name === "show_network_processes") {
        const processes = (fix.details && fix.details.processes) || [];
        if (processes.length === 0) {
            return `<p class="metric-note">No established network process summary was returned.</p>`;
        }
        const text = processes
            .map((process) => `${process.process_name || "PID " + process.process_id}: ${process.connection_count} connections`)
            .join(", ");
        return `<p class="metric-note">${text}</p>`;
    }
    return "";
}

runButton.addEventListener("click", runCheck);
fixButtons.forEach((button) => {
    button.addEventListener("click", () => runFix(button.dataset.fix));
});
loadStatus().catch((error) => {
    loadingText.textContent = error.message;
});
