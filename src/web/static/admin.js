const accountInfo = document.querySelector("#accountInfo");
const adminStatus = document.querySelector("#adminStatus");
const refreshButton = document.querySelector("#refreshButton");
const logoutButton = document.querySelector("#logoutButton");
const usersTable = document.querySelector("#usersTable");
const bookingsTable = document.querySelector("#bookingsTable");
const auditTable = document.querySelector("#auditTable");

let csrfToken = sessionStorage.getItem("vvr_csrf_token");

async function ensureAdminSession() {
  const response = await fetch("/auth/me");
  if (response.status === 401 || response.status === 403) {
    window.location.href = "/";
    return;
  }

  const user = await response.json();
  if (user.role !== "admin") {
    window.location.href = "/app";
    return;
  }

  accountInfo.textContent = `${user.display_name} · ${user.email}`;
  await ensureCsrfToken();
}

async function ensureCsrfToken() {
  if (csrfToken) {
    return csrfToken;
  }

  const response = await fetch("/auth/csrf");
  if (!response.ok) {
    window.location.href = "/";
    return "";
  }

  const data = await response.json();
  csrfToken = data.csrf_token;
  sessionStorage.setItem("vvr_csrf_token", csrfToken);
  return csrfToken;
}

async function requestJson(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  if (response.status === 401 || response.status === 403) {
    window.location.href = "/";
    return data;
  }
  if (!response.ok) {
    throw new Error(data.detail || "Request thất bại.");
  }
  return data;
}

async function patchJson(url, body) {
  const token = await ensureCsrfToken();
  return requestJson(url, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      "X-CSRF-Token": token,
    },
    body: JSON.stringify(body),
  });
}

async function postJson(url, body) {
  const token = await ensureCsrfToken();
  return requestJson(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRF-Token": token,
    },
    body: JSON.stringify(body),
  });
}

function dateDisplay(value) {
  if (!value) {
    return "—";
  }
  return new Date(value).toLocaleString("vi-VN");
}

function cell(text) {
  const element = document.createElement("td");
  element.textContent = text;
  return element;
}

function renderUsers(users) {
  usersTable.replaceChildren();
  if (users.length === 0) {
    usersTable.append(emptyRow(7, "Chưa có user."));
    return;
  }

  users.forEach((user) => {
    const row = document.createElement("tr");
    row.append(
      cell(user.email),
      cell(user.display_name),
      cell(user.role),
      cell(user.email_verified_at ? "yes" : "no"),
      cell(user.disabled_at ? "yes" : "no"),
      cell(dateDisplay(user.created_at)),
    );

    const actionCell = document.createElement("td");
    if (user.role === "user") {
      const button = document.createElement("button");
      button.className = "table-button";
      button.type = "button";
      button.textContent = user.disabled_at ? "Mở khóa" : "Khóa";
      button.addEventListener("click", async () => {
        await patchJson(`/admin/users/${user.id}/disabled`, {
          disabled: !user.disabled_at,
        });
        await loadDashboard();
      });
      actionCell.append(button);
    } else {
      actionCell.textContent = "—";
    }

    row.append(actionCell);
    usersTable.append(row);
  });
}

function renderBookings(bookings) {
  bookingsTable.replaceChildren();
  if (bookings.length === 0) {
    bookingsTable.append(emptyRow(8, "Chưa có booking."));
    return;
  }

  bookings.forEach((booking) => {
    const row = document.createElement("tr");
    row.append(
      cell(booking.booking_id),
      cell(`${booking.owner_display_name} (${booking.owner_email})`),
      cell(booking.pickup_text),
      cell(booking.destination_text),
      cell(booking.vehicle_type),
      cell(booking.status),
      cell(dateDisplay(booking.created_at)),
    );

    const actionCell = document.createElement("td");
    if (booking.status === "confirmed") {
      ["cancelled", "completed"].forEach((status) => {
        const button = document.createElement("button");
        button.className = "table-button";
        button.type = "button";
        button.textContent = status;
        button.addEventListener("click", async () => {
          await patchJson(`/admin/bookings/${booking.booking_id}/status`, { status });
          await loadDashboard();
        });
        actionCell.append(button);
      });
    } else {
      actionCell.textContent = "—";
    }

    row.append(actionCell);
    bookingsTable.append(row);
  });
}

function renderAudit(logs) {
  auditTable.replaceChildren();
  if (logs.length === 0) {
    auditTable.append(emptyRow(4, "Chưa có audit log."));
    return;
  }

  logs.forEach((log) => {
    const row = document.createElement("tr");
    row.append(
      cell(dateDisplay(log.created_at)),
      cell(log.actor_user_id == null ? "system" : String(log.actor_user_id)),
      cell(log.action),
      cell(`${log.entity_type}:${log.entity_id}`),
    );
    auditTable.append(row);
  });
}

function emptyRow(colspan, text) {
  const row = document.createElement("tr");
  const data = document.createElement("td");
  data.colSpan = colspan;
  data.className = "empty-table-cell";
  data.textContent = text;
  row.append(data);
  return row;
}

async function loadDashboard() {
  adminStatus.textContent = "Đang tải dashboard...";
  try {
    const [users, bookings, logs] = await Promise.all([
      requestJson("/admin/users"),
      requestJson("/admin/bookings"),
      requestJson("/admin/audit-logs"),
    ]);
    renderUsers(users);
    renderBookings(bookings);
    renderAudit(logs);
    adminStatus.textContent = "Dashboard đã cập nhật.";
  } catch (error) {
    adminStatus.textContent = error.message;
  }
}

refreshButton.addEventListener("click", loadDashboard);

logoutButton.addEventListener("click", async () => {
  try {
    await postJson("/auth/logout", {});
  } finally {
    sessionStorage.removeItem("vvr_csrf_token");
    window.location.href = "/";
  }
});

ensureAdminSession().then(loadDashboard);
