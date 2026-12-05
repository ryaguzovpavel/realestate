const fmtMoney = (n) =>
  new Intl.NumberFormat("ru-RU", { style: "currency", currency: "RUB", maximumFractionDigits: 0 }).format(
    Number(n)
  );

const TYPE_LABELS = {
  apartment: "Квартира",
  house: "Дом",
  commercial: "Коммерция",
};

const TOKEN_KEY = "realestate_access_token";
const USER_KEY = "realestate_user";

const propertiesEl = document.getElementById("properties");
const dealsEl = document.getElementById("deals");
const propertySelect = document.getElementById("deal-property");
const statusEl = document.getElementById("deal-status");
const propertiesHint = document.getElementById("properties-hint");
const dealForm = document.getElementById("deal-form");
const dealClientInput = document.getElementById("deal-client");

document.getElementById("year").textContent = String(new Date().getFullYear());

function getToken() {
  return sessionStorage.getItem(TOKEN_KEY) || "";
}

function getStoredUser() {
  try {
    const raw = sessionStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function setSession(token, user) {
  sessionStorage.setItem(TOKEN_KEY, token);
  sessionStorage.setItem(USER_KEY, JSON.stringify(user));
  refreshUserBar();
}

function clearSession() {
  sessionStorage.removeItem(TOKEN_KEY);
  sessionStorage.removeItem(USER_KEY);
  refreshUserBar();
}

function authHeaders(extra = {}) {
  const headers = { ...extra };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  return headers;
}

const accountStatusEl = document.getElementById("account-status");

function showStatus(message, type = "ok") {
  if (!statusEl) return;
  statusEl.hidden = false;
  statusEl.textContent = message;
  statusEl.className = `hint form-hint ${type === "error" ? "hint-error" : "hint-ok"}`;
}

function hideStatus() {
  if (!statusEl) return;
  statusEl.hidden = true;
  statusEl.textContent = "";
}

function showAccountStatus(message, type = "ok") {
  if (!accountStatusEl) return;
  accountStatusEl.hidden = false;
  accountStatusEl.textContent = message;
  accountStatusEl.className = `hint form-hint ${type === "error" ? "hint-error" : "hint-ok"}`;
  accountStatusEl.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function hideAccountStatus() {
  if (!accountStatusEl) return;
  accountStatusEl.hidden = true;
  accountStatusEl.textContent = "";
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: authHeaders(options.headers || {}),
  });
  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }
  if (!response.ok) {
    const detail = data?.detail || response.statusText;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data;
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

const ROLE_LABELS = {
  client: "клиент",
  agent: "агент",
  manager: "менеджер",
  admin: "администратор",
};

function refreshUserBar() {
  const user = getStoredUser();
  const token = getToken();
  const guestBar =
    document.getElementById("user-actions-guest") || document.getElementById("user-bar-guest");
  const authBar =
    document.getElementById("user-actions-auth") || document.getElementById("user-bar-auth");
  const adminPanel = document.getElementById("admin-panel");
  const guestAuthPanel = document.getElementById("guest-auth-panel");
  const loggedInHint = document.getElementById("account-logged-in-hint");
  const greeting = document.getElementById("user-greeting");

  if (user && token) {
    if (guestBar) guestBar.hidden = true;
    if (authBar) authBar.hidden = false;
    if (guestAuthPanel) guestAuthPanel.hidden = true;
    if (loggedInHint) loggedInHint.hidden = false;
    if (greeting) {
      greeting.textContent = `${user.full_name} (${ROLE_LABELS[user.role] || user.role})`;
    }
    if (dealClientInput) {
      dealClientInput.value = user.full_name;
      dealClientInput.readOnly = user.role === "client";
    }
    if (adminPanel) {
      if (user.role === "admin") {
        adminPanel.hidden = false;
        loadAdminUsers().catch(() => {});
      } else {
        adminPanel.hidden = true;
      }
    }
  } else {
    if (guestBar) guestBar.hidden = false;
    if (authBar) authBar.hidden = true;
    if (adminPanel) adminPanel.hidden = true;
    if (guestAuthPanel) guestAuthPanel.hidden = false;
    if (loggedInHint) loggedInHint.hidden = true;
    if (dealClientInput) dealClientInput.readOnly = false;
  }
  loadNotifications().catch(() => {
    const badge = document.getElementById("notif-badge");
    if (badge) badge.hidden = true;
  });
}

function renderProperties(items) {
  propertiesHint.hidden = true;
  if (items.length === 0) {
    propertiesEl.innerHTML = '<li><p class="empty-state">Нет опубликованных объектов</p></li>';
    propertySelect.innerHTML = "";
    return;
  }

  propertiesEl.innerHTML = items
    .map((p) => {
      const typeLabel = TYPE_LABELS[p.type] || p.type;
      return `
    <li>
      <article class="feature-card">
        <h3 class="feature-title">${escapeHtml(p.address)}</h3>
        <p class="feature-text">${escapeHtml(p.description || "Без описания")}</p>
        <p class="feature-meta">
          ${escapeHtml(typeLabel)} · ${p.area} м² · ${fmtMoney(p.price)}<br />
          Район: ${escapeHtml(p.district || "—")} · Агент: ${escapeHtml(p.agent_name)}
        </p>
        <span class="pill pill--published">${escapeHtml(p.status)}</span>
      </article>
    </li>`;
    })
    .join("");

  const published = items.filter((p) => p.status === "published");
  propertySelect.innerHTML = published
    .map((p) => `<option value="${p.id}">${escapeHtml(p.address)} — ${fmtMoney(p.price)}</option>`)
    .join("");
}

function statusPillClass(status) {
  if (status === "closed") return "pill pill--closed";
  if (status === "published") return "pill pill--published";
  return "pill";
}

function renderDeals(items) {
  if (items.length === 0) {
    dealsEl.innerHTML = '<li><p class="empty-state">Сделок пока нет — откройте первую выше</p></li>';
    return;
  }

  dealsEl.innerHTML = items
    .map((d) => {
      const history = (d.history || [])
        .map((h) => `<li>${escapeHtml(h.changed_at)}: ${escapeHtml(h.old_status || "—")} → ${escapeHtml(h.new_status)}</li>`)
        .join("");
      const canAdvance = d.status !== "closed";
      return `
      <li>
        <article class="feature-card">
          <div class="deal-card-head">
            <div>
              <h3 class="feature-title">${escapeHtml(d.client_name)}</h3>
              <p class="feature-meta">${escapeHtml(d.property_address)}</p>
              <p class="feature-meta">Сумма ${fmtMoney(d.amount)} · Комиссия ${fmtMoney(d.commission)} (${escapeHtml(d.commission_strategy)})</p>
            </div>
            <span class="${statusPillClass(d.status)}">${escapeHtml(d.status)}</span>
          </div>
          ${
            canAdvance
              ? `<button type="button" class="btn btn-small advance" data-id="${d.id}">Следующий статус</button>`
              : ""
          }
          <ul class="history">${history}</ul>
        </article>
      </li>`;
    })
    .join("");

  document.querySelectorAll(".advance").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await api(`/api/deals/${btn.dataset.id}/advance`, { method: "POST" });
        showStatus("Статус сделки обновлён");
        await Promise.all([loadDeals(), loadNotifications()]);
      } catch (err) {
        showStatus(err.message, "error");
      }
    });
  });
}

async function loadProperties() {
  propertiesHint.hidden = false;
  propertiesHint.textContent = "Загрузка каталога…";
  const data = await api("/api/properties?status=published");
  renderProperties(data);
}

async function loadDeals() {
  const data = await api("/api/deals");
  renderDeals(data);
}

dealForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  hideStatus();
  const form = new FormData(dealForm);
  const user = getStoredUser();
  const payload = {
    property_id: form.get("property_id"),
    client_name: form.get("client_name"),
    amount: Number(form.get("amount")),
    commission_strategy: form.get("commission_strategy"),
  };
  if (user?.id) payload.client_user_id = user.id;
  try {
    await api("/api/deals", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    showStatus("Сделка создана через Deal Service (RabbitMQ RPC → Property)");
    dealForm.reset();
    refreshUserBar();
    await Promise.all([loadDeals(), loadProperties(), loadNotifications()]);
  } catch (err) {
    showStatus(err.message, "error");
  }
});

document.getElementById("refresh-properties").addEventListener("click", () =>
  loadProperties().catch((e) => showStatus(e.message, "error"))
);
document.getElementById("refresh-deals").addEventListener("click", () =>
  loadDeals().catch((e) => showStatus(e.message, "error"))
);

const REPORTS = [
  {
    id: "properties",
    title: "Объекты недвижимости",
    description: "Адрес, тип, площадь, цена, статус, агент, дата публикации",
    path: "/api/reports/properties/export",
  },
  {
    id: "deals",
    title: "Сделки",
    description: "Сделки за период (фильтр ниже) или все",
    path: "/api/reports/deals/export",
    useDates: true,
  },
  {
    id: "agents",
    title: "Агенты",
    description: "Объекты, сделки, закрытые сделки, сумма и комиссия",
    path: "/api/reports/agents/export",
  },
  {
    id: "revenue",
    title: "Выручка",
    description: "Комиссии агентства по месяцам (закрытые сделки)",
    path: "/api/reports/revenue/export",
  },
];

function reportUrl(basePath, useDates) {
  if (!useDates) return basePath;
  const from = document.getElementById("report-date-from").value;
  const to = document.getElementById("report-date-to").value;
  const params = new URLSearchParams();
  if (from) params.set("date_from", from);
  if (to) params.set("date_to", to);
  const q = params.toString();
  return q ? `${basePath}?${q}` : basePath;
}

function renderReportLinks() {
  const el = document.getElementById("report-links");
  el.innerHTML = REPORTS.map(
    (r) => `
    <li>
      <article class="report-card">
        <h3 class="feature-title">${escapeHtml(r.title)}</h3>
        <p>${escapeHtml(r.description)}</p>
        <a class="btn btn-accent" href="${reportUrl(r.path, r.useDates)}" download>Скачать Excel</a>
      </article>
    </li>`
  ).join("");
}

document.getElementById("report-date-from").addEventListener("change", renderReportLinks);
document.getElementById("report-date-to").addEventListener("change", renderReportLinks);

async function loadReportLogs() {
  const hint = document.getElementById("report-logs-hint");
  const list = document.getElementById("report-logs");
  try {
    const logs = await api("/api/reports/logs");
    hint.textContent = logs.length ? "Последние выгрузки:" : "Выгрузок пока не было";
    list.innerHTML = logs
      .map(
        (l) =>
          `<li>${escapeHtml(l.generated_at)} — ${escapeHtml(l.report_type)} (${l.rows_count} строк)</li>`
      )
      .join("");
  } catch {
    hint.textContent = "Журнал отчётов недоступен";
    list.innerHTML = "";
  }
}

renderReportLinks();
loadReportLogs();

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  hideStatus();
  hideAccountStatus();
  const form = new FormData(e.target);
  try {
    const tokenData = await api("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: String(form.get("email") || "").trim(),
        password: form.get("password"),
      }),
    });
    const me = await api("/api/users/me", {
      headers: { Authorization: `Bearer ${tokenData.access_token}` },
    });
    setSession(tokenData.access_token, me);
    showAccountStatus(`Вход выполнен: ${me.full_name} (${ROLE_LABELS[me.role] || me.role})`);
    e.target.reset();
    await loadNotifications().catch(() => {
      showAccountStatus("Вход выполнен, но уведомления временно недоступны", "error");
    });
    await loadDeals().catch(() => {});
  } catch (err) {
    showAccountStatus(err.message, "error");
  }
});

document.getElementById("register-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  hideStatus();
  hideAccountStatus();
  const form = new FormData(e.target);
  const payload = {
    email: String(form.get("email") || "").trim(),
    password: form.get("password"),
    full_name: String(form.get("full_name") || "").trim(),
  };
  try {
    await api("/api/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const tokenData = await api("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: payload.email, password: payload.password }),
    });
    const me = await api("/api/users/me", {
      headers: { Authorization: `Bearer ${tokenData.access_token}` },
    });
    setSession(tokenData.access_token, me);
    showAccountStatus("Регистрация успешна. Проверьте раздел «Уведомления».");
    e.target.reset();
    await loadNotifications().catch(() => {});
  } catch (err) {
    let msg = err.message;
    if (msg.includes("уже зарегистрирован")) {
      msg = "Этот email уже зарегистрирован — войдите через форму слева с тем же паролем.";
    }
    showAccountStatus(msg, "error");
  }
});

document.getElementById("btn-logout").addEventListener("click", () => {
  clearSession();
  hideAccountStatus();
  showAccountStatus("Вы вышли из аккаунта");
});

function scrollToAccount() {
  document.getElementById("account").scrollIntoView({ behavior: "smooth" });
}
document.getElementById("btn-show-login").addEventListener("click", scrollToAccount);
document.getElementById("btn-show-register").addEventListener("click", scrollToAccount);

async function loadAdminUsers() {
  const listEl = document.getElementById("admin-users-list");
  const users = await api("/api/users");
  listEl.innerHTML = users
    .map((u) => {
      const isAdmin = u.role === "admin";
      return `
    <li class="notification-item">
      <div>
        <strong>${escapeHtml(u.full_name)}</strong>
        <p class="feature-meta">${escapeHtml(u.email)} · ${escapeHtml(ROLE_LABELS[u.role] || u.role)}</p>
      </div>
      ${
        isAdmin
          ? ""
          : `<label class="field field-inline">
        <span class="field-label">Роль</span>
        <select class="field-input field-input-compact role-select" data-id="${u.id}">
          <option value="client" ${u.role === "client" ? "selected" : ""}>клиент</option>
          <option value="agent" ${u.role === "agent" ? "selected" : ""}>агент</option>
          <option value="manager" ${u.role === "manager" ? "selected" : ""}>менеджер</option>
        </select>
      </label>`
      }
    </li>`;
    })
    .join("");

  listEl.querySelectorAll(".role-select").forEach((sel) => {
    sel.addEventListener("change", async () => {
      try {
        await api(`/api/users/${sel.dataset.id}/role`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ role: sel.value }),
        });
        showStatus("Роль обновлена");
        await loadAdminUsers();
      } catch (err) {
        showStatus(err.message, "error");
      }
    });
  });
}

async function loadNotifications() {
  const listEl = document.getElementById("notifications-list");
  const badge = document.getElementById("notif-badge");
  if (!listEl) return;
  if (!getToken()) {
    listEl.innerHTML = '<li><p class="empty-state">Войдите или зарегистрируйтесь, чтобы видеть уведомления</p></li>';
    if (badge) badge.hidden = true;
    return;
  }
  const [items, countData] = await Promise.all([
    api("/api/notifications"),
    api("/api/notifications/unread-count"),
  ]);
  if (badge) {
    if (countData.unread > 0) {
      badge.hidden = false;
      badge.textContent = String(countData.unread);
    } else {
      badge.hidden = true;
    }
  }
  if (items.length === 0) {
    listEl.innerHTML = '<li><p class="empty-state">Нет уведомлений</p></li>';
    return;
  }
  listEl.innerHTML = items
    .map(
      (n) => `
    <li class="notification-item ${n.is_read ? "" : "unread"}">
      <div>
        <strong>${escapeHtml(n.title)}</strong>
        <p class="feature-meta">${escapeHtml(n.body)}</p>
        <time>${escapeHtml(n.created_at)}</time>
      </div>
      ${
        n.is_read
          ? ""
          : `<button type="button" class="btn btn-small mark-read" data-id="${n.id}">Прочитано</button>`
      }
    </li>`
    )
    .join("");

  listEl.querySelectorAll(".mark-read").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api(`/api/notifications/${btn.dataset.id}/read`, { method: "POST" });
      await loadNotifications();
    });
  });
}

document.getElementById("refresh-notifications").addEventListener("click", () =>
  loadNotifications().catch((e) => showStatus(e.message, "error"))
);
document.getElementById("read-all-notifications").addEventListener("click", async () => {
  if (!getToken()) return;
  await api("/api/notifications/read-all", { method: "POST" });
  await loadNotifications();
});

refreshUserBar();
Promise.all([loadProperties(), loadDeals()]).catch((e) => showStatus(e.message, "error"));
