const elements = {
  runtimeState: document.getElementById("runtime-state"),
  actionMessage: document.getElementById("action-message"),
  faceStatus: document.getElementById("face-status"),
  focusStatus: document.getElementById("focus-status"),
  postureStatus: document.getElementById("posture-status"),
  breakStatus: document.getElementById("break-status"),
  distractionScore: document.getElementById("distraction-score"),
  headOffsetScore: document.getElementById("head-offset-score"),
  torsoLeanScore: document.getElementById("torso-lean-score"),
  shoulderSlopeScore: document.getElementById("shoulder-slope-score"),
  postureReason: document.getElementById("posture-reason"),
  startedAt: document.getElementById("started-at"),
  lastError: document.getElementById("last-error"),
  alertsList: document.getElementById("alerts-list"),
  streamImage: document.getElementById("stream-image"),
  streamPlaceholder: document.getElementById("stream-placeholder"),
  startButton: document.getElementById("start-button"),
  stopButton: document.getElementById("stop-button"),
  cameraIndex: document.getElementById("camera-index"),
};

function setMessage(message, tone = "neutral") {
  elements.actionMessage.textContent = message;
  elements.actionMessage.className = "message-box";

  if (tone === "success") {
    elements.actionMessage.classList.add("status-good");
  } else if (tone === "warning") {
    elements.actionMessage.classList.add("status-warn");
  } else if (tone === "danger") {
    elements.actionMessage.classList.add("status-danger");
  }
}

function renderAlerts(alerts) {
  elements.alertsList.innerHTML = "";

  if (!alerts || alerts.length === 0) {
    const empty = document.createElement("span");
    empty.className = "alert-chip muted";
    empty.textContent = "No alerts yet";
    elements.alertsList.appendChild(empty);
    return;
  }

  alerts.forEach((alertText) => {
    const chip = document.createElement("span");
    chip.className = "alert-chip";
    chip.textContent = alertText;
    elements.alertsList.appendChild(chip);
  });
}

function setStreamActive(isRunning) {
  if (isRunning) {
    elements.streamImage.src = `/monitor/stream?t=${Date.now()}`;
    elements.streamImage.style.display = "block";
    elements.streamPlaceholder.style.display = "none";
  } else {
    elements.streamImage.removeAttribute("src");
    elements.streamImage.style.display = "none";
    elements.streamPlaceholder.style.display = "grid";
  }
}

function formatDate(value) {
  if (!value) {
    return "Not started";
  }

  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }

  return parsed.toLocaleString();
}

function updateState(status) {
  const analysis = status.last_analysis || {};
  const isRunning = Boolean(status.is_running);

  elements.runtimeState.textContent = isRunning ? "Running" : "Idle";
  elements.startButton.disabled = isRunning;
  elements.stopButton.disabled = !isRunning;
  elements.startedAt.textContent = formatDate(status.started_at);
  elements.lastError.textContent = status.last_error || "None";

  elements.faceStatus.textContent =
    analysis.face_present === undefined ? "Unknown" : analysis.face_present ? "Detected" : "Missing";
  elements.focusStatus.textContent =
    analysis.looking_away === undefined ? "Unknown" : analysis.looking_away ? "Distracted" : "Focused";
  elements.postureStatus.textContent =
    analysis.posture_ok === undefined ? "Unknown" : analysis.posture_ok ? "Aligned" : "Needs correction";
  elements.breakStatus.textContent =
    analysis.break_due === undefined ? "Unknown" : analysis.break_due ? "Due" : "Not due";

  elements.distractionScore.textContent = Number(analysis.distraction_score || 0).toFixed(2);
  elements.headOffsetScore.textContent = Number(analysis.head_offset_score || 0).toFixed(2);
  elements.torsoLeanScore.textContent = `${Number(analysis.torso_lean_degrees || 0).toFixed(1)}°`;
  elements.shoulderSlopeScore.textContent = Number(analysis.shoulder_slope_score || 0).toFixed(2);
  elements.postureReason.textContent = analysis.posture_reason || "No analysis yet";

  renderAlerts(analysis.alerts || []);
  setStreamActive(isRunning);
}

async function fetchStatus() {
  try {
    const response = await fetch("/monitor/status");
    const status = await response.json();
    updateState(status);

    if (status.last_error) {
      setMessage(status.last_error, "danger");
    } else if (status.is_running) {
      setMessage("Monitoring live study posture and attention.", "success");
    }
  } catch (error) {
    setMessage("Unable to reach backend status endpoint.", "danger");
  }
}

async function postJson(url, payload = {}) {
  const response = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.message || "Request failed.");
  }

  return data;
}

elements.startButton.addEventListener("click", async () => {
  const cameraIndex = Number(elements.cameraIndex.value || 0);
  setMessage("Starting monitor...", "warning");

  try {
    const result = await postJson("/monitor/start", { camera_index: cameraIndex });
    setMessage(result.message, "success");
    await fetchStatus();
  } catch (error) {
    setMessage(error.message, "danger");
    await fetchStatus();
  }
});

elements.stopButton.addEventListener("click", async () => {
  setMessage("Stopping monitor...", "warning");

  try {
    const result = await postJson("/monitor/stop");
    setMessage(result.message, "success");
    await fetchStatus();
  } catch (error) {
    setMessage(error.message, "danger");
    await fetchStatus();
  }
});

fetchStatus();
setInterval(fetchStatus, 3000);
