const fmtMoney = (n) =>
  new Intl.NumberFormat("ru-RU", { style: "currency", currency: "RUB", maximumFractionDigits: 0 }).format(
    Number(n)
  );

const TYPE_LABELS = {
  apartment: "Квартира",
  house: "Дом",
  commercial: "Коммерция",
};

const propertiesEl = document.getElementById("properties");
const dealsEl = document.getElementById("deals");
const propertySelect = document.getElementById("deal-property");
const statusEl = document.getElementById("deal-status");
const propertiesHint = document.getElementById("properties-hint");
const dealForm = document.getElementById("deal-form");

document.getElementById("year").textContent = String(new Date().getFullYear());

function showStatus(message, type = "ok") {
  statusEl.hidden = false;
  statusEl.textContent = message;
  statusEl.className = `hint form-hint ${type === "error" ? "hint-error" : "hint-ok"}`;
}

function hideStatus() {
  statusEl.hidden = true;
  statusEl.textContent = "";
}

async function api(path, options) {
  const response = await fetch(path, options);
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
        await loadDeals();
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
  try {
    await api("/api/deals", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        property_id: form.get("property_id"),
        client_name: form.get("client_name"),
        amount: Number(form.get("amount")),
        commission_strategy: form.get("commission_strategy"),
      }),
    });
    showStatus("Сделка создана через Deal Service (RabbitMQ RPC → Property)");
    dealForm.reset();
    await Promise.all([loadDeals(), loadProperties()]);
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

Promise.all([loadProperties(), loadDeals()]).catch((e) => showStatus(e.message, "error"));