import csv, json, shutil, urllib.request, zipfile
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'Week_12' / '24i-2548_5B'
OUT.mkdir(parents=True, exist_ok=True)
rows = list(csv.DictReader((ROOT / 'air_quality.csv').open()))
for r in rows:
    for k in ['pm25', 'temperature_c', 'wind_speed_kmh']:
        r[k] = float(r[k]) if r[k] else None
stations = ['Industrial Zone', 'City Center', 'Green Park']
valid = [r for r in rows if r['pm25'] is not None]
assert len(rows) == 276 and len(valid) == 264
assert len({(r['date'], r['station']) for r in rows}) == len(rows)
shutil.copy2(ROOT / 'air_quality.csv', OUT / 'air_quality.csv')
colors = {'field':'station','type':'nominal','scale':{'domain':stations,'range':['#b44a32','#27748b','#508051']},'title':'Station'}
tips = [{'field':'date','type':'temporal','title':'Date','format':'%Y-%m-%d'}, {'field':'station','type':'nominal'}, {'field':'pm25','type':'quantitative','title':'PM2.5','format':'.1f'}]
base = {'$schema':'https://vega.github.io/schema/vega-lite/v6.json','data':{'values':rows},'width':680,'height':320,'config':{'view':{'stroke':None},'axis':{'labelFontSize':12,'titleFontSize':13}}}
specs = {}
def spec(name, title, **kwargs):
    s = {**base, 'title':title, 'transform':[{'filter':'isValid(datum.pm25)'}], **kwargs}
    specs[name] = s
    (OUT / (name + '.vl.json')).write_text(json.dumps(s, indent=2), encoding='utf-8')
spec('task1_data_audit','Source rows and missing PM2.5', transform=[{'calculate':'isValid(datum.pm25) ? 0 : 1','as':'missing_pm25'}, {'aggregate':[{'op':'count','as':'total_rows'},{'op':'sum','field':'missing_pm25','as':'missing_pm25'}]}, {'fold':['total_rows','missing_pm25'],'as':['measure','value']}], mark='bar', encoding={'x':{'field':'measure','type':'nominal','title':None},'y':{'field':'value','type':'quantitative','title':'Readings'},'tooltip':[{'field':'measure'},{'field':'value'}]})
spec('task2_station_means','Average PM2.5 by station', mark='bar', encoding={'x':{'field':'station','type':'nominal','sort':'-y','title':'Station','axis':{'labelAngle':0}},'y':{'aggregate':'mean','field':'pm25','type':'quantitative','title':'Average PM2.5','scale':{'zero':True}},'color':colors,'tooltip':[{'field':'station'}, {'aggregate':'mean','field':'pm25','format':'.2f','title':'Average PM2.5'},{'aggregate':'count','title':'Valid readings'}]})
spec('task3_daily_trend','Daily PM2.5 and lab alert limit', layer=[{'mark':{'type':'line','point':True},'encoding':{'x':{'field':'date','type':'temporal','title':'Date'},'y':{'field':'pm25','type':'quantitative','title':'PM2.5','scale':{'zero':True}},'color':colors,'tooltip':tips}}, {'data':{'values':[{'limit':75}]},'mark':{'type':'rule','color':'#9c3434','strokeDash':[6,4]},'encoding':{'y':{'field':'limit','type':'quantitative'},'tooltip':[{'field':'limit','title':'Lab alert limit'}]}}])
spec('task4_monthly_means','Monthly average PM2.5 by station', mark='bar', encoding={'x':{'field':'date','timeUnit':'yearmonth','type':'ordinal','title':'Month','axis':{'format':'%b %Y','labelAngle':0}},'xOffset':{'field':'station','sort':stations},'y':{'field':'pm25','aggregate':'mean','type':'quantitative','title':'Average PM2.5','scale':{'zero':True}},'color':colors,'tooltip':[{'field':'date','timeUnit':'yearmonth','type':'temporal','format':'%b %Y'}, {'field':'station'}, {'field':'pm25','aggregate':'mean','format':'.2f','title':'Average PM2.5'},{'aggregate':'count','title':'Valid readings'}]})
spec('task5_wind_relationship','Wind speed and PM2.5', mark={'type':'point','filled':True,'opacity':0.65,'size':55}, encoding={'x':{'field':'wind_speed_kmh','type':'quantitative','title':'Wind speed (km/h)','scale':{'zero':True}},'y':{'field':'pm25','type':'quantitative','title':'PM2.5','scale':{'zero':True}},'color':colors,'tooltip':tips+[{'field':'wind_speed_kmh','type':'quantitative','title':'Wind (km/h)'}]})
recommendation = '\n'.join([
'Prioritize Industrial Zone for investigation and targeted pollution controls.',
'Its average PM2.5 is 95.28, the highest of the three stations, and 74 of 86 valid days exceed 75.',
'Its monthly average rises from 78.18 in August to 112.86 in October; the other stations also worsen.',
'Check local emission sources and restore missing sensor readings before evaluating interventions.',
'These fictional three-month observations show associations, not proof of causes or citywide conditions.'
])
cells = [
'md`# City Air Quality Monitoring\nMuhammad Ahmad | 24i-2548 | Section 5B\n\nLab 13: August to October 2026. Attach air_quality.csv before running these cells.`',
'vegaEmbed = require("vega-embed@7")',
'data = (await FileAttachment("air_quality.csv").csv()).map(d => ({date: d.date, station: d.station, pm25: d.pm25.trim() === "" ? null : Number(d.pm25), temperature_c: Number(d.temperature_c), wind_speed_kmh: Number(d.wind_speed_kmh)}))',
'validData = data.filter(d => d.pm25 !== null && Number.isFinite(d.pm25))',
'md`## Task 1\nTotal rows: **${data.length}**. Missing PM2.5 readings: **${data.length-validData.length}**. Missing values are excluded from Tasks 2 to 5 using isValid(datum.pm25).`',
'Inputs.table(data)',
'draw = async function(spec) { const box = document.createElement("div"); await vegaEmbed(box, spec, {actions: false}); return box; }',
]
for name in list(specs)[1:]:
    s = dict(specs[name]); s.pop('data')
    cells += [name+' = ('+json.dumps(s,indent=2)+')', 'draw({...'+name+', data: {values: data}})']
    explanation = {
        'task2_station_means': 'Industrial Zone has the highest average PM2.5 (95.28), followed by City Center (76.67) and Green Park (48.95).',
        'task3_daily_trend': 'PM2.5 generally rises over these three months. At the lab limit of 75, Industrial Zone has 74 exceedance days, City Center 51, and Green Park 8. Lines connect valid observations across missing dates; they do not estimate missing readings.',
        'task4_monthly_means': 'Every station worsens from August to October. Industrial Zone rises from 78.18 to 112.86; City Center from 57.80 to 94.75; Green Park from 30.38 to 67.50. Monthly means exclude missing readings, so sample sizes differ.',
        'task5_wind_relationship': 'Higher wind speeds are associated with lower PM2.5 within each station (Pearson r: Industrial Zone -0.803; City Center -0.759; Green Park -0.785). This does not prove causation: emissions, season and other conditions can confound the pattern. Weather values repeat across stations on each date.'
    }[name]
    cells.append('md`'+explanation+'`')
cells += [
'md`## Task 6 Interactive dashboard\nThe count uses PM2.5 strictly greater than the selected limit. Missing readings are listed separately.`',
'viewof station = Inputs.select(["Industrial Zone", "City Center", "Green Park"], {label: "Station", value: "Industrial Zone"})',
'viewof alertLimit = Inputs.range([30,150], {label: "Alert limit", step: 1, value: 75})',
'selectedRows = data.filter(d => d.station === station)',
'selectedValid = selectedRows.filter(d => d.pm25 !== null && Number.isFinite(d.pm25))',
'aboveDays = selectedValid.filter(d => d.pm25 > alertLimit)',
'missingDays = selectedRows.filter(d => d.pm25 === null || !Number.isFinite(d.pm25))',
'dashboardSpec = ({...task3_daily_trend, title: `${station}: PM2.5 and alert limit ${alertLimit}`, data: {values: selectedRows}, layer: [task3_daily_trend.layer[0], {...task3_daily_trend.layer[1], data: {values: [{limit: alertLimit}]}}]})',
'draw(dashboardSpec)',
'md`**${aboveDays.length} days above ${alertLimit}**, out of ${selectedValid.length} valid days; ${missingDays.length} readings missing.`',
'Inputs.table(aboveDays, {columns: ["date", "station", "pm25", "wind_speed_kmh", "temperature_c"]})',
'md`### Missing readings for ${station}`',
'Inputs.table(missingDays)',
'md`## Task 7 Recommended action\n'+recommendation.replace('\n','  \n')+'`'
]
(OUT / 'observable_notebook.js').write_text('// Observable Classic notebook cell code, in order.\n// Paste each numbered cell into a SEPARATE JavaScript cell.\n// Observable viewof and named cells are notebook syntax, not a standalone Node script.\n\n'+'\n\n'.join('// CELL '+str(i+1)+'\n'+c for i,c in enumerate(cells))+'\n',encoding='utf-8')
summary=[]
for st in stations:
    rr=[r for r in valid if r['station']==st]
    summary.append({'station':st,'total_rows':92,'valid_readings':len(rr),'missing_readings':92-len(rr),'mean_pm25':round(mean(r['pm25'] for r in rr),4),'days_above_75':sum(r['pm25']>75 for r in rr)})
with (OUT/'station_summary.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(summary[0])); w.writeheader(); w.writerows(summary)
table='\n'.join(f"| {s['station']} | {s['valid_readings']} | {s['missing_readings']} | {s['mean_pm25']:.2f} | {s['days_above_75']} |" for s in summary)
answers=f'''# Lab 13 City Air Quality Monitoring

Muhammad Ahmad | 24i-2548 | Section 5B

## Task 1 Data check

There are 276 rows covering 92 dates from 1 August to 31 October 2026 and three stations. Twelve PM2.5 readings are missing, leaving 264 valid readings. Each date and station pair is unique. Missing readings are retained in the source and audit table, excluded from means, scatter points and exceedance counts, and listed separately in the dashboard. The charts use `isValid(datum.pm25)`. No readings are imputed.

| Station | Valid days | Missing | Average PM2.5 | Days above 75 |
|---|---:|---:|---:|---:|
{table}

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

{recommendation}
'''
(OUT/'Answers.md').write_text(answers,encoding='utf-8')
(OUT/'README.md').write_text('''# Lab 13 local submission files

Muhammad Ahmad | 24i-2548 | Section 5B

## Open and review

Open dashboard.html directly in a browser. All data and chart libraries are included locally; no server or internet is required. The page includes the raw-data audit, Tasks 2 to 5 charts, and Task 6 controls and tables. Answers.md contains the written responses.

## Vega Editor

Import each task*.vl.json in Vega-Lite mode at https://vega.github.io/editor/. Each specification embeds the source data, including null PM2.5 readings, and runs without a CSV URL. Task 1 audits all rows. Tasks 2 to 5 apply isValid(datum.pm25).

## Observable notebook

Create a Classic Observable notebook at https://observablehq.com/ and attach air_quality.csv. Copy each numbered CELL block in observable_notebook.js into a separate JavaScript cell in order. The .js file contains all cell code, as allowed by the manual; it is not a standalone Node program or an automatically importable notebook export. Inputs, md, require and FileAttachment are supplied by Observable Classic. Run all cells and test both controls, then include your notebook link in your GCR comment.

## Packaging and submission

The manual is titled Lab 13 but explicitly requests Week_12/RollNumber_Section and RollNumber_Section_Lab12.zip. This package follows those directions as Week_12/24i-2548_5B and 24i-2548_5B_Lab12.zip. Confirm with your instructor whether the week and lab numbers are a template error before uploading. Section 5B follows the manual's semester-section convention; the working folder uses DSB.

No online notebook has been published and nothing has been pushed or submitted. Upload the ZIP to GCR, add your Observable notebook link, and push this folder into the section repository yourself.

vendor contains local Vega 6, Vega-Lite 6 and Vega-Embed 7 browser distributions and their licenses. These support the offline preview; the .vl.json and Observable code are the required deliverables.
''',encoding='utf-8')
vendor=OUT/'vendor'; vendor.mkdir(exist_ok=True)
for pkg, ver, filename in [('vega','6','vega.min.js'),('vega-lite','6','vega-lite.min.js'),('vega-embed','7','vega-embed.min.js')]:
    for remote, local in [('build/'+filename,filename),('LICENSE',pkg+'-LICENSE.txt')]:
        target=vendor/local
        if not target.exists():
            urllib.request.urlretrieve(f'https://cdn.jsdelivr.net/npm/{pkg}@{ver}/{remote}',target)
html='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Lab 13 Air Quality</title>
<style>body{font:16px/1.55 system-ui,sans-serif;color:#223038;background:#f7f8f6;margin:0}main{max-width:1000px;margin:auto;padding:36px 24px}h1{font-size:36px;line-height:1.2}h2{margin-top:42px}section{margin:24px 0}label{display:inline-block;margin:8px 28px 8px 0}select{padding:8px;font:inherit}table{border-collapse:collapse;width:100%;font-size:14px;background:white}th,td{text-align:left;padding:7px 12px;border-bottom:1px solid #dce1df}th{background:#edf1ee}.scroll{overflow:auto;max-height:340px}.chart{overflow:auto;background:white;padding:16px}#count{font-weight:600}.note{color:#526269}summary{cursor:pointer}a{color:#216b80}</style>
<script src="vendor/vega.min.js"></script><script src="vendor/vega-lite.min.js"></script><script src="vendor/vega-embed.min.js"></script>
<main><p>DAV / LAB 13 / 24i-2548 / 5B</p><h1>City air quality monitoring</h1><p>August to October 2026 · Three stations · Fictional practice data</p><h2>Task 1 Data audit</h2><p id="audit"></p><details><summary>Inspect all source rows</summary><div id="raw" class="scroll"></div></details><div id="static"></div>
<h2>Task 6 Explore station alerts</h2><label>Station <select id="station"><option>Industrial Zone</option><option>City Center</option><option>Green Park</option></select></label><label>Alert limit <input id="limit" type="range" min="30" max="150" step="1" value="75"> <output id="limitValue">75</output></label><div id="dynamic" class="chart"></div><p id="count" aria-live="polite"></p><h3>Days above selected limit</h3><div id="above" class="scroll"></div><h3>Missing readings for selected station</h3><div id="missing" class="scroll"></div><p class="note">Exceedance means strictly greater than the limit. Missing readings are excluded; lines join the available observations across gaps. The threshold is chosen for this lab.</p><h2>Task 7 Recommended action</h2><div id="action"></div><p><a href="Answers.md">Written answers</a> · <a href="observable_notebook.js">Observable cell code</a></p></main>
<script>
const data=DATA, specs=SPECS;
const byId=id=>document.getElementById(id);
function table(id,rs){byId(id).replaceChildren();if(!rs.length){byId(id).textContent='No matching days.';return;}const t=document.createElement('table'),head=t.createTHead().insertRow();Object.keys(rs[0]).forEach(k=>{let th=document.createElement('th');th.textContent=k;head.append(th)});const b=t.createTBody();rs.forEach(r=>{const tr=b.insertRow();Object.values(r).forEach(v=>{tr.insertCell().textContent=v===null?'Missing':v})});byId(id).append(t)}
byId('audit').textContent=`${data.length} source rows; ${data.filter(d=>d.pm25===null).length} missing PM2.5 readings; ${data.filter(d=>d.pm25!==null).length} valid readings.`;
table('raw',data);
const ready=(async()=>{for(const [name,s] of Object.entries(specs)){if(name.startsWith('task1'))continue;const sec=document.createElement('section'),h=document.createElement('h2'),box=document.createElement('div');h.textContent=s.title;box.className='chart';sec.append(h,box);byId('static').append(sec);await vegaEmbed(box,s,{actions:false});} })();
let revision=0, currentView;
async function update(){const rev=++revision,station=byId('station').value,limit=+byId('limit').value,rs=data.filter(d=>d.station===station),valid=rs.filter(d=>d.pm25!==null),above=valid.filter(d=>d.pm25>limit),missing=rs.filter(d=>d.pm25===null);byId('limitValue').value=limit;byId('count').textContent=`${above.length} days above ${limit} out of ${valid.length} valid days; ${missing.length} missing readings.`;table('above',above);table('missing',missing);const s=structuredClone(specs.task3_daily_trend);s.title=station+': PM2.5 and alert limit '+limit;s.data={values:rs};s.layer[1].data.values=[{limit}];const box=document.createElement('div');const result=await vegaEmbed(box,s,{actions:false});if(rev!==revision){result.view.finalize();return;}if(currentView)currentView.finalize();currentView=result.view;byId('dynamic').replaceChildren(box);window.dashboardState={station,limit,above:above.length,valid:valid.length,missing:missing.length};}
byId('station').addEventListener('change',update);byId('limit').addEventListener('input',update);
ACTION.forEach(line=>{let p=document.createElement('p');p.textContent=line;byId('action').append(p)});
window.labReady=Promise.all([ready,update()]);
</script></html>'''.replace('DATA',json.dumps(rows)).replace('SPECS',json.dumps(specs)).replace('ACTION',json.dumps(recommendation.splitlines()))
(OUT/'dashboard.html').write_text(html,encoding='utf-8')
print('Created',OUT)

