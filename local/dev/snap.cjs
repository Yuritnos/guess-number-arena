const {chromium}=require('playwright');
const path=require('node:path');
(async()=>{
const browser=await chromium.launch({headless:true});
try{
const page=await browser.newPage({viewport:{width:1440,height:970},deviceScaleFactor:1});
page.on('console',m=>{if(m.type()==='error')console.log('console',m.text().slice(0,90))});
page.on('pageerror',e=>console.log(String(e)));
await page.goto('http://127.0.0.1:17942',{waitUntil:'networkidle'});
for(let [name,w,h,v] of [['first',1440,970,'play'],['small',1280,800,'play'],['phone',390,855,'play'],['submit',1336,930,'submit'],['board',1336,930,'rank'],['phoneRank',360,800,'rank'],['phoneCode',375,850,'submit']]){
 if(process.argv.length>2&&!process.argv.includes(name))continue;
 await page.setViewportSize({width:w,height:h});
 await page.goto('http://127.0.0.1:17942/#'+v);
 await page.waitForTimeout(260);
 console.log(name,await page.evaluate(()=>[document.documentElement.scrollWidth,document.documentElement.scrollHeight,document.querySelector('#ask').getBoundingClientRect().bottom]));
 await page.screenshot({path:'dev/'+name+'.jpg',quality:90,fullPage:true});
}
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
