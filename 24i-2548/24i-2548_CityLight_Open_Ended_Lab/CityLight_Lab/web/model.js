"use strict";

const source = window.CITYLIGHT;
const regions = [...new Set(source.feeders.map(row => row.region))];
const feederById = new Map(source.feeders.map(row => [row.feeder_id, row]));
const monthlyById = Map.groupBy(source.monthly, row => row.feeder_id);
const actionsById = Map.groupBy(source.investments, row => row.feeder_id);
const diagnosticsById = new Map(source.diagnostics.map(row => [row.feeder_id, row]));
const optionEntries = Object.entries(source.options);
const $ = id => document.getElementById(id);
const number = (value, digits = 0) => value.toLocaleString("en", {
  minimumFractionDigits: digits, maximumFractionDigits: digits
});
const pct = value => value == null ? "—" : number(value * 100, 2) + "%";
const millions = value => "Rs " + number(value / 1e6, 2) + "m";
const scopedFeeders = (region, id) => source.feeders.filter(
  row => (!region || row.region === region) && (!id || row.feeder_id === id)
);
const scenario = position => Object.fromEntries(optionEntries.map(
  ([key, value]) => [key, value.low + position * (value.high - value.low)]
));
const midpoint = scenario(.5);

function addOptions(select, rows) {
  rows.forEach(([value, label]) => select.add(new Option(label, value)));
}

function monthlyMeasures(row, rates) {
  const actions = actionsById.get(row.feeder_id) || [];
  const enabled = key => actions.some(action => action.option === key) ? rates[key] : 0;
  const loss = row.supplied_kwh == null ? null : row.supplied_kwh - row.billed_kwh;
  const cash = (row.billed_rs - row.paid_rs) * (enabled("smart") + enabled("community"));
  const savedHours = row.overload_hours * enabled("upgrade");
  return {
    loss, cash, savedHours, savedEnergy: loss * enabled("cabling"),
    currentLoss: loss == null ? null : loss / row.supplied_kwh,
    expectedLoss: loss == null ? null : loss * (1 - enabled("cabling")) / row.supplied_kwh,
    currentPayment: row.billed_rs ? row.paid_rs / row.billed_rs : null,
    expectedPayment: row.billed_rs ? (row.paid_rs + cash) / row.billed_rs : null,
    currentHours: row.outage_hours, expectedHours: row.outage_hours - savedHours
  };
}

function measures(feeders, rates) {
  const result = {
    supplied: 0, lost: 0, billed: 0, paid: 0, hours: 0, overload: 0, customerHours: 0,
    customers: 0, cash: 0, savedHours: 0, savedCustomerHours: 0, savedEnergy: 0,
    cost: 0, energyMonths: 0, unknownOutages: 0, unknownBilling: 0
  };
  for (const feeder of feeders) {
    const id = feeder.feeder_id;
    result.customers += feeder.consumer_count;
    for (const action of actionsById.get(id) || []) result.cost += action.cost;
    for (const row of monthlyById.get(id)) {
      const model = monthlyMeasures(row, rates);
      result.supplied += row.supplied_kwh ?? 0;
      result.lost += model.loss ?? 0;
      result.billed += row.billed_rs;
      result.paid += row.paid_rs;
      result.hours += row.outage_hours;
      result.overload += row.overload_hours;
      result.customerHours += row.outage_hours * feeder.consumer_count;
      result.cash += model.cash;
      result.savedHours += model.savedHours;
      result.savedCustomerHours += model.savedHours * feeder.consumer_count;
      result.savedEnergy += model.savedEnergy;
      result.energyMonths += Number(model.loss !== null);
      result.unknownOutages += row.unknown_duration_events;
      result.unknownBilling += row.unknown_payment_billed_rs;
    }
  }
  const ratio = (value, total) => total > 0 ? value / total : null;
  return Object.assign(result, {
    currentLoss: ratio(result.lost, result.supplied),
    expectedLoss: ratio(result.lost - result.savedEnergy, result.supplied),
    currentPayment: ratio(result.paid, result.billed),
    expectedPayment: ratio(result.paid + result.cash, result.billed),
    currentHours: result.hours, expectedHours: result.hours - result.savedHours,
    currentWeighted: ratio(result.customerHours, result.customers),
    expectedWeighted: ratio(result.customerHours - result.savedCustomerHours, result.customers),
    payback: ratio(result.cost * 1e6, result.cash)
  });
}

function reason(option, baseline) {
  if (option === "cabling") return number(baseline.lost / 1000, 0) + " MWh of measured unbilled energy";
  if (option === "upgrade") return number(baseline.overload, 1) + " overload hours across " + number(baseline.customers) + " connected customers";
  return millions(baseline.billed - baseline.paid) + " in known unpaid bills";
}

function deferredReason(id) {
  if (id === "F40") return "Mango Grove’s upgrade was dropped when the budget fell. The two funded upgrades cover more estimated customer hours per rupee. Its long outages remain a concern.";
  if (id === "F35") return "Brick Kiln recorded the most outage hours. The two funded upgrades cover more estimated customer hours per rupee because they serve larger groups. Brick Kiln still needs a reliability review.";
  return "The revised budget funds a mix of projects across four regions. Other projects offered more estimated benefit for the available budget. This feeder’s results remain part of the review.";
}
