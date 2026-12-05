# Lab 13 City Air Quality Monitoring

Muhammad Ahmad | 24i-2548 | Section 5B

## Task 1 Data check

There are 276 rows covering 92 dates from 1 August to 31 October 2026 and three stations. Twelve PM2.5 readings are missing, leaving 264 valid readings. Each date and station pair is unique. Missing readings are retained in the source and audit table, excluded from means, scatter points and exceedance counts, and listed separately in the dashboard. The charts use `isValid(datum.pm25)`. No readings are imputed.

| Station | Valid days | Missing | Average PM2.5 | Days above 75 |
|---|---:|---:|---:|---:|
| Industrial Zone | 86 | 6 | 95.28 | 74 |
| City Center | 90 | 2 | 76.67 | 51 |
| Green Park | 88 | 4 | 48.95 | 8 |

## Task 2 Area comparison

Industrial Zone is worst, with an average of 95.28, followed by City Center at 76.67 and Green Park at 48.95. The bars are sorted from highest to lowest and start at zero.

## Task 3 Daily trend

PM2.5 generally rises over the period at all stations, with daily fluctuations. Industrial Zone exceeds 75 on 74 valid days, City Center on 51 and Green Park on 8. The dashed line is the lab's chosen alert limit, not an externally validated health standard. Tooltips show the date, station and PM2.5. Connecting valid points spans missing dates and does not estimate their values.

## Task 4 Monthly comparison

| Station | August | September | October |
|---|---:|---:|---:|
| Industrial Zone | 78.18 | 96.03 | 112.86 |
| City Center | 57.80 | 77.46 | 94.75 |
| Green Park | 30.38 | 48.98 | 67.50 |

All three stations worsen each month. Industrial Zone increases by 34.68 from August to October; City Center by 36.95 and Green Park by 37.12. These means use the available readings, so monthly sample sizes differ.

## Task 5 Wind relationship

Higher wind speeds tend to coincide with lower PM2.5 within each station. Pearson correlations are -0.803 for Industrial Zone, -0.759 for City Center and -0.785 for Green Park, using paired valid readings. This does not establish causation: time trends, emissions, temperature and other conditions may explain part of the association. Wind and temperature values repeat across the three stations on each date, so these are not 276 independent weather observations.

## Task 6 Interactive dashboard

The station dropdown and alert slider (30 to 150, initially 75) update the line chart, alert rule, count and tables. Exceedance means strictly greater than the limit. Missing values never count as zero or as non-exceeding valid days. At 75, the default Industrial Zone view shows 74 exceedance days, 86 valid days and 6 missing readings. The supplied offline HTML preview provides the same controls; the required Observable cells are in observable_notebook.js.

## Task 7 Recommended action

Prioritize Industrial Zone for investigation and targeted pollution controls.
Its average PM2.5 is 95.28, the highest of the three stations, and 74 of 86 valid days exceed 75.
Its monthly average rises from 78.18 in August to 112.86 in October; the other stations also worsen.
Check local emission sources and restore missing sensor readings before evaluating interventions.
These fictional three-month observations show associations, not proof of causes or citywide conditions.
