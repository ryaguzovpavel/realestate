const fmtMoney = (n) =>
  new Intl.NumberFormat("ru-RU", { style: "currency", currency: "RUB", maximumFractionDigits: 0 }).format(
    Number(n)
  );

const propertiesEl = document.getElementById("properties");
const dealsEl = document.getElementById("deals");
const propertySelect = document.getElementById("deal-property");
const statusEl = document.getElementById("deal-status");
const dealForm = document.getElementById("deal-form");

function showStatus(message, type = "ok") {
  statusEl.hidden = false;
  statusEl.textContent = message;
  statusEl.className = `status ${type}`;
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

function renderProperties(items) {
  propertiesEl.innerHTML = items
    .map(
      (p) => `
    <article class="card">
      <h3>${p.address}</h3>
      <div class="meta">
        ${p.type} · ${p.area} м² · ${fmtMoney(p.price)}<br />
        Район: ${p.district || "—"} · Агент: ${p.agent_name}<br />
        ${p.description || ""}
      </div>
      <span class="badge">${p.status}</span>
    </article>`
    )
    .join("");

  const published = items.filter((p) => p.status === "published");
  propertySelect.innerHTML = published
    .map((p) => `<option value="${p.id}">${p.address} — ${fmtMoney(p.price)}</option>`)
    .join("");
}

function renderDeals(items) {
  dealsEl.innerHTML = items
    .map((d) => {
      const history = (d.history || [])
        .map((h) => `<li>${h.changed_at}: ${h.old_status || "—"} → ${h.new_status}</li>`)
        .join("");
      const canAdvance = d.status !== "closed";
      return `
      <article class="deal">
        <div class="deal-head">
          <div>
            <strong>${d.client_name}</strong>
            <div class="meta">${d.property_address}</div>
            <div class="meta">Сумма ${fmtMoney(d.amount)} · Комиссия ${fmtMoney(d.commission)} (${d.commission_strategy})</div>
          </div>
          <span class="status-pill ${d.status === "closed" ? "closed" : ""}">${d.status}</span>
        </div>
        ${
          canAdvance
            ? `<button type="button" class="btn small primary advance" data-id="${d.id}">Следующий статус</button>`
            : ""
        }
        <ul class="history">${history}</ul>
      </article>`;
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
  const data = await api("/api/properties?status=published");
  renderProperties(data);
}

async function loadDeals() {
  const data = await api("/api/deals");
  renderDeals(data);
}

dealForm.addEventListener("submit", async (e) => {
  e.preventDefault();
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
    showStatus("Сделка создана (Deal → RabbitMQ RPC → Property, событие deal.created в брокер)");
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