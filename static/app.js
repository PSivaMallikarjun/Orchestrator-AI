const palette = {
  Water: "#32c4da",
  Structure: "#9b8cff",
  "Controls (read-only)": "#f2b65d",
  Generation: "#5fd1a5",
  Environment: "#82c98b",
};

let overview;

const formatNumber = (value, digits = 1) =>
  new Intl.NumberFormat(undefined, { maximumFractionDigits: digits }).format(value);

function renderMetrics(metrics) {
  const grid = document.querySelector("#metric-grid");
  grid.replaceChildren();
  for (const metric of metrics) {
    const card = document.createElement("article");
    card.className = "metric-card";
    card.style.setProperty("--metric-color", palette[metric.group] || "#32c4da");
    card.innerHTML = `
      <div class="metric-top"><span class="metric-group"></span><span class="trend-chip"></span></div>
      <p class="metric-label"></p>
      <div class="metric-value"><strong></strong><span class="metric-unit"></span></div>
      <p class="metric-change"></p>`;
    card.querySelector(".metric-group").textContent = metric.group;
    card.querySelector(".trend-chip").textContent = metric.trend;
    card.querySelector(".metric-label").textContent = metric.label;
    card.querySelector(".metric-value strong").textContent = formatNumber(metric.current, 2);
    card.querySelector(".metric-unit").textContent = metric.unit;
    const sign = metric.change_24h > 0 ? "+" : "";
    card.querySelector(".metric-change").textContent =
      `${sign}${formatNumber(metric.change_24h, 3)} ${metric.unit} over sample window`;
    grid.append(card);
  }
}

function renderChart(metric) {
  const host = document.querySelector("#chart");
  host.replaceChildren();
  if (!metric || metric.series.length < 2) {
    host.textContent = "No trend samples available.";
    return;
  }
  const width = 780;
  const height = 260;
  const padding = { top: 20, right: 20, bottom: 34, left: 54 };
  const values = metric.series.map((point) => point.value);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const spread = max - min || 1;
  const x = (index) => padding.left + index * (width - padding.left - padding.right) / (values.length - 1);
  const y = (value) => padding.top + (max - value) * (height - padding.top - padding.bottom) / spread;
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.setAttribute("role", "presentation");
  for (let tick = 0; tick <= 4; tick += 1) {
    const tickY = padding.top + tick * (height - padding.top - padding.bottom) / 4;
    const line = document.createElementNS(svg.namespaceURI, "line");
    line.setAttribute("x1", padding.left);
    line.setAttribute("x2", width - padding.right);
    line.setAttribute("y1", tickY);
    line.setAttribute("y2", tickY);
    line.setAttribute("class", "grid-line");
    svg.append(line);
    const label = document.createElementNS(svg.namespaceURI, "text");
    label.setAttribute("x", padding.left - 10);
    label.setAttribute("y", tickY + 4);
    label.setAttribute("text-anchor", "end");
    label.setAttribute("class", "axis-label");
    label.textContent = formatNumber(max - tick * spread / 4, 2);
    svg.append(label);
  }
  const path = document.createElementNS(svg.namespaceURI, "path");
  path.setAttribute("d", values.map((value, index) => `${index ? "L" : "M"} ${x(index)} ${y(value)}`).join(" "));
  path.setAttribute("class", "trend-line");
  path.style.setProperty("--line-color", palette[metric.group] || "#32c4da");
  svg.append(path);

  for (const index of [0, values.length - 1]) {
    const point = metric.series[index];
    const circle = document.createElementNS(svg.namespaceURI, "circle");
    circle.setAttribute("cx", x(index));
    circle.setAttribute("cy", y(point.value));
    circle.setAttribute("r", "4");
    circle.setAttribute("class", "trend-point");
    circle.style.setProperty("--line-color", palette[metric.group] || "#32c4da");
    svg.append(circle);
  }
  const start = document.createElementNS(svg.namespaceURI, "text");
  start.setAttribute("x", padding.left);
  start.setAttribute("y", height - 8);
  start.setAttribute("class", "axis-label");
  start.textContent = new Date(metric.series[0].time).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  svg.append(start);
  const end = document.createElementNS(svg.namespaceURI, "text");
  end.setAttribute("x", width - padding.right);
  end.setAttribute("y", height - 8);
  end.setAttribute("text-anchor", "end");
  end.setAttribute("class", "axis-label");
  end.textContent = new Date(metric.series.at(-1).time).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  svg.append(end);
  host.append(svg);
  document.querySelector("#chart-range").textContent =
    `${metric.label} · ${metric.unit} · ${formatNumber(min, 2)} – ${formatNumber(max, 2)}`;
}

function appendListItem(container, title, detail, tag) {
  const row = document.createElement("div");
  row.className = "list-item";
  const copy = document.createElement("div");
  const heading = document.createElement("strong");
  heading.textContent = title;
  const description = document.createElement("p");
  description.textContent = detail;
  copy.append(heading, description);
  row.append(copy);
  if (tag) {
    const badge = document.createElement("span");
    badge.className = "list-tag";
    badge.textContent = tag;
    row.append(badge);
  }
  container.append(row);
}

function renderEvents(events) {
  const container = document.querySelector("#control-events");
  container.replaceChildren();
  if (!events.length) {
    appendListItem(container, "No simulated requests yet", "Try the form above to record an in-memory demo event.", "idle");
    return;
  }
  for (const event of events) {
    appendListItem(
      container,
      `${event.channel}: ${formatNumber(event.previous_demo_value)} → ${formatNumber(event.requested_demo_value)}`,
      `${new Date(event.time).toLocaleTimeString()} · ${event.result}`,
      "not sent",
    );
  }
}

function renderControlState(controls) {
  document.querySelector("#control-state").textContent =
    `Current demo state · Gate: ${formatNumber(controls.gate_position_pct)}% · ` +
    `Turbine load: ${formatNumber(controls.turbine_load_pct)}%`;
}

function renderOverview(data) {
  overview = data;
  document.querySelector("#safety-notice").textContent = data.safety_notice;
  document.querySelector("#updated-at").textContent =
    `Sample time: ${new Date(data.generated_at).toLocaleString()}`;
  renderMetrics(data.metrics);

  const selector = document.querySelector("#metric-select");
  const ruleMetric = document.querySelector("#rule-metric");
  selector.replaceChildren();
  ruleMetric.replaceChildren();
  for (const metric of data.metrics) {
    for (const target of [selector, ruleMetric]) {
      const option = document.createElement("option");
      option.value = metric.key;
      option.textContent = `${metric.label} (${metric.unit})`;
      target.append(option);
    }
  }
  selector.addEventListener("change", () =>
    renderChart(data.metrics.find((metric) => metric.key === selector.value)));
  renderChart(data.metrics[0]);

  const observations = document.querySelector("#observations");
  observations.replaceChildren();
  for (const item of data.observations) appendListItem(observations, item.title, item.detail, item.kind);

  const maintenance = document.querySelector("#maintenance");
  maintenance.replaceChildren();
  for (const item of data.maintenance) {
    appendListItem(maintenance, item.asset, `${item.task} · due in ${item.due_in_days} days`, item.status);
  }

  const cameras = document.querySelector("#camera-events");
  cameras.replaceChildren();
  for (const item of data.camera_events) {
    appendListItem(
      cameras,
      item.event,
      `${item.camera} · ${new Date(item.time).toLocaleTimeString()}`,
      item.status,
    );
  }
  document.querySelector("#control-boundary").textContent = data.control_boundary;
  renderControlState(data.simulation.controls);
  renderEvents(data.simulation.events);
}

async function submitSimulatedControl(event) {
  event.preventDefault();
  const result = document.querySelector("#control-result");
  const channel = document.querySelector("#control-channel").value;
  const value = Number(document.querySelector("#control-value").value);
  result.textContent = "Recording simulated request…";
  try {
    const response = await fetch("/api/simulation/commands", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ channel, value }),
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || `Local API returned ${response.status}`);
    result.textContent = payload.message;
    const overviewResponse = await fetch("/api/overview", { cache: "no-store" });
    if (!overviewResponse.ok) throw new Error(`Local API returned ${overviewResponse.status}`);
    const freshData = await overviewResponse.json();
    renderControlState(freshData.simulation.controls);
    renderEvents(freshData.simulation.events);
  } catch (error) {
    result.textContent = `Simulation request failed: ${error.message}`;
  }
}

function evaluateDemoRule(event) {
  event.preventDefault();
  const metric = overview.metrics.find((item) => item.key === document.querySelector("#rule-metric").value);
  const direction = document.querySelector("#rule-direction").value;
  const threshold = Number(document.querySelector("#rule-value").value);
  const output = document.querySelector("#rule-result");
  if (!Number.isFinite(threshold)) {
    output.textContent = "Enter a finite demo value.";
    return;
  }
  const matched = direction === "above" ? metric.current > threshold : metric.current < threshold;
  output.textContent =
    `Synthetic-only comparison: ${metric.label} is ${formatNumber(metric.current, 2)} ${metric.unit}; ` +
    `the demo rule ${matched ? "matched" : "did not match"}. This is not a site alarm.`;
}

async function loadDashboard() {
  const status = document.querySelector("#connection-status");
  try {
    const response = await fetch("/api/overview", { cache: "no-store" });
    if (!response.ok) throw new Error(`Local API returned ${response.status}`);
    renderOverview(await response.json());
    status.textContent = "Local simulation connected";
    status.parentElement.classList.add("connected");
  } catch (error) {
    status.textContent = "Local simulation unavailable";
    document.querySelector("#safety-notice").textContent =
      `Could not load local demo data: ${error.message}`;
  }
}

document.querySelector("#control-form").addEventListener("submit", submitSimulatedControl);
document.querySelector("#rule-form").addEventListener("submit", evaluateDemoRule);
loadDashboard();
