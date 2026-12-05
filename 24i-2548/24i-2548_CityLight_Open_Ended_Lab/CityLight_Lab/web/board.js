"use strict";

addOptions($("region"), regions.map(region => [region, region]));
let rates = { ...midpoint };
const baseline = measures(source.feeders, midpoint);
const available = 70;
const hours = value => number(value, 1) + " h";
const duration = value => value == null ? "—" : number(value, 2) + " yr";
const mwh = value => number(value / 1000, 1) + " MWh";
const link = (label, data, value) => '<button type="button" class="feeder-button" data-' +
  data + '="' + value + '">' + label + '</button>';
$("headline").textContent = pct(baseline.currentLoss) + " of measured energy went unbilled, " +
  millions(baseline.billed - baseline.paid) + " remains unpaid in matched records, and outages total " +
  hours(baseline.hours) + ". The Rs " + available + "m plan funds projects in all four regions.";

function populateFeeders() {
  $("feeder").replaceChildren(new Option("All feeders", ""));
  addOptions($("feeder"), scopedFeeders($("region").value).map(
    feeder => [feeder.feeder_id, feeder.feeder_name + " · " + feeder.feeder_id]
  ));
}

for (const [key, option] of optionEntries) {
  const label = document.createElement("label");
  const slider = document.createElement("input");
  const output = document.createElement("output");
  slider.type = "range";
  slider.id = key + "-rate";
  slider.min = option.low * 100;
  slider.max = option.high * 100;
  slider.step = .5;
  output.id = key + "-value";
  output.htmlFor = slider.id;
  label.append(option.name, output, slider);
  $("assumptions").append(label);
  slider.addEventListener("input", () => {
    rates[key] = Number(slider.value) / 100;
    render();
  });
}

function render() {
  const region = $("region").value, id = $("feeder").value;
  const feeders = scopedFeeders(region, id);
  const scope = id ? feederById.get(id).feeder_name : region || "Company-wide";
  const totals = measures(feeders, rates);
  $("scope").textContent = scope + " · " + feeders.length + (id ? " feeder" : " feeders") +
    " · " + number(totals.customers) + " connected customers";
  for (const [key] of optionEntries) {
    $(key + "-rate").value = rates[key] * 100;
    $(key + "-value").value = number(rates[key] * 100, 1) + "%";
  }
  document.querySelectorAll("[data-preset]").forEach(button => {
    const preset = scenario(Number(button.dataset.preset));
    button.setAttribute("aria-pressed", String(optionEntries.every(([key]) =>
      Math.abs(preset[key] - rates[key]) < 1e-8)));
  });
  const beforeAfter = (label, current, expected, format) =>
    [label, format(expected), "Current " + format(current)];
  const cards = [
    beforeAfter("Energy loss rate", totals.currentLoss, totals.expectedLoss, pct),
    beforeAfter("Payment collection", totals.currentPayment, totals.expectedPayment, pct),
    beforeAfter("Logged outage hours", totals.currentHours, totals.expectedHours, hours),
    beforeAfter("Customer-weighted outage", totals.currentWeighted, totals.expectedWeighted, hours),
    ["Indicative payback", duration(totals.payback), millions(totals.cash) + " modelled annual recovery"]
  ];
  $("metrics").innerHTML = cards.map(([title, value, description]) =>
    '<div class="metric"><span class="muted">' + title + "</span><b>" + value +
    '</b><span class="muted">' + description + "</span></div>"
  ).join("");

  $("drill-title").textContent = id ? "Feeder evidence" : region ? "Feeder comparison" : "Regional breakdown";
  if (id) {
    const d = diagnosticsById.get(id);
    const readings = monthlyById.get(id);
    const peak = Math.max(...readings.map(row => row.loading ?? 0));
    const rows = [
      ["Baseline known unpaid bills", millions(totals.billed - totals.paid)],
      ["Baseline overload outage hours", hours(totals.overload)],
      ["Peak loading at assumed power factor 0.9", pct(peak)],
      ["Loss rate change from first to second half", number(d.loss_change_pp, 2) + " pp"],
      ["Priority rank and score", "#" + d.priority_rank + " · " + number(d.priority, 2) + " / 100"]
    ];
    $("drill-head").innerHTML = "<tr><th>Measure</th><th>Value</th></tr>";
    $("drill").innerHTML = rows.map(([label, value]) => "<tr><td>" + label + "</td><td>" + value + "</td></tr>").join("");
  } else {
    $("drill-head").innerHTML = "<tr><th>" + (region ? "Feeder" : "Region") +
      "</th><th>Loss now → expected</th><th>Paid now → expected</th><th>Hours now → expected</th><th>Spend</th></tr>";
    const groups = region ? feeders.map(feeder => [
      link(feeder.feeder_name, "feeder", feeder.feeder_id), [feeder]
    ]) : regions.map(name => [link(name, "region", name), scopedFeeders(name)]);
    $("drill").innerHTML = groups.map(([label, rows]) => {
      const s = measures(rows, rates);
      return "<tr><td>" + label + "</td><td>" + pct(s.currentLoss) + " → " + pct(s.expectedLoss) +
        "</td><td>" + pct(s.currentPayment) + " → " + pct(s.expectedPayment) +
        "</td><td>" + number(s.hours, 1) + " → " + number(s.expectedHours, 1) +
        "</td><td>Rs " + s.cost + "m</td></tr>";
    }).join("");
  }
  $("scope-note").textContent = "Coverage in this view · " + totals.energyMonths + "/" + feeders.length * 12 +
    " usable energy months · " + totals.unknownOutages + " events without valid durations · " +
    millions(totals.unknownBilling) + " of bills with unknown payments.";

  const actions = feeders.flatMap(feeder => actionsById.get(feeder.feeder_id) || []);
  $("actions").innerHTML = actions.length ? actions.map(action => {
    const f = feederById.get(action.feeder_id), b = measures([f], rates);
    const effect = action.option === "cabling" ? mwh(b.savedEnergy) :
      action.option === "upgrade" ? hours(b.savedHours) : millions(b.cash);
    return "<tr><td>" + link(f.feeder_name, "feeder", f.feeder_id) + "</td><td>" +
      source.options[action.option].name + "</td><td>Rs " + action.cost + "m</td><td>" +
      reason(action.option, b) + "</td><td>" + effect + "</td></tr>";
  }).join("") : "<tr><td colspan='5'>" + deferredReason(id) + "</td></tr>";
  $("spend").textContent = "Rs " + totals.cost + "m" + (!region && !id ? " / Rs " + available + "m available" : " in this view");
  $("benefits").textContent = "Expected gains · " + millions(totals.cash) + " cash recovered · " +
    mwh(totals.savedEnergy) + " less unbilled energy · " + hours(totals.savedHours) + " fewer feeder outage hours · " +
    number(totals.savedCustomerHours) + " estimated customer-hours avoided.";
}

$("region").addEventListener("change", () => { populateFeeders(); render(); });
$("feeder").addEventListener("change", render);
document.querySelector(".presets").addEventListener("click", event => {
  const button = event.target.closest("button[data-preset]");
  if (!button) return;
  rates = scenario(Number(button.dataset.preset));
  render();
});

function handleDrillClick(event) {
  const button = event.target.closest("button");
  if (!button) return;
  const { region, feeder } = button.dataset;
  if (region) {
    $("region").value = region;
    populateFeeders();
    $("feeder").focus();
  } else if (feeder) {
    $("region").value = feederById.get(feeder).region;
    populateFeeders();
    $("feeder").value = feeder;
    $("feeder").focus();
  }
  render();
}
$("drill").addEventListener("click", handleDrillClick);
$("actions").addEventListener("click", handleDrillClick);
populateFeeders();
render();
