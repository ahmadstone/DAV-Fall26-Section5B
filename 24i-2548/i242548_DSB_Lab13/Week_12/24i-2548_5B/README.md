# Lab 13 local submission files

Muhammad Ahmad | 24i-2548 | Section 5B

## Open and review

Open dashboard.html directly in a browser. All data and chart libraries are included locally; no server or internet is required. The page includes the raw-data audit, Tasks 2 to 5 charts, and Task 6 controls and tables. Answers.md contains the written responses.

## Vega Editor

Import each task*.vl.json in Vega-Lite mode at https://vega.github.io/editor/. Each specification embeds the source data, including null PM2.5 readings, and runs without a CSV URL. Task 1 audits all rows. Tasks 2 to 5 apply isValid(datum.pm25).

## Observable notebook

The completed private notebook is https://observablehq.com/d/5fa7df40ec698a0f. All 33 cells and air_quality.csv are saved online. The station dropdown and alert slider were tested, and all 33 cells survived a page reload.

observable_notebook.js contains the current Notebooks 2.0 cell code; each numbered block belongs in its own JavaScript cell. observable_notebook.obs contains the same text, and observable_cells contains one .obs file per cell. The .obs extension is plain-text source supplied as requested, not an official Observable import format. observable_notebook_classic.js preserves the previous Classic code.

## Packaging and submission

The manual is titled Lab 13 but explicitly requests Week_12/RollNumber_Section and RollNumber_Section_Lab12.zip. This package follows those directions as Week_12/24i-2548_5B and 24i-2548_5B_Lab12.zip. Confirm with your instructor whether the week and lab numbers are a template error before uploading. Section 5B follows the manual's semester-section convention; the working folder uses DSB.

The online notebook is private and has not been publicly published. Nothing has been pushed to GitHub or submitted to GCR. Upload the ZIP to GCR, add your Observable notebook link, and push this folder into the section repository yourself.

vendor contains local Vega 6, Vega-Lite 6 and Vega-Embed 7 browser distributions and their licenses. These support the offline preview; the .vl.json and Observable code are the required deliverables.
