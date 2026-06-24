requireAuth();

const user = getUser();
document.getElementById("userLabel").textContent = `${user.username} (${user.role})`;

const TIER_BADGE = {
  low: "bg-success",
  medium: "bg-warning text-dark",
  high: "bg-orange text-white",
  critical: "bg-danger",
};

const SEVERITY_BADGE = {
  low: "bg-secondary",
  medium: "bg-warning text-dark",
  high: "bg-orange text-white",
  critical: "bg-danger",
};

// These two checks only control which buttons render -- they are NOT the
// security boundary. The server's @require_role decorator is the actual
// enforcement; a user could open dev tools and call the API directly with
// the wrong role and would still get a 403. This is convenience UI, nothing more.
function canActOnAlerts() {
  return ["admin", "analyst", "investigator"].includes(user.role);
}

function canManageInvestigations() {
  return ["admin", "investigator"].includes(user.role);
}

async function loadEmployees() {
  const res = await apiFetch("/api/v1/employees");
  if (!res) return;
  const { data } = await res.json();

  const tbody = document.getElementById("employeeTableBody");
  tbody.innerHTML = "";
  data
    .sort((a, b) => (b.latest_score || 0) - (a.latest_score || 0))
    .forEach((emp) => {
      const tierBadge = TIER_BADGE[emp.latest_tier] || "bg-secondary";
      const scoreText = emp.latest_score != null ? emp.latest_score.toFixed(1) : "-";
      tbody.innerHTML += `
        <tr>
          <td>${emp.full_name} <span class="text-muted small">(${emp.employee_code})</span></td>
          <td>${emp.department || "-"}</td>
          <td>${scoreText}</td>
          <td><span class="badge ${tierBadge}">${emp.latest_tier || "unscored"}</span></td>
        </tr>`;
    });
}

async function loadAlerts() {
  const res = await apiFetch("/api/v1/alerts");
  if (!res) return;
  const { data } = await res.json();

  const container = document.getElementById("alertList");
  container.innerHTML = "";
  if (data.length === 0) {
    container.innerHTML = `<p class="text-muted small">No alerts.</p>`;
    return;
  }

  data.forEach((alert) => {
    const badge = SEVERITY_BADGE[alert.severity] || "bg-secondary";
    const ackButton =
      canActOnAlerts() && alert.status === "new"
        ? `<button class="btn btn-sm btn-outline-dark mt-1" onclick="acknowledgeAlert(${alert.id})">Acknowledge</button>`
        : "";
    const escalateButton =
      canActOnAlerts() && ["new", "acknowledged"].includes(alert.status)
        ? `<button class="btn btn-sm btn-outline-primary mt-1 ms-1" onclick="escalateAlert(${alert.id})">Escalate</button>`
        : "";

    container.innerHTML += `
      <div class="card mb-2">
        <div class="card-body py-2">
          <div class="d-flex justify-content-between">
            <span><span class="badge ${badge}">${alert.severity}</span> ${alert.employee_code}</span>
            <span class="text-muted small">${alert.status}</span>
          </div>
          <div class="small text-muted">${alert.rule}</div>
          ${ackButton} ${escalateButton}
        </div>
      </div>`;
  });
}

async function acknowledgeAlert(id) {
  const res = await apiFetch(`/api/v1/alerts/${id}/acknowledge`, { method: "POST" });
  if (res && res.ok) loadAlerts();
}

async function escalateAlert(id) {
  const res = await apiFetch(`/api/v1/alerts/${id}/escalate`, { method: "POST" });
  if (res && res.ok) {
    loadAlerts();
    loadInvestigations();
  }
}

async function loadInvestigations() {
  const res = await apiFetch("/api/v1/investigations");
  if (!res) return;
  const { data } = await res.json();

  const container = document.getElementById("investigationList");
  container.innerHTML = "";
  if (data.length === 0) {
    container.innerHTML = `<p class="text-muted small">No investigations.</p>`;
    return;
  }

  data.forEach((inv) => {
    container.innerHTML += `
      <div class="card mb-2">
        <div class="card-body py-2">
          <div class="d-flex justify-content-between">
            <span>#${inv.id} ${inv.employee_code}</span>
            <span class="text-muted small">${inv.status}</span>
          </div>
          <div class="small text-muted">${inv.disposition || "open"}</div>
          <button class="btn btn-sm btn-outline-secondary mt-1" onclick="openInvestigationModal(${inv.id})">View</button>
        </div>
      </div>`;
  });
}

async function openInvestigationModal(id) {
  const res = await apiFetch(`/api/v1/investigations/${id}`);
  if (!res) return;
  const { data: inv } = await res.json();

  const noteForm =
    canManageInvestigations() && inv.status !== "closed"
      ? `<div class="mt-3">
           <textarea class="form-control mb-2" id="newNoteContent" rows="2" placeholder="Add a note..."></textarea>
           <button class="btn btn-sm btn-dark" onclick="addNote(${inv.id})">Add Note</button>
         </div>
         <div class="mt-3">
           <select class="form-select form-select-sm w-auto d-inline-block" id="dispositionSelect">
             <option value="confirmed_insider_threat">Confirmed Insider Threat</option>
             <option value="policy_violation">Policy Violation</option>
             <option value="false_positive">False Positive</option>
             <option value="inconclusive">Inconclusive</option>
           </select>
           <button class="btn btn-sm btn-danger" onclick="closeInvestigation(${inv.id})">Close Case</button>
         </div>`
      : "";

  const notesHtml =
    inv.notes.length > 0
      ? inv.notes.map((n) => `<div class="border-bottom py-1 small">${n.content}</div>`).join("")
      : '<p class="text-muted small">No notes yet.</p>';

  document.getElementById("investigationModalBody").innerHTML = `
    <p><strong>Employee:</strong> ${inv.employee_code}</p>
    <p><strong>Status:</strong> ${inv.status} ${inv.disposition ? `(${inv.disposition})` : ""}</p>
    <hr>
    <h6>Notes</h6>
    ${notesHtml}
    ${noteForm}
  `;

  new bootstrap.Modal(document.getElementById("investigationModal")).show();
}

async function addNote(investigationId) {
  const content = document.getElementById("newNoteContent").value;
  if (!content) return;
  const res = await apiFetch(`/api/v1/investigations/${investigationId}/notes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ content }),
  });
  if (res && res.ok) openInvestigationModal(investigationId);
}

async function closeInvestigation(investigationId) {
  const disposition = document.getElementById("dispositionSelect").value;
  const res = await apiFetch(`/api/v1/investigations/${investigationId}/close`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ disposition }),
  });
  if (res && res.ok) {
    openInvestigationModal(investigationId);
    loadAlerts();
    loadInvestigations();
  }
}

function refreshAll() {
  loadEmployees();
  loadAlerts();
  loadInvestigations();
}

refreshAll();
// Light auto-refresh -- real SOC dashboards are near-real-time, not
// click-to-refresh. 15s is aggressive enough to feel "live" in a demo
// without hammering the API.
setInterval(refreshAll, 15000);
