const API_BASE = "/api/v1";
let token = localStorage.getItem("token") || "";
let currentUser = null;
let currentIncidentId = null;
let currentTab = "dashboard";
let operatorsCache = [];
let ws = null;

function toggleAuthMode(mode) {
  const isLogin = mode === "login";
  document.getElementById("login-form").classList.toggle("hidden", !isLogin);
  document.getElementById("register-form").classList.toggle("hidden", isLogin);
  document.getElementById("tab-btn-login").className = isLogin
    ? "py-2 rounded-lg bg-white text-slate-900 shadow-xs transition"
    : "py-2 rounded-lg text-slate-500 hover:text-slate-800 transition";
  document.getElementById("tab-btn-register").className = !isLogin
    ? "py-2 rounded-lg bg-white text-slate-900 shadow-xs transition"
    : "py-2 rounded-lg text-slate-500 hover:text-slate-800 transition";
}

document.getElementById("register-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msgBox = document.getElementById("reg-msg");
  msgBox.classList.add("hidden");
  const email = document.getElementById("reg-email").value.trim();
  const password = document.getElementById("reg-password").value;
  try {
    await apiFetch("/auth/register", {
      method: "POST",
      body: JSON.stringify({
        full_name: document.getElementById("reg-name").value.trim(),
        email,
        department: document.getElementById("reg-dept").value.trim(),
        password,
      }),
    });
    const body = new URLSearchParams({ username: email, password });
    const data = await apiFetch("/auth/login", { method: "POST", body });
    token = data.access_token;
    currentUser = data.user;
    localStorage.setItem("token", token);
    e.target.reset();
    enterApp();
  } catch (err) {
    msgBox.textContent = err.message;
    msgBox.className = "text-xs text-rose-700 bg-rose-50 border border-rose-200 rounded-lg p-2.5";
  }
});

async function apiFetch(path, options = {}) {
  const headers = options.headers || {};
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (!(options.body instanceof FormData) && !(options.body instanceof URLSearchParams) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (res.status === 401) {
    logout();
    throw new Error("Sesión expirada");
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Error en la solicitud" }));
    throw new Error(err.detail || "Error en la solicitud");
  }
  return res.json();
}

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errBox = document.getElementById("login-error");
  errBox.classList.add("hidden");
  const email = document.getElementById("login-email").value.trim();
  const password = document.getElementById("login-password").value;

  try {
    const body = new URLSearchParams({ username: email, password });
    const data = await apiFetch("/auth/login", { method: "POST", body });
    token = data.access_token;
    currentUser = data.user;
    localStorage.setItem("token", token);
    enterApp();
  } catch (err) {
    errBox.textContent = err.message;
    errBox.classList.remove("hidden");
  }
});

async function initSession() {
  if (!token) return;
  try {
    currentUser = await apiFetch("/auth/me");
    enterApp();
  } catch {
    logout();
  }
}

function logout() {
  token = "";
  currentUser = null;
  localStorage.removeItem("token");
  if (ws) ws.close();
  document.getElementById("app-view").classList.add("hidden");
  document.getElementById("auth-view").classList.remove("hidden");
}

async function enterApp() {
  document.getElementById("auth-view").classList.add("hidden");
  document.getElementById("app-view").classList.remove("hidden");
  document.getElementById("user-name").textContent = currentUser.full_name;
  document.getElementById("user-role-badge").textContent = currentUser.role;

  if (currentUser.role !== "reportante") {
    operatorsCache = await apiFetch("/auth/users/operators").catch(() => []);
  }
  document.getElementById("nav-users").classList.toggle("hidden", currentUser.role !== "supervisor");

  connectWebSocket();
  switchTab("dashboard");
  await Promise.all([loadMetrics(), loadIncidents(), loadNotifications()]);
}

let priorityChartInstance = null;
let categoryChartInstance = null;

function toggleMobileMenu() {
  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("mobile-overlay");
  sidebar.classList.toggle("-translate-x-full");
  overlay.classList.toggle("hidden");
}

function switchTab(tab) {
  currentTab = tab;
  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("mobile-overlay");
  if (sidebar && !sidebar.classList.contains("-translate-x-full") && window.innerWidth < 768) {
    sidebar.classList.add("-translate-x-full");
    overlay.classList.add("hidden");
  }
  const titles = {
    dashboard: "Panel General",
    incidents: "Mesa de Ayuda e Incidencias",
    confidential: "Reportes Confidenciales",
    users: "Administración de Usuarios",
  };
  document.getElementById("page-title").textContent = titles[tab] || "Panel General";

  ["dashboard", "incidents", "confidential", "users"].forEach((t) => {
    const btn = document.getElementById(`nav-${t}`);
    if (btn) {
      const isHidden = btn.classList.contains("hidden") ? "hidden " : "";
      btn.className = t === tab
        ? `${isHidden}w-full flex items-center gap-3 px-3.5 py-2.5 rounded-lg bg-blue-600/20 text-blue-200 border border-blue-500/30 font-medium transition`
        : `${isHidden}w-full flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-slate-300 hover:bg-white/5 hover:text-white transition`;
    }
  });

  document.getElementById("tab-dashboard").classList.toggle("hidden", tab !== "dashboard");
  document.getElementById("tab-incidents").classList.toggle("hidden", tab === "users");
  document.getElementById("tab-users").classList.toggle("hidden", tab !== "users");
  if (tab === "users") {
    loadUsers();
  } else {
    loadIncidents();
  }
}

function connectWebSocket() {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  ws = new WebSocket(`${proto}//${location.host}/ws/incidents?token=${encodeURIComponent(token)}`);
  ws.onmessage = (msg) => {
    try {
      const parsed = JSON.parse(msg.data);
      addLiveFeedItem(parsed.event, parsed.data);
    } catch {}
    loadMetrics();
    loadIncidents();
    loadNotifications();
  };
}

function addLiveFeedItem(eventType, data) {
  const feed = document.getElementById("live-feed");
  if (!feed) return;
  if (feed.querySelector("p")) feed.innerHTML = "";
  const label = eventType === "incident.created" ? "Nueva incidencia" : "Actualización";
  const item = document.createElement("div");
  item.className = "p-2.5 rounded-lg bg-slate-50 border border-slate-200";
  item.innerHTML = `
    <div class="flex justify-between text-[11px] text-slate-500">
      <span class="font-semibold text-[#0F294A]">${label} · ${data.folio || ""}</span>
      <span>${new Date().toLocaleTimeString()}</span>
    </div>
    <p class="text-slate-700 mt-0.5 truncate">${data.title || ""}</p>
  `;
  feed.prepend(item);
}

function renderCharts(m) {
  if (typeof Chart === "undefined") return;

  const pLabels = Object.keys(m.by_priority || {}).map((k) => k.toUpperCase());
  const pData = Object.values(m.by_priority || {});
  const pCtx = document.getElementById("priorityChart");
  if (pCtx) {
    if (priorityChartInstance) priorityChartInstance.destroy();
    priorityChartInstance = new Chart(pCtx, {
      type: "doughnut",
      data: {
        labels: pLabels,
        datasets: [{
          data: pData,
          backgroundColor: ["#64748B", "#2563EB", "#D97706", "#E11D48"],
          borderWidth: 0,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { position: "bottom", labels: { boxWidth: 10, font: { size: 11 } } } },
        cutout: "65%",
      },
    });
  }

  const cLabels = Object.keys(m.by_category || {});
  const cData = Object.values(m.by_category || {});
  const cCtx = document.getElementById("categoryChart");
  if (cCtx) {
    if (categoryChartInstance) categoryChartInstance.destroy();
    categoryChartInstance = new Chart(cCtx, {
      type: "bar",
      data: {
        labels: cLabels,
        datasets: [{
          label: "Incidencias",
          data: cData,
          backgroundColor: "#1E3A8A",
          borderRadius: 6,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, ticks: { stepSize: 1, font: { size: 11 } }, grid: { color: "#F1F5F9" } },
          x: { ticks: { font: { size: 10 } }, grid: { display: false } },
        },
      },
    });
  }
}

async function loadMetrics() {
  const m = await apiFetch("/metrics");
  document.getElementById("m-total").textContent = m.total_incidents;
  document.getElementById("m-open").textContent = m.open_incidents;
  document.getElementById("m-progress").textContent = m.in_progress_incidents;
  document.getElementById("m-resolved").textContent = m.resolved_incidents;
  document.getElementById("m-avg").textContent = `${m.avg_resolution_hours} h`;
  renderCharts(m);
}

const PRIORITY_DOT = {
  baja: "bg-slate-400",
  media: "bg-blue-500",
  alta: "bg-amber-500",
  critica: "bg-rose-600",
};

const STATUS_STYLE = {
  abierta: "text-amber-700 bg-amber-50/80 border-l-2 border-amber-500",
  en_progreso: "text-blue-700 bg-blue-50/80 border-l-2 border-blue-600",
  resuelta: "text-teal-700 bg-teal-50/80 border-l-2 border-teal-600",
  cerrada: "text-slate-600 bg-slate-100 border-l-2 border-slate-400",
};

async function loadIncidents() {
  const search = document.getElementById("filter-search").value.trim();
  const status = document.getElementById("filter-status").value;
  const priority = document.getElementById("filter-priority").value;
  const params = new URLSearchParams();
  if (search) params.set("search", search);
  if (status) params.set("status", status);
  if (priority) params.set("priority", priority);

  const data = await apiFetch(`/incidents?${params.toString()}`);
  const items = currentTab === "confidential"
    ? data.items.filter((i) => i.is_confidential)
    : data.items;

  const tbody = document.getElementById("incidents-tbody");
  const empty = document.getElementById("incidents-empty");
  tbody.innerHTML = "";

  if (!items.length) {
    empty.classList.remove("hidden");
    return;
  }
  empty.classList.add("hidden");

  for (const inc of items) {
    const tr = document.createElement("tr");
    tr.className = "hover:bg-blue-50/30 transition";
    const lock = inc.is_confidential
      ? `<span class="ml-2 inline-flex items-center gap-1 text-[10px] px-1.5 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200 font-semibold whitespace-nowrap">Confidencial</span>`
      : "";
    const cleanAssignee = (inc.assignee_name || "Sin asignar").replace(/\s*\([^)]*\)/g, "");
    const slaBadge = inc.sla_status === "vencido"
      ? `<span class="ml-1.5 text-[10px] px-1.5 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200 font-semibold whitespace-nowrap">SLA vencido</span>`
      : inc.sla_status === "por_vencer"
      ? `<span class="ml-1.5 text-[10px] px-1.5 py-0.5 rounded bg-amber-50 text-amber-700 border border-amber-200 font-semibold whitespace-nowrap">SLA ${inc.sla_hours_left}h</span>`
      : "";
    tr.innerHTML = `
      <td class="py-3.5 px-4 font-mono text-xs font-semibold text-slate-800 whitespace-nowrap">${inc.folio}</td>
      <td class="py-3.5 px-4">
        <div class="font-semibold text-slate-900">${inc.title}${lock}${slaBadge}</div>
      </td>
      <td class="py-3.5 px-4 text-xs text-slate-500">${inc.category} · ${inc.location}</td>
      <td class="py-3.5 px-4 whitespace-nowrap">
        <span class="inline-flex items-center gap-1.5 text-xs font-medium text-slate-700 capitalize">
          <span class="w-2 h-2 rounded-full ${PRIORITY_DOT[inc.priority]}"></span>
          ${inc.priority}
        </span>
      </td>
      <td class="py-3.5 px-4 whitespace-nowrap">
        <span class="inline-block text-[11px] font-semibold px-2.5 py-1 rounded-r-md uppercase tracking-wide ${STATUS_STYLE[inc.status]}">${inc.status.replace("_", " ")}</span>
      </td>
      <td class="py-3.5 px-4 text-xs text-slate-600 whitespace-nowrap">${cleanAssignee}</td>
      <td class="py-3.5 px-4 text-right whitespace-nowrap">
        <button onclick="openDetail(${inc.id})" class="text-xs px-3 py-1.5 rounded-lg bg-white hover:bg-slate-100 text-slate-700 font-semibold border border-slate-200 shadow-2xs transition">
          Ver detalle
        </button>
      </td>
    `;
    tbody.appendChild(tr);
  }
}

function openCreateModal() {
  document.getElementById("create-modal").classList.remove("hidden");
}
function closeCreateModal() {
  document.getElementById("create-modal").classList.add("hidden");
}

document.getElementById("create-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    title: document.getElementById("c-title").value.trim(),
    category: document.getElementById("c-category").value,
    priority: document.getElementById("c-priority").value,
    location: document.getElementById("c-location").value.trim(),
    description: document.getElementById("c-description").value.trim(),
    is_confidential: document.getElementById("c-confidential").checked,
  };
  await apiFetch("/incidents", { method: "POST", body: JSON.stringify(payload) });
  e.target.reset();
  closeCreateModal();
  await Promise.all([loadMetrics(), loadIncidents()]);
});

async function openDetail(id) {
  currentIncidentId = id;
  const [inc, audit, comments] = await Promise.all([
    apiFetch(`/incidents/${id}`),
    apiFetch(`/incidents/${id}/audit`),
    apiFetch(`/incidents/${id}/comments`),
  ]);

  document.getElementById("d-folio").textContent = inc.folio;
  document.getElementById("d-title").textContent = inc.title;
  document.getElementById("d-description").textContent = inc.description;

  const manageBox = document.getElementById("d-manage-box");
  if (currentUser.role !== "reportante") {
    manageBox.classList.remove("hidden");
    document.getElementById("d-status").value = inc.status;
    document.getElementById("d-priority").value = inc.priority;
    const sel = document.getElementById("d-assignee");
    sel.innerHTML = `<option value="">Sin asignar</option>` + operatorsCache.map(
      (u) => `<option value="${u.id}" ${u.id === inc.assignee_id ? "selected" : ""}>${u.full_name}</option>`
    ).join("");
  } else {
    manageBox.classList.add("hidden");
  }

  const attBox = document.getElementById("d-attachments");
  attBox.innerHTML = inc.attachments.length
    ? inc.attachments.map((a) => `
        <div class="flex items-center justify-between bg-slate-50 px-3 py-2 rounded-lg border border-slate-200">
          <span class="text-slate-700 font-medium">${a.original_filename} (${Math.round(a.size_bytes / 1024)} KB)</span>
          <button onclick="downloadAttachment(${a.id}, '${a.original_filename}')" class="text-[#0F294A] font-semibold hover:underline">Descargar</button>
        </div>`).join("")
    : `<p class="text-slate-400">Sin evidencias adjuntas.</p>`;

  const commentsBox = document.getElementById("d-comments");
  commentsBox.innerHTML = comments.length
    ? comments.map((c) => `
        <div class="bg-blue-50/40 px-3 py-2 rounded-lg border border-blue-100">
          <div class="flex justify-between text-[11px] text-slate-500">
            <span class="font-semibold text-slate-800">${c.author_name || "Usuario"}</span>
            <span>${new Date(c.created_at).toLocaleString()}</span>
          </div>
          <p class="text-slate-700 mt-0.5">${c.content}</p>
        </div>`).join("")
    : `<p class="text-slate-400">Sin comentarios aún.</p>`;

  const auditBox = document.getElementById("d-audit");
  auditBox.innerHTML = audit.map((l) => `
    <div class="bg-slate-50 px-3 py-2.5 rounded-lg border border-slate-200">
      <div class="flex justify-between text-slate-500">
        <span class="font-bold text-[#0F294A]">${l.action}</span>
        <span>${new Date(l.created_at).toLocaleString()}</span>
      </div>
      <p class="text-slate-700 mt-0.5">${l.detail} — <span class="text-slate-500">${l.actor_name || ""}</span></p>
    </div>`).join("");

  document.getElementById("detail-modal").classList.remove("hidden");
}

function closeDetailModal() {
  document.getElementById("detail-modal").classList.add("hidden");
  currentIncidentId = null;
}

async function saveIncidentChanges() {
  const assigneeVal = document.getElementById("d-assignee").value;
  const payload = {
    status: document.getElementById("d-status").value,
    priority: document.getElementById("d-priority").value,
    assignee_id: assigneeVal ? Number(assigneeVal) : null,
  };
  await apiFetch(`/incidents/${currentIncidentId}`, { method: "PATCH", body: JSON.stringify(payload) });
  await Promise.all([openDetail(currentIncidentId), loadMetrics(), loadIncidents()]);
}

document.getElementById("upload-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fileInput = document.getElementById("d-file");
  if (!fileInput.files.length) return;
  const formData = new FormData();
  formData.append("file", fileInput.files[0]);
  await apiFetch(`/incidents/${currentIncidentId}/attachments`, { method: "POST", body: formData });
  fileInput.value = "";
  await openDetail(currentIncidentId);
});

async function downloadAttachment(attId, filename) {
  const res = await fetch(`${API_BASE}/attachments/${attId}/download`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) return;
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

async function loadNotifications() {
  const list = await apiFetch("/notifications");
  const unread = list.filter((n) => !n.is_read).length;
  const badge = document.getElementById("notif-count");
  if (unread > 0) {
    badge.textContent = unread;
    badge.classList.remove("hidden");
  } else {
    badge.classList.add("hidden");
  }

  const box = document.getElementById("notif-list");
  box.innerHTML = list.length
    ? list.map((n) => `
        <div onclick="markRead(${n.id})" class="p-2.5 rounded-lg border cursor-pointer ${n.is_read ? "bg-slate-50 border-slate-200 text-slate-500" : "bg-amber-50 border-amber-200 text-slate-900"}">
          <div class="font-semibold">${n.title}</div>
          <div class="mt-0.5">${n.message}</div>
        </div>`).join("")
    : `<p class="text-slate-400">Sin notificaciones.</p>`;
}

async function markRead(id) {
  await apiFetch(`/notifications/${id}/read`, { method: "PATCH" });
  await loadNotifications();
}

function toggleNotifications() {
  document.getElementById("notif-panel").classList.toggle("hidden");
}

document.getElementById("comment-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const input = document.getElementById("d-comment-input");
  const content = input.value.trim();
  if (!content || !currentIncidentId) return;
  await apiFetch(`/incidents/${currentIncidentId}/comments`, {
    method: "POST",
    body: JSON.stringify({ content }),
  });
  input.value = "";
  await openDetail(currentIncidentId);
});

async function exportCSV() {
  const res = await fetch(`${API_BASE}/incidents/export/csv`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) return;
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "reporte_incidencias.csv";
  a.click();
  URL.revokeObjectURL(url);
}

async function loadUsers() {
  const tbody = document.getElementById("users-tbody");
  try {
    const users = await apiFetch("/admin/users");
    if (!users.length) {
      tbody.innerHTML = `<tr><td colspan="5" class="py-8 text-center text-xs text-slate-400">No hay usuarios registrados.</td></tr>`;
      return;
    }
    tbody.innerHTML = users.map((u) => `
      <tr class="hover:bg-blue-50/30 transition">
        <td class="py-3 px-4 font-semibold text-slate-900">${u.full_name}</td>
        <td class="py-3 px-4 text-xs text-slate-600">${u.email}</td>
        <td class="py-3 px-4 text-xs text-slate-500">${u.department}</td>
        <td class="py-3 px-4">
          <select onchange="updateUser(${u.id}, this.value, null)" class="px-2 py-1 rounded-lg bg-slate-50 border border-slate-200 text-xs font-medium text-slate-800">
            <option value="reportante" ${u.role === "reportante" ? "selected" : ""}>Reportante</option>
            <option value="responsable" ${u.role === "responsable" ? "selected" : ""}>Responsable</option>
            <option value="supervisor" ${u.role === "supervisor" ? "selected" : ""}>Supervisor</option>
          </select>
        </td>
        <td class="py-3 px-4 flex items-center gap-2">
          <button onclick="updateUser(${u.id}, null, ${!u.is_active})"
            class="text-xs px-2.5 py-1 rounded-lg font-semibold border ${u.is_active ? "bg-teal-50 text-teal-700 border-teal-200" : "bg-rose-50 text-rose-700 border-rose-200"}">
            ${u.is_active ? "Activo" : "Inactivo"}
          </button>
          <button onclick="deleteUser(${u.id}, '${u.full_name}')"
            class="text-xs px-2.5 py-1 rounded-lg font-semibold border border-rose-200 text-rose-700 hover:bg-rose-50 transition">
            Eliminar
          </button>
        </td>
      </tr>
    `).join("");
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="5" class="py-8 text-center text-xs text-rose-600">${err.message}</td></tr>`;
  }
}

async function updateUser(userId, role, isActive) {
  const payload = {};
  if (role !== null) payload.role = role;
  if (isActive !== null) payload.is_active = isActive;
  await apiFetch(`/admin/users/${userId}`, { method: "PATCH", body: JSON.stringify(payload) });
  await loadUsers();
}

async function deleteUser(userId, name) {
  if (!confirm(`¿Seguro que deseas eliminar la cuenta de ${name}?`)) return;
  try {
    const res = await fetch(`${API_BASE}/admin/users/${userId}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "No se pudo eliminar" }));
      alert(err.detail);
      return;
    }
    await loadUsers();
  } catch (err) {
    alert(err.message);
  }
}

initSession();
