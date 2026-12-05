"use strict";

addOptions($("region"), regions.map(region => [region, region]));
const annual = new Map(source.feeders.map(feeder => [feeder.feeder_id, measures([feeder], midpoint)]));
const hoursMax = Math.ceil(Math.max(...[...annual.values()].map(row => row.hours)) / 10) * 10;
const customersMax = Math.ceil(Math.max(...source.feeders.map(row => row.consumer_count)) / 500) * 500;
const metrics = { loss: ["Loss", "Loss", 100], payment: ["Payment", "Bills paid", 100], hours: ["Hours", "Outage hours", null] };
const names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const rowNodes = new Map();
let selected = "F29";
let animation = 0;
let progress = 0;
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");

function createRow(feeder) {
  const row = $("feeders").insertRow();
  const first = row.insertCell();
  const button = document.createElement("button");
  button.className = "feeder-button";
  button.textContent = feeder.feeder_name.replace(/ Feeder$/, "");
  button.addEventListener("click", () => {
    selected = feeder.feeder_id;
    render(false);
    if (matchMedia("(max-width: 960px)").matches) {
      $("selected-name").tabIndex = -1;
      $("selected-name").focus();
    }
  });
  const caption = document.createElement("span");
  caption.className = "cell-caption";
  caption.textContent = feeder.feeder_id + " · " + feeder.region;
  first.append(button, caption);
  for (let col = 0; col < 4; col++) {
    row.insertCell().innerHTML = '<span class="value"></span><div class="bar" aria-hidden="true"><span></span></div>';
  }
  return row;
}

function render(animate) {
  const expected = $("view").value === "expected";
  const scope = $("region").value;
  const search = $("search").value.trim().toLowerCase();
  const funding = $("funding").value;
  const visible = source.feeders.filter(feeder => {
    const id = feeder.feeder_id;
    const aliases = id === "F07" ? " heritage" : id === "F28" ? " new valley" : "";
    return (!scope || scope === feeder.region) &&
      (!funding || actionsById.has(id) === (funding === "yes")) &&
      (id + " " + feeder.feeder_name + aliases).toLowerCase().includes(search);
  });
  const visibleIds = new Set(visible.map(feeder => feeder.feeder_id));
  if (!visibleIds.has(selected)) selected = visible[0]?.feeder_id;
  for (const [id, row] of rowNodes) {
    if (visibleIds.has(id)) continue;
    row.remove();
    rowNodes.delete(id);
  }
  for (const [i, feeder] of visible.entries()) {
    const id = feeder.feeder_id;
    if (!rowNodes.has(id)) rowNodes.set(id, createRow(feeder));
    const row = rowNodes.get(id);
    if ($("feeders").children[i] !== row) $("feeders").insertBefore(row, $("feeders").children[i] || null);
    row.dataset.selected = String(selected === id);
    row.querySelector("button").setAttribute("aria-pressed", String(selected === id));
    const stats = annual.get(id);
    const prefix = expected ? "expected" : "current";
    const values = [stats[prefix + "Loss"], stats[prefix + "Payment"], stats[prefix + "Hours"], stats.customers];
    const scales = [1, 1, hoursMax, customersMax];
    values.forEach((value, col) => {
      row.cells[col + 1].querySelector(".value").textContent = col < 2 ? pct(value) : number(value, col === 2 ? 1 : 0);
      row.cells[col + 1].querySelector(".bar span").style.width = (value / scales[col] * 100) + "%";
    });
  }
  $("count").textContent = visible.length + " of " + source.feeders.length;
  $("empty").hidden = visible.length > 0;
  $("detail").hidden = !selected;
  $("selected-name").textContent = selected ? feederById.get(selected).feeder_name : "Select a feeder";
  $("selected-region").textContent = selected ? feederById.get(selected).region : "";
  if (!selected) return;
  const actions = actionsById.get(selected);
  $("decision").textContent = actions ? actions.map(action =>
    source.options[action.option].name + " targets " + reason(action.option, annual.get(selected)) + "."
  ).join(" ") : deferredReason(selected);
  updateHistory(expected, animate);
}

function updateHistory(expected, animate) {
  const [suffix, label] = metrics[$("metric").value];
  const values = monthlyById.get(selected).map(row => monthlyMeasures(row, midpoint));
  $("plot-key").textContent = expected ? "Dotted line · Current | Solid line · Expected midpoint" : "Solid line · Current";
  $("history").setAttribute("aria-label", label + " by month for " + feederById.get(selected).feeder_name);
  $("history-head").innerHTML = "<tr><th>Month</th><th>Current</th>" + (expected ? "<th>Expected</th>" : "") + "</tr>";
  const format = suffix === "Hours" ? value => number(value, 1) + " h" : pct;
  $("history-rows").innerHTML = values.map((row, i) => "<tr><th scope='row'>" + names[i] +
    "</th><td>" + format(row["current" + suffix]) + "</td>" +
    (expected ? "<td>" + format(row["expected" + suffix]) + "</td>" : "") + "</tr>").join("");
  cancelAnimationFrame(animation);
  const target = Number(expected);
  if (!animate || reducedMotion.matches) {
    progress = target;
    draw();
    return;
  }
  const start = performance.now(), from = progress;
  function step(time) {
    const amount = Math.min(1, (time - start) / 450);
    progress = from + (target - from) * amount;
    draw();
    if (amount < 1) animation = requestAnimationFrame(step);
  }
  animation = requestAnimationFrame(step);
}

function draw() {
  if (!selected) return;
  const canvas = $("history"), width = canvas.clientWidth, height = canvas.clientHeight;
  if (!width || !height) return;
  const dpr = devicePixelRatio || 1;
  canvas.width = Math.round(width * dpr);
  canvas.height = Math.round(height * dpr);
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);
  const [suffix, , percentScale] = metrics[$("metric").value];
  const points = monthlyById.get(selected).map(row => monthlyMeasures(row, midpoint));
  const baseline = points.map(row => row["current" + suffix]);
  const projected = points.map((row, i) => baseline[i] == null ? null :
    baseline[i] + progress * (row["expected" + suffix] - baseline[i]));
  const max = percentScale ? 1 : Math.max(10, Math.ceil(Math.max(...baseline) / 10) * 10);
  const left = 42, bottom = height - 25, top = 9, plotWidth = width - left - 17;
  const x = i => left + i / 11 * plotWidth;
  const y = value => bottom - value / max * (bottom - top);
  ctx.font = "11px Segoe UI, sans-serif";
  for (let i = 0; i <= 4; i++) {
    const value = i / 4 * max;
    const yPos = y(value);
    ctx.strokeStyle = "#e1e8df";
    ctx.beginPath(); ctx.moveTo(left, yPos); ctx.lineTo(width - 9, yPos); ctx.stroke();
    ctx.fillStyle = "#52665b";
    ctx.textAlign = "right";
    ctx.fillText(percentScale ? number(value * 100) + "%" : number(value, value % 1 ? 1 : 0), left - 6, yPos + 4);
  }
  ctx.textAlign = "center";
  for (const i of [0, 2, 4, 6, 8, 11]) ctx.fillText(names[i], x(i), height - 6);
  function line(values, color, dash, radius) {
    ctx.strokeStyle = ctx.fillStyle = color;
    ctx.lineWidth = 2;
    ctx.setLineDash(dash);
    ctx.beginPath();
    for (const [i, value] of values.entries()) {
      if (value == null) continue;
      if (i && values[i - 1] != null) ctx.lineTo(x(i), y(value));
      else ctx.moveTo(x(i), y(value));
    }
    ctx.stroke();
    ctx.setLineDash([]);
    for (const [i, value] of values.entries()) {
      if (value == null) continue;
      ctx.beginPath(); ctx.arc(x(i), y(value), radius, 0, 2 * Math.PI); ctx.fill();
    }
  }
  if (progress > 0) line(baseline, "#667b72", [4, 4], 1.5);
  line(projected, "#12634c", [], 2.6);
}

for (const id of ["region", "search", "funding"]) $(id).addEventListener("input", () => render(false));
$("view").addEventListener("change", () => render(true));
$("metric").addEventListener("change", () => updateHistory($("view").value === "expected", false));
new ResizeObserver(draw).observe($("history"));
render(false);
