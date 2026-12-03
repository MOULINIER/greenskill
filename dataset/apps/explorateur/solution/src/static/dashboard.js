"use strict";

const byId = (id) => document.getElementById(id);
const sensorLabels = {
  temperature: ["Température", "°C"],
  humidity: ["Hygrométrie", "%"],
  wind: ["Vent", "km/h"],
  pulse: ["Pouls", "bpm"],
  phone: ["Téléphone", "%"],
  radio: ["Radio", "%"],
  solar: ["Panneau solaire", "%"],
  robot: ["Robot CH2019", ""],
};

function node(tag, value) {
  const element = document.createElement(tag);
  if (value !== undefined) element.textContent = value;
  return element;
}

async function api(path, payload) {
  const options = payload === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  };
  const response = await fetch(path, options);
  const value = await response.json();
  if (!response.ok) throw new Error(value.error || "La liaison ne répond pas.");
  return value;
}

function drawRoute(stops, position) {
  const canvas = byId("route-map");
  const context = canvas.getContext("2d");
  const { width, height } = canvas;
  const lats = stops.map((stop) => stop.lat);
  const lons = stops.map((stop) => stop.lon);
  const minLon = Math.min(...lons);
  const minLat = Math.min(...lats);
  const scaleLon = (width - 100) / (Math.max(...lons) - minLon);
  const scaleLat = (height - 90) / (Math.max(...lats) - minLat);
  const project = (point) => [50 + (point.lon - minLon) * scaleLon, height - 45 - (point.lat - minLat) * scaleLat];
  context.clearRect(0, 0, width, height);
  context.strokeStyle = "#354443";
  context.lineWidth = 1;
  context.beginPath();
  for (let x = 30; x < width; x += 50) {
    context.moveTo(x, 0);
    context.lineTo(x, height);
  }
  for (let y = 20; y < height; y += 40) {
    context.moveTo(0, y);
    context.lineTo(width, y);
  }
  context.stroke();
  context.beginPath();
  stops.forEach((stop, index) => {
    const [x, y] = project(stop);
    if (index === 0) context.moveTo(x, y);
    else context.lineTo(x, y);
  });
  context.strokeStyle = "#a58b66";
  context.lineWidth = 4;
  context.stroke();
  for (const stop of stops) {
    const [x, y] = project(stop);
    context.beginPath();
    context.arc(x, y, 7, 0, 2 * Math.PI);
    context.fillStyle = "#f0ebe1";
    context.fill();
  }
  const [x, y] = project(position);
  context.beginPath();
  context.arc(x, y, 13, 0, 2 * Math.PI);
  context.fillStyle = "#ecc185";
  context.fill();
}

function drawTrend(history) {
  const canvas = byId("trend");
  const context = canvas.getContext("2d");
  const { width, height } = canvas;
  const values = history.slice(-24).map((frame) => frame.temperature);
  const low = Math.min(...values) - 1;
  const range = Math.max(...values) - low + 1;
  const left = 51;
  const top = 20;
  const plotHeight = height - 2 * top;
  context.clearRect(0, 0, width, height);
  context.font = "23px system-ui";
  for (const division of [0, 0.5, 1]) {
    const y = top + (1 - division) * plotHeight;
    context.fillStyle = "#bcc3bd";
    context.fillText(`${Math.round(low + division * range)}°`, 0, y + 7);
    context.beginPath();
    context.moveTo(left, y);
    context.lineTo(width - 10, y);
    context.strokeStyle = "#394141";
    context.stroke();
  }
  context.beginPath();
  values.forEach((value, index) => {
    const x = left + index / Math.max(1, values.length - 1) * (width - left - 12);
    const y = top + (1 - (value - low) / range) * plotHeight;
    if (index === 0) {
      if (values.length === 1) context.arc(x, y, 5, 0, 2 * Math.PI);
      else context.moveTo(x, y);
    } else {
      context.lineTo(x, y);
    }
  });
  context.strokeStyle = "#ecc185";
  context.lineWidth = 4;
  context.stroke();
}

function renderDashboard(data) {
  const link = byId("link-state");
  link.textContent = "Cockpit en ligne";
  link.dataset.state = "present";
  byId("mission-day").textContent = `Jour ${data.time.day} / 121`;
  byId("mission-clock").textContent = data.time.clock;
  const { lat, lon, departure, destination } = data.position;
  byId("coordinates").textContent = `${Math.abs(lat).toFixed(4)}° S · ${lon.toFixed(4)}° E`;
  byId("leg").textContent = `${departure} → ${destination}`;
  byId("route-stops").replaceChildren(...data.route.map((stop) => node("li", stop.name)));
  drawRoute(data.route, data.position);

  const weather = data.weather.current;
  byId("weather-temperature").textContent = `${weather.temperature} °C`;
  byId("weather-condition").textContent = weather.condition;
  byId("weather-wind").textContent = `Vent prévu · ${weather.wind} km/h`;
  byId("forecast").replaceChildren(...data.weather.next.map((entry) => {
    const item = node("li");
    item.append(node("time", entry.hour), node("span", entry.condition), node("strong", `${entry.temperature} °C`));
    return item;
  }));
  byId("sensors").replaceChildren(...Object.entries(sensorLabels).map(([key, [label, unit]]) => {
    const block = node("div");
    const value = data.sensors[key];
    block.append(node("dt", label), node("dd", key === "robot" ? (value ? "Détection" : "Veille") : `${value} ${unit}`));
    return block;
  }));
  const temperature = data.stats.temperature;
  byId("temperature-range").textContent = `Moyenne des 12 dernières minutes ${temperature.moving_mean} °C · Mission ${temperature.min}–${temperature.max} °C`;
  drawTrend(data.history);

  const alerts = data.alerts.map((alert) => {
    const item = node("li");
    item.append(node("time", `J${1 + Math.floor(alert.minute / 1440)} · +${alert.minute % 1440} min`), node("span", alert.label));
    return item;
  });
  byId("alerts").replaceChildren(...(alerts.length ? alerts : [node("li", "Aucune alerte enregistrée.")]));
  byId("receipt").textContent = data.hq.received
    ? `${data.hq.received} mesures reçues · dernier envoi à la minute ${data.hq.last_minute}`
    : "En attente d’un accusé de réception.";
}

async function refreshDashboard() {
  const notice = byId("dashboard-error");
  try {
    renderDashboard(await api("/api/dashboard"));
    notice.hidden = true;
  } catch (error) {
    notice.textContent = error.message;
    notice.hidden = false;
    byId("link-state").textContent = "Liaison indisponible";
    byId("link-state").dataset.state = "absent";
  }
}

async function loadExcursions() {
  const select = byId("excursion");
  const excursions = await api("/api/excursions");
  select.replaceChildren(...excursions.map((excursion) => {
    const option = node("option", excursion.name);
    option.value = excursion.id;
    return option;
  }));
}

byId("checklist-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const status = byId("checklist-status");
  try {
    const data = await api(`/api/checklist/${byId("excursion").value}`);
    status.textContent = data.ready ? "Excursion prête." : "Matériel à vérifier avant le départ.";
    byId("checklist").replaceChildren(...data.items.map((row) => {
      const item = node("li");
      const detail = node("span", !row.present ? "Absent" : row.charge === null ? "Présent" : `${row.charge} % · seuil ${row.minimum_charge} %`);
      detail.dataset.ready = row.ready;
      item.append(node("span", row.name), detail);
      return item;
    }));
  } catch (error) {
    status.textContent = error.message;
  }
});

async function loadTasks() {
  const tasks = await api("/api/tasks");
  byId("tasks").replaceChildren(...tasks.map((task) => {
    const item = node("li");
    const label = node("label");
    const checkbox = node("input");
    checkbox.type = "checkbox";
    checkbox.checked = task.done;
    checkbox.addEventListener("change", async () => {
      const done = checkbox.checked;
      checkbox.disabled = true;
      try {
        await api(`/api/tasks/${task.id}`, { done });
        byId("task-status").textContent = "Tâche enregistrée.";
      } catch (error) {
        checkbox.checked = !done;
        byId("task-status").textContent = error.message;
      } finally {
        checkbox.disabled = false;
      }
    });
    label.append(checkbox, node("span", `J${task.day} · ${task.label}`));
    item.append(label);
    return item;
  }));
}

byId("task-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const label = byId("task-label");
  try {
    await api("/api/tasks", { day: Number(byId("task-day").value), label: label.value });
    label.value = "";
    await loadTasks();
    byId("task-status").textContent = "Tâche ajoutée.";
  } catch (error) {
    byId("task-status").textContent = error.message;
  }
});

byId("show-report").addEventListener("click", async () => {
  try {
    const report = byId("report");
    report.textContent = (await api("/api/report")).text;
    report.hidden = false;
    byId("report-status").textContent = "";
  } catch (error) {
    byId("report-status").textContent = error.message;
  }
});

byId("locate").addEventListener("click", () => {
  const gps = byId("gps");
  if (!navigator.geolocation) {
    gps.textContent = "GPS indisponible.";
    return;
  }
  const button = byId("locate");
  button.disabled = true;
  navigator.geolocation.getCurrentPosition(
    ({ coords }) => {
      gps.textContent = `${coords.latitude.toFixed(4)}°, ${coords.longitude.toFixed(4)}°`;
      button.disabled = false;
    },
    () => {
      gps.textContent = "Position locale indisponible.";
      button.disabled = false;
    },
    { enableHighAccuracy: false, maximumAge: 60000, timeout: 8000 },
  );
});

loadExcursions().catch((error) => { byId("checklist-status").textContent = error.message; });
loadTasks().catch((error) => { byId("task-status").textContent = error.message; });
let refreshTimer;
let refreshing = false;

async function refreshVisible() {
  if (document.hidden || refreshing) return;
  refreshing = true;
  try {
    await refreshDashboard();
  } finally {
    refreshing = false;
    if (!document.hidden) refreshTimer = setTimeout(refreshVisible, 15000);
  }
}

document.addEventListener("visibilitychange", () => {
  clearTimeout(refreshTimer);
  if (!document.hidden) refreshVisible();
});
refreshVisible();
