const {chromium} = require('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/playwright');
const fs=require('fs'),path=require('path');
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true});
 const page=await browser.newPage({viewport:{width:1200,height:900}}), errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto('file:///'+path.resolve('Week_12/24i-2548_5B/dashboard.html').replaceAll('\\','/'));
 await page.evaluate(()=>window.labReady);
 const initial=await page.evaluate(()=>window.dashboardState);
 if(initial.above!==74||initial.missing!==6)throw Error('Default counts incorrect');
 const cases=[];
 for(const station of ['Industrial Zone','City Center','Green Park']){
  await page.selectOption('#station',station);
  for(const limit of [30,75,150]){
   await page.locator('#limit').evaluate((el,n)=>{el.value=n;el.dispatchEvent(new Event('input',{bubbles:true}));},limit);
   await page.waitForFunction(({station,limit})=>window.dashboardState?.station===station&&window.dashboardState?.limit===limit,{station,limit});
   const s=await page.evaluate(()=>window.dashboardState);
   const expected=await page.evaluate(({station,limit})=>data.filter(d=>d.station===station&&d.pm25!==null&&d.pm25>limit).length,{station,limit});
   if(s.above!==expected)throw Error('Count mismatch');
   cases.push(s);
  }
 }
 await page.selectOption('#station','Industrial Zone');
 await page.locator('#limit').evaluate(el=>{el.value=75;el.dispatchEvent(new Event('input',{bubbles:true}));});
 await page.waitForFunction(()=>window.dashboardState.limit===75);
 fs.mkdirSync('tmp/qa',{recursive:true});
 await page.screenshot({path:'tmp/qa/dashboard.png',fullPage:true});
 if(errors.length)throw Error(errors.join('\n'));
 // Compile every submitted specification and run its dataflow.
 const results=await page.evaluate(async()=>{
  const result={};
  for(const [name,s] of Object.entries(specs)){
   const compiled=vegaLite.compile(s).spec;
   const view=new vega.View(vega.parse(compiled),{renderer:'none'});
   await view.runAsync();result[name]=true;view.finalize();
  }return result;
 });
 fs.writeFileSync('tmp/qa/verification.json',JSON.stringify({initial,cases,specs:results,pageErrors:errors},null,2));
 console.log(JSON.stringify({initial,testedControlCombinations:cases.length,specs:results,pageErrors:errors}));
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
