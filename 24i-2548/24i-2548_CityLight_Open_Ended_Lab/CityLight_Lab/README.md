# CityLight open-ended lab

Muhammad Ahmad · 24i-2548

## Open the deliverables

- Open `web/board.html` in current Chrome or Edge for the board report. Click a region and then a feeder. Use Low, Midpoint, High, or the individual sliders to vary effectiveness.
- Open `web/index.html` for the public explorer. Select a feeder from the comparison table and use the monthly metric or Current / Expected control. Both pages run locally and offline.
- Read `CityLight_Report.docx`, `Board_Recommendation.docx`, `Decision_Log.md` and `Workflow.png`.
- The trusted dataset is `data/citylight.sqlite` or the equivalent `feeders.csv`, `monthly.csv` and `investments.csv`. Join the two many-side tables through `feeders.feeder_id`. Aggregate facts and actions independently before combining them to avoid multiplication.

## Rebuild the analysis

With the lab's supplied `CityLight_student_data.zip` in the parent folder, run from this folder:

```powershell
python -m pip install -r requirements.txt
python analysis.py
```

Optionally pass another path to the same source archive as the first argument. The script rewrites the data exports and browser model. Delivered Word files are the report snapshot for the supplied data. Update their narrative if the inputs or planning assumptions change.

## Data guide

| File | Grain and purpose |
| --- | --- |
| feeders.csv | One row per ID. Region, registered name, customer count, mix and capacity in kVA. |
| monthly.csv | One row per feeder and month. Raw-unit-normalized supply, corrected supply, valid paired energy and pre-correction pairs, kW, loading fraction, matched billing in rupees, and logged event hours and counts. A blank energy pair means unknown for the KPI. |
| investments.csv | One row per funded action with cost in Rs million. |
| annual_corrected.csv / annual_before_memo.csv | One row per feeder. Annual feature values, priority, and the baseline used for each plan. Rates and loading are fractions. `loss_change_pp` is in percentage points. |
| audit.csv / audit_summary.csv | Original CSV line references, rules, actions and before/after values. Counts by rule may overlap. |
| results.json | Regional summaries, statistical tests, field notes and original, revised, cash-first and correction sensitivity portfolios. |
| citylight.sqlite | The feeder dimension and monthly and investment tables with key constraints. |

The Web UI uses the same three related tables exported into `web/data.js`. `web/model.js` calculates measures under the current filter and scenario. `web/board.js` controls drill-down and assumptions. `web/public.js` controls row creation, updates and removal, chart selection, and animation.
