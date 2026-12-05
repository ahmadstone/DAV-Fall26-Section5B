"""Audit the supplied CityLight ZIP and rebuild the analysis and browser data."""

import argparse
import csv
import io
import json
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.stats import rankdata, spearmanr

ROOT = Path(__file__).resolve().parent
MONTHS = [f"2025-{month:02}" for month in range(1, 13)]
REGIONS = ("Central", "Industrial", "Suburban", "Rural")
OPTIONS = {
    "cabling": {"name": "Anti-theft cabling", "cost": 12, "low": .30, "high": .50},
    "upgrade": {"name": "Transformer upgrade", "cost": 15, "low": .45, "high": .70},
    "smart": {"name": "Smart metering", "cost": 8, "low": .35, "high": .60},
    "community": {"name": "Community recovery programme", "cost": 3, "low": .10, "high": .25},
}
AUDIT = []


def log(source, row, rule, action, before, after):
    AUDIT.append(dict(source=source, csv_line=row, rule=rule, action=action,
                      before=str(before), after=str(after)))


def records(archive, source):
    """Yield original CSV line numbers and skip exact duplicate records."""
    with archive.open(source + ".csv") as raw:
        seen = {}
        for row, item in enumerate(csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig")), 2):
            key = tuple(item.values())
            if key in seen:
                log(source, row, "Exact duplicate", "Discard duplicate", item, f"Retained CSV line {seen[key]}")
                continue
            seen[key] = row
            yield row, item


def name_key(value):
    return re.sub(r"\s+(?:feeder|fdr)$", "", " ".join(value.lower().replace("-", " ").split()))


def parse_date(value):
    for fmt in ("%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M"):
        try:
            return datetime.strptime(value.strip(), fmt)
        except ValueError:
            continue
    return None


def clean(archive):
    feeders, names, notes = {}, {}, defaultdict(list)
    for line, item in records(archive, "feeder_register"):
        feeder = item["feeder_id"]
        original = item.pop("transformer_capacity")
        value, unit = original.split()
        item.update(consumer_count=int(item["consumer_count"]),
                    capacity_kva=float(value) * {"MVA": 1000, "kVA": 1}[unit])
        if unit == "MVA":
            log("feeder_register", line, "Capacity unit", "Convert to kVA", original, item["capacity_kva"])
        names[name_key(item["feeder_name"])] = feeder
        feeders[feeder] = item

    for line, item in records(archive, "field_notes"):
        feeder = names[name_key(item["feeder_name"])]
        notes[feeder].append({"date": item["date"], "note": item["note"]})
        match = re.match(r"Renamed to (.+) from ", item["note"])
        if match:
            names[name_key(match[1])] = feeder
            log("field_notes", line, "Documented rename", "Register alias", match[1], feeder)

    def identify(item, source, line):
        original = item["feeder_name"]
        feeder = names[name_key(original)]
        official = feeders[feeder]["feeder_name"]
        if original != official:
            log(source, line, "Feeder alias or formatting", "Link to register ID", original, f"{feeder} {official}")
        return feeder

    cells = {(f, m): dict(feeder_id=f, month=m, supplied_raw_kwh=None, supplied_corrected_kwh=None,
                          supplied_kwh=None, billed_kwh=None, pre_supplied_kwh=None, pre_billed_kwh=None,
                          peak_kw=None, loading=None, billed_rs=0, paid_rs=0, unknown_payment_billed_rs=0,
                          outage_hours=0., overload_hours=0., event_count=0, unknown_duration_events=0)
             for f in feeders for m in MONTHS}
    repeats = defaultdict(list)
    energy_keys, billing_keys, event_ids = set(), set(), set()
    for line, item in records(archive, "energy_records"):
        source = "energy_records"
        f, month = identify(item, source, line), item["month"]
        key = f, month
        assert key in cells and key not in energy_keys, (source, line, key)
        energy_keys.add(key)
        c = cells[key]
        factor = {"kWh": 1, "MWh": 1000}[item["energy_unit"]]
        load_factor = {"kW": 1, "MW": 1000}[item["load_unit"]]
        supply, billed, peak = (float(item[k]) * scale if item[k] else None for k, scale in
                                zip(("energy_supplied", "energy_billed", "peak_load"),
                                    (factor, factor, load_factor)))
        if factor != 1:
            log(source, line, "Energy unit", "Convert to kWh", (item["energy_supplied"], item["energy_billed"]),
                (supply, billed))
        if load_factor != 1:
            log(source, line, "Load unit", "Convert to kW", item["peak_load"], peak)
        c["supplied_raw_kwh"] = supply
        corrected = supply
        if feeders[f]["region"] == "Rural" and month >= "2025-09" and supply is not None:
            corrected = supply / 1.14
            log(source, line, "Memo meter bias", "Divide supplied kWh by 1.14", supply, corrected)
        c["supplied_corrected_kwh"] = corrected
        if peak is None or peak < 0:
            log(source, line, "Missing or invalid peak", "Leave loading unknown", peak, None)
        else:
            c.update(peak_kw=peak, loading=peak / (.9 * feeders[f]["capacity_kva"]))
            if c["loading"] > 1:
                log(source, line, "Peak exceeds estimated capacity", "Retain loading warning", peak, c["loading"])

        if supply is None or billed is None:
            issue = "Incomplete energy pair"
        elif supply <= 0 or billed < 0 or billed > supply:
            issue = "Impossible energy pair"
        elif f == "F15" and month == "2025-05":
            issue = "Field note confirms partial supply"
        else:
            issue = None
        if issue:
            log(source, line, issue, "Exclude pair from loss measures", (supply, billed), None)
        else:
            c.update(pre_supplied_kwh=supply, pre_billed_kwh=billed)
            if billed > corrected:
                log(source, line, "Billed exceeds corrected supply", "Exclude corrected pair", (corrected, billed), None)
            else:
                c.update(supplied_kwh=corrected, billed_kwh=billed)
                if 1 - billed / corrected >= .30:
                    log(source, line, "Loss of at least 30%", "Retain loss warning", (corrected, billed), 1 - billed / corrected)
        if supply is not None and billed is not None and peak is not None:
            repeats[(f, supply, billed, peak)].append((line, month))
        if f == "F13" and month == "2025-08":
            log(source, line, "Plant closed for maintenance", "Retain documented low demand", supply, supply)

    for values in repeats.values():
        if len(values) > 1:
            for line, month in values:
                log("energy_records", line, "Identical readings across different months",
                    "Retain and flag for field verification", month, [m for _, m in values])

    for line, item in records(archive, "billing_records"):
        source = "billing_records"
        f, month = identify(item, source, line), item["month"]
        raw_tariff = item["tariff_category"]
        tariff = {"dom.": "Domestic", "ind.": "Industrial"}.get(raw_tariff.lower(), raw_tariff.title())
        if tariff != raw_tariff:
            log(source, line, "Tariff name", "Standardize tariff", raw_tariff, tariff)
        key = f, month, tariff
        assert key not in billing_keys and (f, month) in cells, (source, line, key)
        billing_keys.add(key)
        c = cells[f, month]
        billed = int(item["amount_billed_rs"])
        paid = int(item["amount_paid_rs"]) if item["amount_paid_rs"] else None
        if billed <= 0 or paid is None or not 0 <= paid <= billed:
            log(source, line, "Missing or invalid payment pair", "Exclude pair from collection and recovery",
                (billed, paid), None)
            c["unknown_payment_billed_rs"] += max(0, billed)
        else:
            c["billed_rs"] += billed
            c["paid_rs"] += paid

    for line, item in records(archive, "outage_logs"):
        source = "outage_logs"
        f = identify(item, source, line)
        event = item["outage_id"]
        assert event not in event_ids, (source, line, event)
        event_ids.add(event)
        start = parse_date(item["start_time"])
        stop = parse_date(item["restoration_time"])
        for field, value in (("start_time", start), ("restoration_time", stop)):
            if value and "/" in item[field]:
                log(source, line, "Day-first timestamp", f"Parse {field} as DD/MM/YYYY", item[field], value)
        cause = item["reported_cause"].strip().capitalize()
        if cause != item["reported_cause"]:
            log(source, line, "Cause formatting", "Standardize reported cause", item["reported_cause"], cause)
        if not start or start.strftime("%Y-%m") not in MONTHS:
            log(source, line, "Invalid date or out of scope", "Exclude event", item["start_time"], None)
            continue
        c = cells[f, start.strftime("%Y-%m")]
        c["event_count"] += 1
        if stop is None or stop <= start:
            c["unknown_duration_events"] += 1
            log(source, line, "Missing or nonpositive outage duration", "Count event, exclude duration",
                (event, item["start_time"], item["restoration_time"]), None)
            continue
        hours = (stop - start).total_seconds() / 3600
        if hours >= 12:
            log(source, line, "Long positive outage", "Retain duration warning", event, hours)
        # Allocate logged event hours to the months in which they occurred.
        while start < stop and start.year == 2025:
            next_month = datetime(start.year + (start.month == 12), start.month % 12 + 1, 1)
            end = min(stop, next_month)
            c = cells[f, start.strftime("%Y-%m")]
            duration = (end - start).total_seconds() / 3600
            c["outage_hours"] += duration
            if cause == "Overload":
                c["overload_hours"] += duration
            start = end
    assert len(energy_keys) == len(cells)
    return pd.DataFrame(feeders.values()), pd.DataFrame(cells.values()).sort_values(["feeder_id", "month"]), notes


def annualize(feeders, monthly, before=False):
    m = monthly.copy()
    if before:
        m["supplied_kwh"], m["billed_kwh"] = m["pre_supplied_kwh"], m["pre_billed_kwh"]
    m["loss_kwh"] = m.supplied_kwh - m.billed_kwh
    a = m.groupby("feeder_id").agg(
        supplied_kwh=("supplied_kwh", "sum"), billed_kwh=("billed_kwh", "sum"),
        loss_kwh=("loss_kwh", "sum"), energy_months=("loss_kwh", "count"),
        billed_rs=("billed_rs", "sum"), paid_rs=("paid_rs", "sum"),
        unknown_payment_billed_rs=("unknown_payment_billed_rs", "sum"),
        outage_hours=("outage_hours", "sum"), overload_hours=("overload_hours", "sum"),
        event_count=("event_count", "sum"), unknown_duration_events=("unknown_duration_events", "sum"),
        peak_loading=("loading", "max"), mean_loading=("loading", "mean"),
        months_over_capacity=("loading", lambda s: (s > 1).sum()),
    ).join(feeders.set_index("feeder_id"))
    a["loss_rate"] = a.loss_kwh / a.supplied_kwh
    a["collection_rate"] = a.paid_rs / a.billed_rs
    a["unpaid_rs"] = a.billed_rs - a.paid_rs
    a["overload_customer_hours"] = a.overload_hours * a.consumer_count
    a["customer_hours"] = a.outage_hours * a.consumer_count
    halves = m.assign(half=np.where(m.month < "2025-07", 1, 2)).groupby(["feeder_id", "half"])[
        ["loss_kwh", "supplied_kwh"]].sum()
    half_rate = (halves.loss_kwh / halves.supplied_kwh).unstack()
    a["loss_change_pp"] = (half_rate[2] - half_rate[1]) * 100
    stress = pd.DataFrame({"loss": a.loss_rate, "payment": 1 - a.collection_rate,
                           "outage": a.outage_hours, "loading": a.peak_loading})
    a["priority"] = stress.rank(pct=True).mean(axis=1) * 100
    a["priority_rank"] = a.priority.rank(method="min", ascending=False).astype(int)
    a["main_pressure"] = stress.rank(pct=True).idxmax(axis=1)
    return a.reset_index()


def optimize(annual, budget, cover_regions, balanced):
    """Exact binary optimization. Each candidate is one feeder and one intervention."""
    candidates, scores = [], []
    for row in annual.itertuples():
        for option, details in OPTIONS.items():
            midpoint = (details["low"] + details["high"]) / 2
            shares = {
                "cabling": .25 * row.loss_kwh / annual.loss_kwh.sum(),
                "upgrade": .40 * row.overload_customer_hours / annual.overload_customer_hours.sum(),
                "smart": .35 * row.unpaid_rs / annual.unpaid_rs.sum(),
                "community": .35 * row.unpaid_rs / annual.unpaid_rs.sum(),
            }
            if not balanced and option in ("cabling", "upgrade"):
                continue
            candidates.append(dict(feeder_id=row.feeder_id, region=row.region, option=option, cost=details["cost"]))
            scores.append(midpoint * (shares[option] if balanced else row.unpaid_rs / annual.unpaid_rs.sum()))
    rows, lower, upper = [], [], []

    def constrain(weights, low, high):
        rows.append(weights)
        lower.append(low)
        upper.append(high)

    constrain([c["cost"] for c in candidates], 0, budget)
    for f in annual.feeder_id:
        constrain([int(c["feeder_id"] == f and c["option"] in ("smart", "community"))
                   for c in candidates], 0, 1)
    if cover_regions:
        for region in REGIONS:
            constrain([int(c["region"] == region) for c in candidates], 1, np.inf)
    if balanced:
        for family in (("cabling",), ("upgrade",), ("smart", "community")):
            constrain([int(c["option"] in family) for c in candidates], 1, np.inf)
    fit = milp(-np.array(scores), integrality=np.ones(len(scores)), bounds=Bounds(0, 1),
               constraints=LinearConstraint(rows, lower, upper), options={"mip_rel_gap": 0})
    assert fit.success, fit.message
    result = [c for c, chosen in zip(candidates, fit.x) if chosen > .5]
    assert sum(c["cost"] for c in result) <= budget
    assert not cover_regions or {c["region"] for c in result} == set(REGIONS)
    return result


def evaluate(annual, plan):
    a = annual.set_index("feeder_id")
    cost = sum(c["cost"] for c in plan)
    results = {}
    for label, position in (("low", 0), ("mid", .5), ("high", 1)):
        cash = kwh = hours = customer_hours = 0.
        for c in plan:
            row = a.loc[c["feeder_id"]]
            option = c["option"]
            limits = OPTIONS[option]
            rate = limits["low"] + position * (limits["high"] - limits["low"])
            if option == "cabling":
                kwh += row.loss_kwh * rate
            elif option == "upgrade":
                hours += row.overload_hours * rate
                customer_hours += row.overload_customer_hours * rate
            else:
                cash += row.unpaid_rs * rate
        results[label] = dict(cash_rs=cash, saved_kwh=kwh, saved_hours=hours,
                              saved_customer_hours=customer_hours,
                              payback_years=cost * 1e6 / cash if cash else None)
    return results


def tests(annual):
    """One row per feeder. Check pooled ranks and a within-region permutation sensitivity."""
    rng = np.random.default_rng(2548)
    groups = [np.flatnonzero(annual.region == region) for region in REGIONS]
    results = []
    for label, x, y in (("Peak loading vs total outage hours", annual.peak_loading, annual.outage_hours),
                        ("Energy loss vs nonpayment rates", annual.loss_rate, 1 - annual.collection_rate)):
        test = spearmanr(x, y)
        rx, ry = rankdata(x), rankdata(y)
        for group in groups:
            rx[group] -= rx[group].mean()
            ry[group] -= ry[group].mean()
        denominator = np.linalg.norm(rx) * np.linalg.norm(ry)
        observed = np.dot(rx, ry) / denominator
        extreme = 1
        for _ in range(9999):
            permuted = ry.copy()
            for group in groups:
                permuted[group] = rng.permutation(ry[group])
            extreme += abs(np.dot(rx, permuted) / denominator) >= abs(observed) - 1e-12
        results.append(dict(label=label, n=len(annual), rho=float(test.statistic), p=float(test.pvalue),
                            within_region_r=observed, within_region_p=extreme / 10000))
    order = sorted(results, key=lambda r: r["p"])
    order[0]["holm_p"] = min(1., 2 * order[0]["p"])
    order[1]["holm_p"] = max(order[0]["holm_p"], order[1]["p"])
    return results


def summarize(annual):
    groups = []
    for label, part in [("Company", annual), *annual.groupby("region")]:
        low, high = part.loc[part.loss_rate.idxmin()], part.loc[part.loss_rate.idxmax()]
        groups.append(dict(region=label, supplied_kwh=part.supplied_kwh.sum(), loss_kwh=part.loss_kwh.sum(),
                           loss_rate=part.loss_kwh.sum() / part.supplied_kwh.sum(),
                           unweighted_loss=part.loss_rate.mean(), payment=part.paid_rs.sum() / part.billed_rs.sum(),
                           unpaid_rs=int(part.unpaid_rs.sum()), outage_hours=part.outage_hours.sum(),
                           low=low.feeder_id, low_rate=low.loss_rate, high=high.feeder_id, high_rate=high.loss_rate))
    return groups


def export(archive_path):
    AUDIT.clear()
    with ZipFile(archive_path) as archive:
        feeders, monthly, notes = clean(archive)
    before, after = annualize(feeders, monthly, before=True), annualize(feeders, monthly)
    plans = {}
    for key, data, budget, cover, balanced in (
        ("original", before, 100, False, True), ("original_cash", before, 100, False, False),
        ("revised", after, 70, True, True), ("cash", after, 70, True, False),
        ("budget_only", before, 70, True, True),
    ):
        selected = optimize(data, budget, cover, balanced)
        plans[key] = dict(actions=selected, cost=sum(c["cost"] for c in selected), outcomes=evaluate(data, selected))
    metadata = dict(options=OPTIONS, before=summarize(before), after=summarize(after),
                    tests=tests(after), plans=plans, notes=dict(notes))
    audit = pd.DataFrame(AUDIT).sort_values(["source", "csv_line", "rule"])
    audit_summary = (audit.groupby(["source", "rule", "action"]).csv_line.nunique()
                     .rename("affected_rows").reset_index())
    output = ROOT / "data"
    output.mkdir(exist_ok=True)
    for name, table in (("feeders", feeders), ("monthly", monthly), ("annual_corrected", after),
                        ("annual_before_memo", before), ("audit", audit), ("audit_summary", audit_summary)):
        table.to_csv(output / (name + ".csv"), index=False)
    actions = pd.DataFrame(plans["revised"]["actions"])
    actions.to_csv(output / "investments.csv", index=False)
    # Explicit SQLite relationships mirror the three tables used by the BI report.
    with sqlite3.connect(output / "citylight.sqlite") as db:
        db.executescript("""
            DROP TABLE IF EXISTS investments;
            DROP TABLE IF EXISTS monthly;
            DROP TABLE IF EXISTS feeders;
            CREATE TABLE feeders (feeder_id TEXT PRIMARY KEY, feeder_name TEXT, region TEXT,
                consumer_types TEXT, consumer_count INTEGER, capacity_kva REAL);
            CREATE TABLE monthly (feeder_id TEXT REFERENCES feeders, month TEXT,
                supplied_raw_kwh REAL, supplied_corrected_kwh REAL, supplied_kwh REAL, billed_kwh REAL,
                pre_supplied_kwh REAL, pre_billed_kwh REAL, peak_kw REAL, loading REAL, billed_rs INTEGER,
                paid_rs INTEGER, unknown_payment_billed_rs INTEGER, outage_hours REAL, overload_hours REAL,
                event_count INTEGER, unknown_duration_events INTEGER, PRIMARY KEY (feeder_id, month));
            CREATE TABLE investments (feeder_id TEXT REFERENCES feeders, region TEXT, option TEXT, cost INTEGER,
                PRIMARY KEY (feeder_id, option));
        """)
        for name, table in (("feeders", feeders), ("monthly", monthly), ("investments", actions)):
            table.to_sql(name, db, if_exists="append", index=False)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    (output / "results.json").write_text(json.dumps(metadata, indent=2, allow_nan=False), encoding="utf-8")
    model = dict(feeders=json.loads(feeders.to_json(orient="records")),
                 monthly=json.loads(monthly.to_json(orient="records", double_precision=14)),
                 diagnostics=json.loads(after[["feeder_id", "priority", "priority_rank", "main_pressure",
                                               "loss_change_pp"]].to_json(orient="records")),
                 options=OPTIONS, investments=plans["revised"]["actions"])
    (ROOT / "web" / "data.js").write_text("window.CITYLIGHT = " + json.dumps(model) + ";\n", encoding="utf-8")
    print(f"Exported {len(feeders)} feeders, {len(monthly)} feeder-months, {len(audit)} audit entries.")
    for key, plan in plans.items():
        print(key, plan["cost"], [(r["feeder_id"], r["option"]) for r in plan["actions"]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path, default=ROOT.parent / "CityLight_student_data.zip")
    export(parser.parse_args().archive)
