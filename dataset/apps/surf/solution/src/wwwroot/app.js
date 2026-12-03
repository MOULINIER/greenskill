const sessionForm = document.querySelector("#session");
const surveyForm = document.querySelector("#survey");
const statusMessage = document.querySelector("#status");
const olderButton = document.querySelector("#older");
const recentButton = document.querySelector("#recent");
const pageSize = 24;
const products = {
  sunscreen: "Crème solaire", perfume: "Parfum", moisturiser: "Crème hydratante", makeup: "Maquillage",
  fuel: "Carburant", cigarette: "Cigarette", fertiliser: "Engrais", paint: "Peinture"
};
const sightings = {
  plastic: "Plastique", foam: "Mousse", oil: "Hydrocarbures", algae: "Algues",
  turbidity: "Eau trouble", debris: "Débris"
};
const clockFormat = new Intl.DateTimeFormat("fr-FR", {
  dateStyle: "short", timeStyle: "short", timeZone: "Europe/Paris"
});
const spots = new Map();
let nextSession = null;

function showStatus(message, failed = false) {
  statusMessage.textContent = message;
  statusMessage.classList.toggle("error", failed);
}

async function request(path, options) {
  const response = await fetch(path, options);
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    const details = Object.values(payload?.errors ?? {}).flat();
    throw new Error(details[0] ?? payload?.message ?? `Requête indisponible (${response.status}).`);
  }
  return payload;
}

async function run(button, action) {
  if (button) button.disabled = true;
  try {
    await action();
  } catch (error) {
    showStatus(error.message, true);
  } finally {
    if (button) button.disabled = false;
  }
}

function fillOptions(select, items, label) {
  select.replaceChildren(...items.map(item => new Option(label(item), item.id)));
}

function fillChoices(kinds, labels) {
  const entries = Object.entries(labels).map(([code, name]) => {
    const input = document.createElement("input");
    input.type = "checkbox";
    input.name = kinds;
    input.value = code;
    const label = document.createElement("label");
    label.append(input, name);
    return label;
  });
  document.querySelector(`#${kinds}`).replaceChildren(...entries);
}

function spotName(spot) {
  return `${spot.city} · ${spot.name}`;
}

function renderRows(id, rows, columns) {
  const content = document.createDocumentFragment();
  if (rows.length === 0) {
    const cell = content.appendChild(document.createElement("tr")).insertCell();
    cell.colSpan = columns;
    cell.textContent = "Aucun relevé.";
  }
  for (const values of rows) {
    const row = content.appendChild(document.createElement("tr"));
    for (const value of values) row.insertCell().textContent = value;
  }
  document.querySelector(`#${id}`).replaceChildren(content);
}

async function loadSessions(before = null) {
  const query = new URLSearchParams({ limit: pageSize });
  if (before !== null) query.set("before", before);
  const { items, next } = await request(`/api/sessions?${query}`);
  renderRows("sessions", items.slice(0, pageSize).map(item => [
    spotName(spots.get(item.spotId)), item.waterman, item.date,
    `${item.start.slice(0, 5)} – ${item.end.slice(0, 5)}`, `${item.durationMinutes} min`
  ]), 5);
  nextSession = next;
  olderButton.hidden = next === null;
  recentButton.hidden = before === null;
}

async function loadForecasts() {
  const forecasts = await request("/api/forecasts");
  renderRows("forecasts", forecasts.map(item => [
    spotName(spots.get(item.spotId)), `${item.swellMetres} m · ${item.swellPeriodSeconds} s`,
    `${item.weather} · ${item.airTemperature} °C`, `${item.windKilometresPerHour} km/h`,
    `${item.tide} · ${item.tideMetres} m`, clockFormat.format(new Date(item.nextHighTide))
  ]), 6);
  if (forecasts.length > 0) {
    const issue = clockFormat.format(new Date(forecasts[0].issuedAt));
    document.querySelector("#forecast-time").textContent = `Prévisions simulées du ${issue}`;
  }
}

function renderCounts(id, counts, labels) {
  const items = Object.entries(labels).map(([key, label]) => {
    const item = document.createElement("li");
    item.textContent = `${label} · ${counts[key] ?? 0}`;
    return item;
  });
  document.querySelector(`#${id}`).replaceChildren(...items);
}

async function loadSurvey() {
  const fields = new FormData(surveyForm);
  const query = new URLSearchParams();
  for (const name of ["from", "to"]) {
    if (fields.get(name)) query.set(name, fields.get(name));
  }
  const [stats, survey] = await Promise.all([
    request(`/api/stats?${query}`),
    request(`/api/spots/${fields.get("spotId")}/survey?${query}`)
  ]);
  document.querySelector("#export").href = `/api/export?${query}`;
  document.querySelector("#survey-count").textContent = `${spotName(spots.get(survey.spotId))} · ${survey.sessions} sessions`;
  renderCounts("product-counts", survey.products, products);
  renderCounts("sighting-counts", survey.sightings, sightings);
  renderRows("stats", stats.map(({ spotId, visits }) => [
    spotName(spots.get(spotId)), visits.sessions, visits.bathers, visits.practitioners,
    visits.fishingBoats, visits.leisureBoats, visits.sailboats
  ]), 7);
}

sessionForm.addEventListener("submit", event => {
  event.preventDefault();
  run(event.submitter, async () => {
    const fields = new FormData(sessionForm);
    const data = Object.fromEntries(fields);
    for (const key of ["spotId", "surferId", "bathers", "practitioners", "fishingBoats", "leisureBoats", "sailboats"]) {
      data[key] = Number(fields.get(key));
    }
    data.products = fields.getAll("products");
    data.sightings = fields.getAll("sightings");
    data.start += ":00";
    data.end += ":00";
    const recorded = await request("/api/sessions", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data)
    });
    showStatus(`Session enregistrée à ${recorded.city} · ${recorded.durationMinutes} min.`);
    await Promise.all([loadSessions(), loadSurvey()]);
  });
});

document.querySelector("#import").addEventListener("submit", event => {
  event.preventDefault();
  run(event.submitter, async () => {
    const file = new FormData(event.currentTarget).get("file");
    const result = await request("/api/sessions/import", {
      method: "POST", headers: { "Content-Type": "text/csv" }, body: file
    });
    const preview = result.rejected.slice(0, 12).join(", ");
    const lines = preview ? ` Lignes ${preview}${result.rejected.length > 12 ? "…" : "."}` : "";
    document.querySelector("#import-result").textContent =
      `${result.imported} sessions importées, ${result.rejected.length} lignes rejetées.${lines}`;
    await Promise.all([loadSessions(), loadSurvey()]);
  });
});

surveyForm.addEventListener("submit", event => {
  event.preventDefault();
  run(event.submitter, loadSurvey);
});
olderButton.addEventListener("click", () => run(olderButton, () => loadSessions(nextSession)));
recentButton.addEventListener("click", () => run(recentButton, () => loadSessions()));
const forecastButton = document.querySelector("#forecast-refresh");
forecastButton.addEventListener("click", () => run(forecastButton, loadForecasts));

run(null, async () => {
  fillChoices("products", products);
  fillChoices("sightings", sightings);
  const today = new Date();
  today.setMinutes(today.getMinutes() - today.getTimezoneOffset());
  sessionForm.elements.date.value = today.toISOString().slice(0, 10);
  const [catalog, surfers] = await Promise.all([request("/api/spots"), request("/api/surfers")]);
  for (const spot of catalog) spots.set(spot.id, spot);
  fillOptions(sessionForm.elements.spotId, catalog, spotName);
  fillOptions(surveyForm.elements.spotId, catalog, spotName);
  fillOptions(sessionForm.elements.surferId, surfers, surfer => surfer.name);
  await Promise.all([loadSessions(), loadSurvey(), run(forecastButton, loadForecasts)]);
});
