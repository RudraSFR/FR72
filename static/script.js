let timelineChartInstance = null;
let filesChartInstance = null;

function startClock() {
  const el = document.getElementById("liveClock");
  if (!el) return;
  const tick = () => {
    const now = new Date();
    el.textContent = now.toLocaleTimeString();
  };
  tick();
  setInterval(tick, 1000);
}

function initDashboardCharts(initialData) {
  const tCanvas = document.getElementById("alertTimelineChart");
  const fCanvas = document.getElementById("filesByTypeChart");
  if (!tCanvas || !fCanvas || typeof Chart === "undefined") return;

  const data = initialData || {
    timeline_labels: [],
    timeline_counts: [],
    ext_labels: [".txt"],
    ext_counts: [0],
  };

  const ctxLine = tCanvas.getContext("2d");
  const grad = ctxLine.createLinearGradient(0, 0, 0, 240);
  grad.addColorStop(0, "rgba(230, 57, 70, 0.45)");
  grad.addColorStop(1, "rgba(230, 57, 70, 0.0)");

  timelineChartInstance = new Chart(ctxLine, {
    type: "line",
    data: {
      labels: data.timeline_labels,
      datasets: [
        {
          label: "Alerts",
          data: data.timeline_counts,
          borderColor: "#e63946",
          backgroundColor: grad,
          fill: true,
          tension: 0.35,
          pointRadius: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { ticks: { color: "#8899aa" }, grid: { color: "#2a3a4a" } },
        y: { beginAtZero: true, ticks: { color: "#8899aa", precision: 0 }, grid: { color: "#2a3a4a" } },
      },
      plugins: {
        legend: { labels: { color: "#e0e0e0" } },
      },
    },
  });

  const ctxPie = fCanvas.getContext("2d");
  const palette = ["#e63946", "#00b4d8", "#ff9800", "#06d6a0", "#9b5de5", "#f15bb5"];
  filesChartInstance = new Chart(ctxPie, {
    type: "doughnut",
    data: {
      labels: data.ext_labels,
      datasets: [
        {
          data: data.ext_counts,
          backgroundColor: ["#152030", "#1a2733", "#0a1018", "#203040", "#162432", "#1c2c3c"],
          borderColor: data.ext_labels.map((_, idx) => palette[idx % palette.length]),
          borderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "right", labels: { color: "#e0e0e0" } },
      },
    },
  });
}

function updateCharts(chartsData) {
  if (!chartsData) return;
  if (timelineChartInstance) {
    timelineChartInstance.data.labels = chartsData.timeline_labels || [];
    timelineChartInstance.data.datasets[0].data = chartsData.timeline_counts || [];
    timelineChartInstance.update();
  }
  if (filesChartInstance) {
    filesChartInstance.data.labels = chartsData.ext_labels || [];
    filesChartInstance.data.datasets[0].data = chartsData.ext_counts || [];
    filesChartInstance.data.datasets[0].backgroundColor = (chartsData.ext_labels || []).map((_, idx) =>
      ["#152030", "#1a2733", "#0a1018", "#203040", "#162432", "#1c2c3c"][idx % 6]
    );
    filesChartInstance.data.datasets[0].borderColor = (chartsData.ext_labels || []).map((_, idx) =>
      ["#e63946", "#00b4d8", "#ff9800", "#06d6a0", "#9b5de5", "#f15bb5"][idx % 6]
    );
    filesChartInstance.update();
  }
}

async function refreshOverview() {
  if (document.body.dataset.page !== "dashboard") return;
  try {
    const res = await fetch("/api/overview");
    if (!res.ok) return;
    const data = await res.json();
    if (!data.ok) return;

    const s = data.stats || {};
    if (document.getElementById("statTotalAlerts")) document.getElementById("statTotalAlerts").textContent = s.total_alerts ?? 0;
    if (document.getElementById("statCritical")) document.getElementById("statCritical").textContent = s.critical_count ?? 0;
    if (document.getElementById("statWarnings")) document.getElementById("statWarnings").textContent = s.warning_count ?? 0;
    if (document.getElementById("statProtected")) document.getElementById("statProtected").textContent = s.protected_files ?? 0;

    const m = data.monitoring || {};
    if (document.getElementById("topStatusText")) document.getElementById("topStatusText").textContent = m.badge || "MONITORING ACTIVE";
    const badge = document.getElementById("topStatusBadge");
    if (badge) {
      badge.classList.toggle("status-active", Boolean(m.active));
      badge.classList.toggle("status-paused", !Boolean(m.active));
    }
    if (document.getElementById("sysWatchedFolder")) document.getElementById("sysWatchedFolder").textContent = m.watched_folder || "";
    if (document.getElementById("sysLastAlert")) document.getElementById("sysLastAlert").textContent = m.last_alert || "None";
    if (document.getElementById("sysLastBackup")) document.getElementById("sysLastBackup").textContent = m.last_backup || "Never";
    if (document.getElementById("sysTotalBackups")) document.getElementById("sysTotalBackups").textContent = m.total_backups ?? 0;
    if (document.getElementById("sysDiskUsed")) document.getElementById("sysDiskUsed").textContent = m.disk_used || "0 B";

    const tbody = document.getElementById("recentAlertsBody");
    if (tbody && Array.isArray(data.recent_events)) {
      if (data.recent_events.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="empty-row">No events recorded yet.</td></tr>';
      } else {
        tbody.innerHTML = data.recent_events
          .map((ev) => {
            const sev = (ev.severity || "INFO").toUpperCase();
            const cls = sev === "CRITICAL" ? "badge-critical" : sev === "WARNING" ? "badge-warning" : "badge-info";
            return `<tr>
              <td>${ev.timestamp || ""}</td>
              <td class="mono">${ev.file_path || ""}</td>
              <td>${ev.action || ""}</td>
              <td><span class="badge ${cls}">${sev}</span></td>
              <td>${ev.details || ""}</td>
            </tr>`;
          })
          .join("");
      }
    }

    updateCharts(data.charts);
  } catch (err) {
    // Silent poll fallback
  }
}

async function handleSimulateAttack() {
  const btn = document.getElementById("btnSimulateAttack");
  const banner = document.getElementById("actionBanner");
  if (btn) {
    btn.disabled = true;
    btn.textContent = "Simulating...";
  }
  if (banner) banner.textContent = "";

  try {
    const res = await fetch("/api/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ file_count: 20, delay_seconds: 0.3 }),
    });
    const data = await res.json();
    if (banner) banner.textContent = data.message || "Simulation Complete - Check Alerts";
    await refreshOverview();
  } catch (err) {
    if (banner) banner.textContent = "Simulation error occurred.";
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Simulate Ransomware Attack";
    }
  }
}

async function handleBackupNow() {
  const banner = document.getElementById("actionBanner") || document.getElementById("recoveryMessage");
  try {
    const res = await fetch("/api/backup", { method: "POST" });
    const data = await res.json();
    if (banner) banner.textContent = `Backup created (${data.created_count || 0} file(s)) with SHA-256 verification.`;
    await refreshOverview();
  } catch (err) {
    if (banner) banner.textContent = "Backup failed.";
  }
}

async function handleRestoreOne(backupId) {
  const msg = document.getElementById("recoveryMessage");
  const res = await fetch(`/api/restore/${backupId}`, { method: "POST" });
  const data = await res.json();
  if (msg) {
    msg.textContent = `Backup #${backupId}: ${data.badge || ""} ${data.status || ""}`;
  }
  const st = document.getElementById(`backupStatus-${backupId}`);
  if (st && data.status) st.textContent = `${data.badge || ""} ${data.status}`;
}

async function handleRestoreLatest() {
  const banner = document.getElementById("actionBanner") || document.getElementById("recoveryMessage");
  const res = await fetch("/api/restore/latest", { method: "POST" });
  const data = await res.json();
  if (banner) {
    banner.textContent = `Restored ${data.restored_count || 0} file(s) (${data.verified_count || 0} SHA-256 verified).`;
  }
  await refreshOverview();
}

async function handleVerifyBackups() {
  const msg = document.getElementById("recoveryMessage");
  const res = await fetch("/api/backups/verify", { method: "POST" });
  const data = await res.json();
  const list = data.results || [];
  const okCount = list.filter((x) => x.verified).length;
  if (msg) msg.textContent = `Integrity check complete: ${okCount}/${list.length} backups verified.`;
  for (const item of list) {
    const cell = document.getElementById(`backupStatus-${item.id}`);
    if (cell) cell.textContent = `${item.badge} (${item.status})`;
  }
}

async function handleClearLogs() {
  if (!confirm("Are you sure you want to clear all event logs?")) return;
  await fetch("/api/events/clear", { method: "POST" });
  window.location.reload();
}

function appendChatBubble(role, text) {
  const stream = document.getElementById("chatMessages");
  if (!stream) return;
  const wrap = document.createElement("div");
  wrap.className = `msg ${role === "user" ? "msg-user" : "msg-assistant"}`;
  const bubble = document.createElement("div");
  bubble.className = "msg-bubble";
  bubble.textContent = text;
  wrap.appendChild(bubble);
  stream.appendChild(wrap);
  stream.scrollTop = stream.scrollHeight;
}

async function sendAssistantMessage(text) {
  const clean = (text || "").trim();
  if (!clean) return;
  appendChatBubble("user", clean);
  const res = await fetch("/assistant", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: clean }),
  });
  const data = await res.json();
  appendChatBubble("assistant", data.reply || data.response || "");
}

function handleAssistantSubmit(e) {
  e.preventDefault();
  const input = document.getElementById("assistantInput");
  if (!input) return;
  const val = input.value;
  input.value = "";
  sendAssistantMessage(val);
}

function sendSuggestion(text) {
  sendAssistantMessage(text);
}

function browseWatchedFolder() {
  const input = document.getElementById("watchedFolderInput");
  if (!input) return;
  const current = input.value || "C:\\FR72_Test";
  const nextPath = prompt("Enter Watched Folder Path:", current);
  if (nextPath && nextPath.trim()) {
    input.value = nextPath.trim();
  }
}

async function handleSaveSettings(e) {
  e.preventDefault();
  const banner = document.getElementById("settingsBanner");
  const payload = {
    watched_folder: document.getElementById("watchedFolderInput")?.value || "C:\\FR72_Test",
    monitoring_enabled: Boolean(document.getElementById("monitoringToggle")?.checked),
    auto_backup_enabled: Boolean(document.getElementById("autoBackupToggle")?.checked),
    alert_threshold: Number(document.getElementById("thresholdSlider")?.value || 5),
    window_seconds: Number(document.getElementById("windowSlider")?.value || 10),
  };
  const res = await fetch("/api/settings", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (banner) banner.textContent = data.ok ? "Settings saved to fr72.db." : "Failed to save settings.";
}

async function handleTestConnection() {
  const banner = document.getElementById("settingsBanner");
  const res = await fetch("/api/settings/test");
  const data = await res.json();
  if (banner) {
    banner.textContent = data.message || (data.monitoring_active ? "Monitoring is active." : "Monitoring is paused.");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  startClock();
  if (document.body.dataset.page === "dashboard") {
    initDashboardCharts(window.FR72_INITIAL_CHARTS);
    setInterval(refreshOverview, 3000);
  }
});
