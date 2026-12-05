// Observable Notebooks 2.0 JavaScript cells. Each numbered block is a separate cell.
// Online notebook: https://observablehq.com/d/5fa7df40ec698a0f

// CELL 1
md`# Lab 13 City Air Quality Monitoring
Muhammad Ahmad | 24i-2548 | Section 5B`

// CELL 2
import vegaEmbed from "npm:vega-embed@7";

// CELL 3
const data = (await FileAttachment("air_quality.csv").csv()).map(d => ({date: d.date, station: d.station, pm25: d.pm25 == null || String(d.pm25).trim() === "" ? null : Number(d.pm25), temperature_c: Number(d.temperature_c), wind_speed_kmh: Number(d.wind_speed_kmh)}));

// CELL 4
const validData = data.filter(d => d.pm25 !== null && Number.isFinite(d.pm25));

// CELL 5
md`## Task 1
Total rows: **${data.length}**. Missing PM2.5 readings: **${data.length-validData.length}**. Missing values are excluded from Tasks 2 to 5 using isValid(datum.pm25).`

// CELL 6
Inputs.table(data)

// CELL 7
const draw = async function(spec) { const box = document.createElement("div"); await vegaEmbed(box, spec, {actions: false}); return box; };

// CELL 8
const task2_station_means = ({
  "$schema": "https://vega.github.io/schema/vega-lite/v6.json",
  "width": 680,
  "height": 320,
  "config": {
    "view": {
      "stroke": null
    },
    "axis": {
      "labelFontSize": 12,
      "titleFontSize": 13
    }
  },
  "title": "Average PM2.5 by station",
  "transform": [
    {
      "filter": "isValid(datum.pm25)"
    }
  ],
  "mark": "bar",
  "encoding": {
    "x": {
      "field": "station",
      "type": "nominal",
      "sort": "-y",
      "title": "Station",
      "axis": {
        "labelAngle": 0
      }
    },
    "y": {
      "aggregate": "mean",
      "field": "pm25",
      "type": "quantitative",
      "title": "Average PM2.5",
      "scale": {
        "zero": true
      }
    },
    "color": {
      "field": "station",
      "type": "nominal",
      "scale": {
        "domain": [
          "Industrial Zone",
          "City Center",
          "Green Park"
        ],
        "range": [
          "#b44a32",
          "#27748b",
          "#508051"
        ]
      },
      "title": "Station"
    },
    "tooltip": [
      {
        "field": "station"
      },
      {
        "aggregate": "mean",
        "field": "pm25",
        "format": ".2f",
        "title": "Average PM2.5"
      },
      {
        "aggregate": "count",
        "title": "Valid readings"
      }
    ]
  }
});

// CELL 9
draw({...task2_station_means, data: {values: data}})

// CELL 10
md`Industrial Zone has the highest average PM2.5 (95.28), followed by City Center (76.67) and Green Park (48.95).`

// CELL 11
const task3_daily_trend = ({
  "$schema": "https://vega.github.io/schema/vega-lite/v6.json",
  "width": 680,
  "height": 320,
  "config": {
    "view": {
      "stroke": null
    },
    "axis": {
      "labelFontSize": 12,
      "titleFontSize": 13
    }
  },
  "title": "Daily PM2.5 and lab alert limit",
  "transform": [
    {
      "filter": "isValid(datum.pm25)"
    }
  ],
  "layer": [
    {
      "mark": {
        "type": "line",
        "point": true
      },
      "encoding": {
        "x": {
          "field": "date",
          "type": "temporal",
          "title": "Date"
        },
        "y": {
          "field": "pm25",
          "type": "quantitative",
          "title": "PM2.5",
          "scale": {
            "zero": true
          }
        },
        "color": {
          "field": "station",
          "type": "nominal",
          "scale": {
            "domain": [
              "Industrial Zone",
              "City Center",
              "Green Park"
            ],
            "range": [
              "#b44a32",
              "#27748b",
              "#508051"
            ]
          },
          "title": "Station"
        },
        "tooltip": [
          {
            "field": "date",
            "type": "temporal",
            "title": "Date",
            "format": "%Y-%m-%d"
          },
          {
            "field": "station",
            "type": "nominal"
          },
          {
            "field": "pm25",
            "type": "quantitative",
            "title": "PM2.5",
            "format": ".1f"
          }
        ]
      }
    },
    {
      "data": {
        "values": [
          {
            "limit": 75
          }
        ]
      },
      "mark": {
        "type": "rule",
        "color": "#9c3434",
        "strokeDash": [
          6,
          4
        ]
      },
      "encoding": {
        "y": {
          "field": "limit",
          "type": "quantitative"
        },
        "tooltip": [
          {
            "field": "limit",
            "title": "Lab alert limit"
          }
        ]
      }
    }
  ]
});

// CELL 12
draw({...task3_daily_trend, data: {values: data}})

// CELL 13
md`PM2.5 generally rises over these three months. At the lab limit of 75, Industrial Zone has 74 exceedance days, City Center 51, and Green Park 8. Lines connect valid observations across missing dates; they do not estimate missing readings.`

// CELL 14
const task4_monthly_means = ({
  "$schema": "https://vega.github.io/schema/vega-lite/v6.json",
  "width": 680,
  "height": 320,
  "config": {
    "view": {
      "stroke": null
    },
    "axis": {
      "labelFontSize": 12,
      "titleFontSize": 13
    }
  },
  "title": "Monthly average PM2.5 by station",
  "transform": [
    {
      "filter": "isValid(datum.pm25)"
    }
  ],
  "mark": "bar",
  "encoding": {
    "x": {
      "field": "date",
      "timeUnit": "yearmonth",
      "type": "ordinal",
      "title": "Month",
      "axis": {
        "format": "%b %Y",
        "labelAngle": 0
      }
    },
    "xOffset": {
      "field": "station",
      "sort": [
        "Industrial Zone",
        "City Center",
        "Green Park"
      ]
    },
    "y": {
      "field": "pm25",
      "aggregate": "mean",
      "type": "quantitative",
      "title": "Average PM2.5",
      "scale": {
        "zero": true
      }
    },
    "color": {
      "field": "station",
      "type": "nominal",
      "scale": {
        "domain": [
          "Industrial Zone",
          "City Center",
          "Green Park"
        ],
        "range": [
          "#b44a32",
          "#27748b",
          "#508051"
        ]
      },
      "title": "Station"
    },
    "tooltip": [
      {
        "field": "date",
        "timeUnit": "yearmonth",
        "type": "temporal",
        "format": "%b %Y"
      },
      {
        "field": "station"
      },
      {
        "field": "pm25",
        "aggregate": "mean",
        "format": ".2f",
        "title": "Average PM2.5"
      },
      {
        "aggregate": "count",
        "title": "Valid readings"
      }
    ]
  }
});

// CELL 15
draw({...task4_monthly_means, data: {values: data}})

// CELL 16
md`Every station worsens from August to October. Industrial Zone rises from 78.18 to 112.86; City Center from 57.80 to 94.75; Green Park from 30.38 to 67.50. Monthly means exclude missing readings, so sample sizes differ.`

// CELL 17
const task5_wind_relationship = ({
  "$schema": "https://vega.github.io/schema/vega-lite/v6.json",
  "width": 680,
  "height": 320,
  "config": {
    "view": {
      "stroke": null
    },
    "axis": {
      "labelFontSize": 12,
      "titleFontSize": 13
    }
  },
  "title": "Wind speed and PM2.5",
  "transform": [
    {
      "filter": "isValid(datum.pm25)"
    }
  ],
  "mark": {
    "type": "point",
    "filled": true,
    "opacity": 0.65,
    "size": 55
  },
  "encoding": {
    "x": {
      "field": "wind_speed_kmh",
      "type": "quantitative",
      "title": "Wind speed (km/h)",
      "scale": {
        "zero": true
      }
    },
    "y": {
      "field": "pm25",
      "type": "quantitative",
      "title": "PM2.5",
      "scale": {
        "zero": true
      }
    },
    "color": {
      "field": "station",
      "type": "nominal",
      "scale": {
        "domain": [
          "Industrial Zone",
          "City Center",
          "Green Park"
        ],
        "range": [
          "#b44a32",
          "#27748b",
          "#508051"
        ]
      },
      "title": "Station"
    },
    "tooltip": [
      {
        "field": "date",
        "type": "temporal",
        "title": "Date",
        "format": "%Y-%m-%d"
      },
      {
        "field": "station",
        "type": "nominal"
      },
      {
        "field": "pm25",
        "type": "quantitative",
        "title": "PM2.5",
        "format": ".1f"
      },
      {
        "field": "wind_speed_kmh",
        "type": "quantitative",
        "title": "Wind (km/h)"
      }
    ]
  }
});

// CELL 18
draw({...task5_wind_relationship, data: {values: data}})

// CELL 19
md`Higher wind speeds are associated with lower PM2.5 within each station (Pearson r: Industrial Zone -0.803; City Center -0.759; Green Park -0.785). This does not prove causation: emissions, season and other conditions can confound the pattern. Weather values repeat across stations on each date.`

// CELL 20
md`## Task 6 Interactive dashboard
The count uses PM2.5 strictly greater than the selected limit. Missing readings are listed separately.`

// CELL 21
const station = view(Inputs.select(["Industrial Zone", "City Center", "Green Park"], {label: "Station", value: "Industrial Zone"}));

// CELL 22
const alertLimit = view(Inputs.range([30,150], {label: "Alert limit", step: 1, value: 75}));

// CELL 23
const selectedRows = data.filter(d => d.station === station);

// CELL 24
const selectedValid = selectedRows.filter(d => d.pm25 !== null && Number.isFinite(d.pm25));

// CELL 25
const aboveDays = selectedValid.filter(d => d.pm25 > alertLimit);

// CELL 26
const missingDays = selectedRows.filter(d => d.pm25 === null || !Number.isFinite(d.pm25));

// CELL 27
const dashboardSpec = ({...task3_daily_trend, title: `${station}: PM2.5 and alert limit ${alertLimit}`, data: {values: selectedRows}, layer: [task3_daily_trend.layer[0], {...task3_daily_trend.layer[1], data: {values: [{limit: alertLimit}]}}]});

// CELL 28
draw(dashboardSpec)

// CELL 29
md`**${aboveDays.length} days above ${alertLimit}**, out of ${selectedValid.length} valid days; ${missingDays.length} readings missing.`

// CELL 30
Inputs.table(aboveDays, {columns: ["date", "station", "pm25", "wind_speed_kmh", "temperature_c"]})

// CELL 31
md`### Missing readings for ${station}`

// CELL 32
Inputs.table(missingDays)

// CELL 33
md`## Task 7 Recommended action
Prioritize Industrial Zone for investigation and targeted pollution controls.  
Its average PM2.5 is 95.28, the highest of the three stations, and 74 of 86 valid days exceed 75.  
Its monthly average rises from 78.18 in August to 112.86 in October; the other stations also worsen.  
Check local emission sources and restore missing sensor readings before evaluating interventions.  
These fictional three-month observations show associations, not proof of causes or citywide conditions.`
