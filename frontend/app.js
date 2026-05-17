const API_BASE = "http://localhost:8000";

const formatCurrency = (value) =>
  new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(value || 0);

async function loadOverview() {
  const response = await fetch(`${API_BASE}/api/dashboard/overview`);
  if (!response.ok) throw new Error("Could not load dashboard overview");
  const data = await response.json();

  document.getElementById("kpiSales").textContent = data.kpis.vendas_mes;
  document.getElementById("kpiRevenue").textContent = formatCurrency(data.kpis.faturamento_mes);
  document.getElementById("kpiNewCustomers").textContent = data.kpis.novos_clientes;
  document.getElementById("kpiConversion").textContent = `${data.kpis.taxa_conversao}%`;
  document.getElementById("periodLabel").textContent = `${data.period.start} to ${data.period.end}`;

  const tbody = document.getElementById("dailyRevenueBody");
  tbody.innerHTML = "";
  if (!data.charts.faturamento_diario.length) {
    tbody.innerHTML = '<tr><td colspan="2">No data available</td></tr>';
    return;
  }

  data.charts.faturamento_diario.forEach((entry) => {
    const row = document.createElement("tr");
    row.innerHTML = `<td>${entry.day}</td><td>${formatCurrency(entry.value)}</td>`;
    tbody.appendChild(row);
  });
}

async function loadAlerts() {
  const response = await fetch(`${API_BASE}/api/alerts`);
  if (!response.ok) throw new Error("Could not load alerts");
  const data = await response.json();

  const list = document.getElementById("alertsList");
  list.innerHTML = "";
  if (!data.items.length) {
    list.innerHTML = "<li>No alerts yet.</li>";
    return;
  }

  data.items.forEach((alert) => {
    const item = document.createElement("li");
    item.className = `severity-${alert.severity}`;
    item.textContent = `[${alert.alert_type}] ${alert.message}`;
    list.appendChild(item);
  });
}

async function evaluateAlerts() {
  await fetch(`${API_BASE}/api/alerts/evaluate?async_mode=false`, { method: "POST" });
  await loadAlerts();
}

async function refreshAll() {
  try {
    await Promise.all([loadOverview(), loadAlerts()]);
  } catch (error) {
    console.error(error);
    alert(error.message);
  }
}

document.getElementById("refreshButton").addEventListener("click", refreshAll);
document.getElementById("evaluateAlertsButton").addEventListener("click", evaluateAlerts);

refreshAll();

